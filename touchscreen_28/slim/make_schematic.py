"""Write carrier.kicad_sch from circuit.py: one block per function, one net label per pin."""
from uuid import NAMESPACE_URL, uuid5
import circuit as K
import carrier as C

G = 2.54
ROOT = str(uuid5(NAMESPACE_URL, "mytunas/28/carrier/sheet"))
TITLES = {"module": "MODULES", "connector": "RIBBONS AND BATTERY", "power": "BATTERY, CHARGING AND SWITCHED RAILS",
          "display": "DISPLAY AND TOUCH", "clock": "CLOCK DAMPING", "button": "SIDE BUTTONS", "test": "TEST PADS"}
NOTES = [
    "3V3 always on, from the XIAO.  3V3P and VAUD switch together from PERIPH_EN.",
    "VAUD comes from the battery rail so the DAC board's own 3.3 V regulator stays in regulation.",
    "microSD runs in 1-bit SDMMC mode on its own bus. CS/D3 is held high by the breakout.",
    "Total charge current: 333 mA here plus about 100 mA from the XIAO's own charger.",
    "J4 polarity: check the pack against the + and - marks before plugging it in."]


def uid(key):
    return str(uuid5(NAMESPACE_URL, "mytunas/28/carrier/sch/"+key))


def q(text):
    return '"'+str(text).replace('"', "'")+'"'


def shape(part):
    """Pins as (number, name, side, slot). Two-pin parts lie flat, others are boxes."""
    keys = list(part.pins)
    if len(keys) <= 2:
        return [(k, part.pins[k][0], "LR"[i], 0) for i, k in enumerate(keys)], 1
    half = (len(keys)+1)//2
    pins = [(k, part.pins[k][0], "L" if i < half else "R", i if i < half else i-half) for i, k in enumerate(keys)]
    return pins, half


def body(part):
    n = len(part.pins)
    return (2.54, 1.02) if n <= 2 else (12.7 if n > 8 else 7.62, None)


def symbol(part):
    pins, rows = shape(part)
    w, h = body(part)
    h = h or rows*G/2+.6
    small = len(part.pins) <= 2
    name = part.ref
    out = [f'(symbol {q("carrier:"+name)} (pin_names (offset 0.6){" (hide yes)" if small else ""}) (pin_numbers{" (hide yes)" if small else ""}) (exclude_from_sim no) (in_bom yes) (on_board yes)',
           f'(property "Reference" {q(part.ref.rstrip("0123456789"))} (at 0 {h+1.6:.2f} 0) (effects (font (size 1.27 1.27))))',
           f'(property "Value" {q(part.value)} (at 0 {-h-1.6:.2f} 0) (effects (font (size 1 1))))',
           f'(property "Footprint" "" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))',
           f'(symbol {q(name+"_0_1")}']
    line = '(stroke (width 0.2) (type default))'
    if part.ref[0] == "C":
        for x in (-.5, .5):
            out.append(f'(polyline (pts (xy {x} 1.6) (xy {x} -1.6)) (stroke (width 0.35) (type default)) (fill (type none)))')
        for s in (-1, 1):
            out.append(f'(polyline (pts (xy {s*.5} 0) (xy {s*w} 0)) {line} (fill (type none)))')
    elif part.ref[0] == "D":
        out.append(f'(polyline (pts (xy -1 1.2) (xy -1 -1.2)) {line} (fill (type none)))')
        out.append(f'(polyline (pts (xy 1 1.2) (xy -1 0) (xy 1 -1.2) (xy 1 1.2)) {line} (fill (type outline)))')
        out.append(f'(polyline (pts (xy {-w} 0) (xy {w} 0)) {line} (fill (type none)))')
    else:
        out.append(f'(rectangle (start {-w} {h:.3f}) (end {w} {-h:.3f}) {line} (fill (type {"none" if small else "background"})))')
    out.append(f') (symbol {q(name+"_1_1")}')
    for k, label, side, slot in pins:
        y = 0 if small else ((rows-1)/2-slot)*G
        x = -(w+G) if side == "L" else w+G
        if small:
            x = -G*2 if side == "L" else G*2
        out.append(f'(pin passive line (at {x:.2f} {y:.2f} {0 if side=="L" else 180}) (length {2.54 if not small else G*2-w:.2f}) '
                   f'(name {q(label)} (effects (font (size 1 1)))) (number {q(k)} (effects (font (size .9 .9)))))')
    return ' '.join(out)+'))'


