"""One-cell YT280S030-DCT mechanical fit sample. Coordinates in mm, viewed from rear."""
from itertools import combinations
from pathlib import Path

import cadquery as cq
import trimesh

HERE = Path(__file__).resolve().parent
WIDTH, LENGTH, DEPTH = 82.0, 92.0, 13.4
FRONT, BACK, WALL = 1.2, 1.2, 1.6
SEAM = DEPTH - BACK
RADIUS = 4.5
LCD_X, LCD_Y = 2.4, 39.0
LCD_LENGTH, LCD_WIDTH, LCD_THICK = 69.2, 50.0, 4.08
LCD_Z = FRONT + 0.20  # Removable perimeter tape allowance.
PACK = (50.0, 33.0, 9.0)
PACK_X, PACK_Y, PACK_Z = 29.4, 2.8, FRONT + 0.4
DAC_X, DAC_FAR_Y, DAC_Z = 2.5, 34.5, 2.0
XIAO_SIZE = (23.0, 18.0, 5.0)  # Headerless Plus incl. provisional USB and solder allowance.
SD_SIZE = (25.4, 22.8, 3.5)


def box(x, y, z, w, l, h, radius=0):
    solid = cq.Workplane("XY").box(w, l, h, centered=(False, False, False))
    if radius:
        solid = solid.edges("|Z").fillet(radius)
    return solid.translate((x, y, z))


def peg(x, y, z, diameter, h):
    return cq.Workplane("XY").circle(diameter / 2).extrude(h).translate((x, y, z))


def module_shapes():
    lcd = box(LCD_X, LCD_Y, LCD_Z, LCD_LENGTH, LCD_WIDTH, LCD_THICK)
    pack = box(PACK_X, PACK_Y, PACK_Z, *PACK)
    sd = box(6, 68.0, SEAM - 0.4 - SD_SIZE[2], *SD_SIZE)
    xiao = box(0.8, 44, SEAM - 0.4 - XIAO_SIZE[2], *XIAO_SIZE)
    original = cq.importers.importStep(str(HERE.parent / "revision_04/vendor/6309.step"))
    dac = original.rotate((0, 0, 0), (0, 0, 1), -90).translate((DAC_X, DAC_FAR_Y, DAC_Z))
    return {"panel": lcd, "cell": pack, "XIAO_Plus_envelope": xiao, "SD_envelope": sd, "DAC_6309": dac}


def enclosure():
    tray = box(0, 0, 0, WIDTH, LENGTH, SEAM, RADIUS)
    tray = tray.cut(box(WALL, WALL, FRONT, WIDTH-2*WALL, LENGTH-2*WALL,
                       SEAM, RADIUS-WALL))
    # Landscape. Native top of glass is left in rear view. Clear the full touch zone.
    tray = tray.cut(box(LCD_X+2.1-0.6, LCD_Y+2.9-0.6, -1, 58.6+1.2, 44.2+1.2,
                       FRONT+2, 0.45))
    # Screen edge guides leave its tail end open and avoid the touch glass face.
    for y in (LCD_Y-1.6, LCD_Y+LCD_WIDTH+0.4):
        tray = tray.union(box(10, y, FRONT, 54, 1.2, 1.8))
    # Low battery guides outside the pouch, no over-pouch retention.
    tray = tray.union(box(PACK_X-1.2, 8, FRONT, 0.8, 19, 1.4))
    tray = tray.union(box(PACK_X+6, PACK_Y+PACK[1]+0.6, FRONT, 30, 1.2, 1.4))
    # Three rests at the original DAC mounting holes, two undersize locating pins.
    for index, (u, v) in enumerate([(2.54, 22.86), (29.21, 2.54), (29.21, 22.86)]):
        x, y = DAC_X + v, DAC_FAR_Y - u
        tray = tray.union(peg(x, y, FRONT, 4.4, DAC_Z-FRONT))
        if index != 2:
            tray = tray.union(peg(x, y, DAC_Z, 1.8, 1.0))
    # Open-topped port notches support vertical loading. Generous for bench plugs.
    jack_x = DAC_X + 16.75915
    tray = tray.cut(box(jack_x-4.2, -1, FRONT, 8.4, WALL+2, SEAM))
    tray = tray.cut(box(-1, 43.5, 6.4, WALL+2, 19, SEAM))
    tray = tray.cut(box(5.5, LENGTH-WALL-0.2, 7.0, 26.4, WALL+2, SEAM))
    # Both straight flexes can leave the tray with the lid removed.
    tray = tray.cut(box(WIDTH-WALL-0.2, LCD_Y-0.2, FRONT, WALL+2, LCD_WIDTH-1.4, SEAM))

    lid = box(0, 0, SEAM, WIDTH, LENGTH, BACK, RADIUS)
    # Return wall closes the flex edge. A gap around its ends avoids a rigid press fit.
    lid = lid.union(box(WIDTH-WALL, LCD_Y+0.2, FRONT+0.35,
                        WALL, LCD_WIDTH-2.2, SEAM-FRONT-0.35))
    for x, y, w, l in [(1.9, 9, 1.2, 17), (6, 1.9, 11, 1.2), (42, LENGTH-3.1, 17, 1.2)]:
        lid = lid.union(box(x, y, SEAM-1.2, w, l, 1.2))
    # Short guides on the rear lid for tape-mounted, connector-inward board envelopes.
    for x, y, w, l in [(5, 42.3, 12, 1.2), (5, 62.5, 12, 1.2),
                        (4.3, 72, 1.2, 12), (31.9, 72, 1.2, 12)]:
        lid = lid.union(box(x, y, SEAM-1.5, w, l, 1.5))
    return {"tray": tray.clean(), "lid": lid.clean()}


