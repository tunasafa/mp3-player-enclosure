"""Write the factory package: Gerbers and drill in one zip, parts list, placement list, and the pin table.

Usage: python make_fab.py <path to kicad-cli>
"""
import csv
import io
import subprocess
import sys
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path
import carrier as C
import circuit as K

FAB = C.HERE/"pcb/fab"
BOARD = C.HERE/"pcb/carrier.kicad_pcb"
LAYERS = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
MODULES = {"U1", "U2", "J3"}


def cli(*args):
    subprocess.run([sys.argv[1], *map(str, args)], check=True, stdout=subprocess.DEVNULL)


def natural(ref):
    return ref.rstrip("0123456789"), int(ref.lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ"))


def write(path, rows):
    with path.open("w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)


def main():
    FAB.mkdir(exist_ok=True)
    fitted = {p.ref: p for p in K.PARTS if p.lcsc}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        out = tmp/"gerber"; out.mkdir()
        cli("pcb", "export", "gerbers", "--no-protel-ext", "--subtract-soldermask", "-l", LAYERS, "-o", f"{out}/", BOARD)
        cli("pcb", "export", "drill", "--excellon-separate-th", "--generate-map", "--map-format", "gerberx2", "-o", f"{out}/", BOARD)
        with zipfile.ZipFile(FAB/"carrier_gerbers.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(out.iterdir()):
                z.write(f, f.name)
        cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "front", "-o", tmp/"pos.csv", BOARD)
        places = list(csv.DictReader(io.StringIO((tmp/"pos.csv").read_text())))
    rows = [["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]]
    for r in sorted((r for r in places if r["Ref"] in fitted), key=lambda r: natural(r["Ref"])):
        rows.append([r["Ref"], f'{float(r["PosX"]):.3f}mm', f'{float(r["PosY"]):.3f}mm', "Top", f'{float(r["Rot"]):g}'])
    assert {r[0] for r in rows[1:]} == set(fitted), "placement list and parts list differ"
    write(FAB/"placement.csv", rows)
    groups = defaultdict(list)
    for p in fitted.values():
        groups[p.value, p.footprint.split(":")[1], p.mpn, p.lcsc].append(p.ref)
    write(FAB/"parts.csv", [["Comment", "Designator", "Footprint", "Manufacturer part", "LCSC part"]]
          + [[v, ",".join(sorted(refs, key=natural)), fp, mpn, lcsc] for (v, fp, mpn, lcsc), refs in groups.items()])
    # Every electrical land with its destination, from the finished board.
    names = {p.ref: p for p in K.PARTS}
    ends = defaultdict(list)
    for p in C.lands():
        if p.net:
            ends[p.net].append(f"{p.ref}.{p.number}")
    table = [["part", "pad", "pin", "net", "connects_to", "x_mm", "y_mm"]]
    for p in sorted(C.lands(), key=lambda p: (natural(p.ref), p.number.zfill(3))):
        x, y = C.case_xy(p.x, p.y)
        others = [e for e in ends.get(p.net, []) if e != f"{p.ref}.{p.number}"]
        table.append([p.ref, p.number, names[p.ref].pins[p.number][0], p.net or "not connected",
                      "ground plane" if p.net == "GND" else " ".join(others), x, y])
    write(C.HERE/"pcb/connections.csv", table)
    lines = ["// XIAO ESP32-S3 Plus pins on the finished carrier. Generated from circuit.py.", "#pragma once", ""]
    for name, net in K.XIAO_PINS.values():
        if "GPIO" in name:
            lines.append(f"constexpr int PIN_{net.removesuffix('_R')} = {name.split('GPIO')[1]};")
    lines += ["", "// PERIPH_EN high powers the display, touch, card and DAC. Wait 10 ms, then release PERIPH_RST.",
              "// BUTTONS (mV): released 3300, volume down 2270, volume up 1055, play 0.",
              "// BAT_SENSE reads half the battery voltage. USB_SENSE is high on USB power.",
              "// CHG_STAT needs INPUT_PULLUP and is low while charging. The card uses SD_MMC in 1-bit mode.", ""]
    (C.HERE/"pcb/pins.h").write_text("\n".join(lines))
    print(len(fitted), "factory-fitted parts,", len(groups), "different types,", len(table)-1, "lands")


if __name__ == "__main__":
    main()