def instance(part, x, y):
    pins, rows = shape(part)
    w, h = body(part)
    h = h or rows*G/2+.6
    small = len(part.pins) <= 2
    rows_out = []
    props = [("Reference", part.ref, -h-1.6, False), ("Value", part.value, h+1.6, False),
             ("Footprint", K_footprint(part), 0, True), ("MPN", part.mpn, 0, True), ("LCSC", part.lcsc, 0, True),
             ("Description", part.note, 0, True)]
    text = f'(symbol (lib_id {q("carrier:"+part.ref)}) (at {x:.2f} {y:.2f} 0) (unit 1) (exclude_from_sim no) (in_bom {"no" if part.group=="test" else "yes"}) (on_board yes) (dnp no) (uuid {uid(part.ref)})'
    for key, val, dy, hide in props:
        text += f' (property {q(key)} {q(val)} (at {x:.2f} {y+dy:.2f} 0) (effects (font (size 1.1 1.1)){" (hide yes)" if hide else ""}))'
    for k, *_ in pins:
        text += f' (pin {q(k)} (uuid {uid(part.ref+"."+k)}))'
    text += f' (instances (project "carrier" (path "/{ROOT}" (reference {q(part.ref)}) (unit 1)))))'
    rows_out.append(text)
    for k, _, side, slot in pins:
        net = part.pins[k][1]
        dy = 0 if small else -((rows-1)/2-slot)*G
        dx = (G*2 if small else w+G)*(-1 if side == "L" else 1)
        px, py = x+dx, y+dy
        if not net:
            rows_out.append(f'(no_connect (at {px:.2f} {py:.2f}) (uuid {uid(part.ref+"nc"+k)}))')
            continue
        angle, just = (180, "right") if side == "L" else (0, "left")
        rows_out.append(f'(global_label {q(net)} (shape passive) (at {px:.2f} {py:.2f} {angle}) (effects (font (size 1 1)) (justify {just})) (uuid {uid(part.ref+"l"+k)}))')
    return rows_out


def K_footprint(part):
    return "carrier:"+part.ref if part.footprint == "custom" else part.footprint


def snap(v):
    return round(v/1.27)*1.27


def main():
    rows, boxes = [], []
    # Blocks on an A2 sheet: (x, y, width). Parts flow left to right, then down.
    blocks = {"module": (15, 25, 275), "connector": (300, 25, 275), "power": (15, 145, 275),
              "display": (300, 145, 275), "button": (15, 285, 275), "clock": (300, 265, 135), "test": (440, 265, 135)}
    for group, (bx, by, bw) in blocks.items():
        parts = [p for p in K.PARTS if p.group == group]
        x, y, row_h = bx, by+10, 0
        for p in parts:
            _, n = shape(p)
            w = (body(p)[0]+G)*2+(38 if len(p.pins) > 2 else 34)
            h = n*G+14
            if x+w > bx+bw:
                x, y, row_h = bx, y+row_h, 0
            rows += instance(p, snap(x+w/2), snap(y+h/2))
            x += w; row_h = max(row_h, h)
        boxes.append((TITLES[group], bx, by, bw, y+row_h-by+2))
    for title, x, y, w, h in boxes:
        rows.append(f'(rectangle (start {x} {y}) (end {x+w} {y+h:.2f}) (stroke (width 0.25) (type dash)) (fill (type none)) (uuid {uid("box"+title)}))')
        rows.append(f'(text {q(title)} (exclude_from_sim no) (at {x+3} {y+4} 0) (effects (font (size 2.2 2.2) (bold yes)) (justify left)) (uuid {uid("title"+title)}))')
    for i, note in enumerate(NOTES):
        rows.append(f'(text {q(note)} (exclude_from_sim no) (at 303 {318+i*6} 0) (effects (font (size 1.8 1.8)) (justify left)) (uuid {uid("note"+str(i))}))')
    libs = ' '.join(symbol(p) for p in K.PARTS)
    sheet = (f'(kicad_sch (version 20250114) (generator "mytunas") (generator_version "9.0") (uuid {ROOT}) (paper "A2")\n'
             f'(title_block (title "mytunas Touchscreen 28 carrier") (rev "B") (comment 1 "Generated from circuit.py"))\n'
             f'(lib_symbols {libs})\n'+'\n'.join(rows)+'\n(sheet_instances (path "/" (page "1"))))\n')
    (C.HERE/"pcb/carrier.kicad_sch").write_text(sheet)
    print("schematic:", len(K.PARTS), "symbols")


if __name__ == "__main__":
    main()