def flat_tail(outline, y_native_to_case, z):
    # Input pairs are (distance past bottom edge, distance from native front-left).
    points = [(LCD_X+LCD_LENGTH+d, y_native_to_case-u) for d, u in outline]
    return cq.Workplane("XY").polyline(points).close().extrude(0.20).translate((0, 0, z))


def tails():
    # Nominal tip spans/lengths from the drawing. Shoulders and layer heights schematic.
    return {
        "LCD_tail_flat_reference": flat_tail([(0,12.14),(0,45.94),(14,45.94),(14,29.75),
            (52.30,29.75),(52.30,20.25),(14,20.25),(14,12.14)], LCD_Y+LCD_WIDTH, 3.1),
        "touch_tail_flat_reference": flat_tail([(0,4),(0,10.5),(11,10.5),(11,12),(24,12),
            (24,9),(34.95,9),(34.95,5.5),(24,5.5),(24,2),(11,2),(11,4)], LCD_Y+LCD_WIDTH, 2.0),
    }


COLORS = {"tray":"#7c8b94", "lid":"#afbbc1", "panel":"#404d58", "cell":"#98bdad",
          "XIAO_Plus_envelope":"#609eb5", "SD_envelope":"#818fc1", "DAC_6309":"#386755",
          "LCD_tail_flat_reference":"#e6a64f", "touch_tail_flat_reference":"#c7802d"}


def part_color(name):
    rgb = bytes.fromhex(COLORS[name].lstrip("#"))
    return cq.Color(*(channel/255 for channel in rgb))


def volume_overlap(a, b):
    return sum(s.Volume() for s in a.intersect(b).solids().vals())


def connected_surface(mesh):
    # Traverse shared edges. A watertight STL can still contain detached closed shells.
    neighbors = [[] for _ in mesh.faces]
    for a, b in mesh.face_adjacency:
        neighbors[a].append(b)
        neighbors[b].append(a)
    seen = {0}
    pending = [0]
    while pending:
        for face in neighbors[pending.pop()]:
            if face not in seen:
                seen.add(face)
                pending.append(face)
    return len(seen) == len(mesh.faces)


def build():
    shell = enclosure()
    electronics = module_shapes()
    parts = shell | electronics
    for (a, sa), (b, sb) in combinations(parts.items(), 2):
        assert volume_overlap(sa, sb) < 0.001, f"interference: {a} and {b}"
    # Keep the extra 0.80 mm rear locator height free even with rectangular envelopes.
    locators = box(LCD_X, LCD_Y, LCD_Z+LCD_THICK, LCD_LENGTH, LCD_WIDTH, 0.80)
    for name in ("lid", "XIAO_Plus_envelope", "SD_envelope"):
        assert volume_overlap(locators, parts[name]) < 0.001, name
    flexes = tails()
    for name, tail in flexes.items():
        for other, solid in (electronics | {"tray": shell["tray"]}).items():
            assert volume_overlap(tail, solid) < 0.001, (name, other)
    assert volume_overlap(*flexes.values()) < 0.001
    # Leave the entire pouch top plus 1.5 mm unobstructed, including the lid guides.
    spare = box(PACK_X, PACK_Y, PACK_Z+PACK[2], PACK[0], PACK[1], 1.5)
    for name, solid in parts.items():
        assert volume_overlap(spare, solid) < 0.001, name

    for name, part in shell.items():
        print_part = part if name == "tray" else part.rotate((0,0,0), (1,0,0), 180).translate((0,LENGTH,DEPTH))
        assert len(print_part.solids().vals()) == 1 and print_part.val().isValid(), name
        target = HERE / f"{name}.stl"
        cq.exporters.export(print_part, str(target), tolerance=0.025, angularTolerance=0.1)
        mesh = trimesh.load_mesh(target)
        assert mesh.is_volume and mesh.is_watertight and connected_surface(mesh), name
        assert abs(mesh.bounds[0,2]) < 0.001, name

    assembly = cq.Assembly(name="YT280_one_cell_fit_sample")
    for name, solid in parts.items():
        assembly.add(solid, name=name, color=part_color(name))
    assembly.export(str(HERE / "assembly.step"))
    # A separate open configuration makes the ribbon lengths and side access inspectable.
    open_tray = cq.Assembly(name="Flat_flex_trial")
    for name, solid in ({"tray":shell["tray"], "panel":electronics["panel"]} | flexes).items():
        open_tray.add(solid, name=name, color=part_color(name))
    open_tray.export(str(HERE / "flat_flex_trial.step"))
    print("Solid overlap, pin relief, straight tail exit, 1.5 mm cell reserve and both STL checks passed.")


if __name__ == "__main__":
    build()
