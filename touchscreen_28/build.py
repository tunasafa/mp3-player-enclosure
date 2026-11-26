"""One-cell YT280S030-DCT mechanical fit sample. Coordinates in mm, viewed from rear."""
from math import pi, sin, cos
from itertools import combinations
import carrier as C
from pathlib import Path

import cadquery as cq
import trimesh

HERE = Path(__file__).resolve().parent
WIDTH, LENGTH, DEPTH = 82.0, 92.0, 14.4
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


def substrate():
    pcb = cq.Workplane("XY").polyline(C.OUTLINE).close().extrude(C.THICKNESS).translate((0,0,C.PCB_Z))
    holes = [(p.x,p.y,p.drill) for p in C.lands() if p.drill]
    holes.extend((x,y,1.8) for x,y in C.LOCATORS)
    for x,y,d in holes:
        pcb = pcb.cut(peg(x,y,C.PCB_Z-0.1,d,C.THICKNESS+0.2))
    return pcb


def socket(t):
    width = t.body_width
    body = box(t.mouth-6.4,t.y-width/2,C.TOP,6.4,width,2)
    # Sectioned mating opening. The finished stiffener passes between the two jaws.
    tail_width = (t.pins-1)*0.5 + 1.0
    return body.cut(box(t.tip-0.15,t.y-tail_width/2-0.15,C.MATE_Z-0.21,
                        C.ENGAGE+0.25,tail_width+0.3,0.42))


def route_point(t, s, offset):
    # Signed offset from the neutral axis. Both legs are tangent to the semicircle.
    a = max(0, min(pi, (s-t.lead)/t.radius))
    if s <= t.lead:
        return (C.ROOT_X+s,t.root_z+offset)
    if s >= t.lead+pi*t.radius:
        return (C.ROOT_X+2*t.lead+pi*t.radius-s,C.MATE_Z-offset)
    return (C.ROOT_X+t.lead+(t.radius-offset)*sin(a),
            t.root_z+t.radius-(t.radius-offset)*cos(a))


def ribbon_section(t, start, end, ymin, ymax, thickness):
    limits = [start] + [v for v in (t.lead,t.lead+pi*t.radius) if start<v<end] + [end]
    wp = cq.Workplane("XZ",origin=(0,ymax,0)).moveTo(*route_point(t,start,thickness/2))
    def edge(wp,a,b,offset):
        if t.lead < (a+b)/2 < t.lead+pi*t.radius:
            return wp.threePointArc(route_point(t,(a+b)/2,offset),route_point(t,b,offset))
        return wp.lineTo(*route_point(t,b,offset))
    for a,b in zip(limits,limits[1:]):
        wp = edge(wp,a,b,thickness/2)
    wp = wp.lineTo(*route_point(t,end,-thickness/2))
    for a,b in reversed(list(zip(limits,limits[1:]))):
        wp = edge(wp,b,a,-thickness/2)
    return wp.close().extrude(ymax-ymin)


def folded_parts():
    parts = {}
    for t,sections in [
        (C.LCD, [(0,14,43.06,76.86,.18),(14,47.3,59.25,68.75,.18),
                 (47.3,52.3,59.25,68.75,.30)]),
        (C.TOUCH, [(0,13.3,78.5,85,.18),(13.3,24,77,87,.18),
                   (24,30.95,80,83.5,.18),(30.95,34.95,80,83.5,.30)])]:
        pieces = [ribbon_section(t,*section) for section in sections]
        solid = pieces[0]
        for piece in pieces[1:]:
            solid = solid.union(piece)
        parts[t.ref+"_ribbon"] = solid
        parts[t.ref+"_socket"] = socket(t)
    # Schematic controller island on the straight return leg of the narrow tail.
    x,_ = route_point(C.TOUCH,22.8,0)
    parts["touch_controller_reserve"] = box(x,78.1,C.MATE_Z+.09,7.5,7.8,1.1)
    return parts


def carrier_parts():
    parts = {"carrier":substrate(), **folded_parts(),
             "battery_plug_space":box(32.5,39.0,5.65,16.5,7.5,6.5,.55)}
    for n,y in enumerate((C.SD[1]+3.6,C.SD[1]+20)):
        parts[f"SD_shim_{n+1}"] = box(3.7,y,C.TOP,2.3,2.3,.3)
    for ref,_,x,y,*_ in C.PASSIVES:
        parts[ref] = box(x-1,y-.625,C.TOP,2,1.25,0.65)
    return parts


def wire(points, diameter):
    """Round centreline elbows for a nominal insulated-wire corridor."""
    points = [cq.Vector(*p) for p in points]
    edges = []
    previous = points[0]
    for a,b,c in zip(points,points[1:],points[2:]):
        incoming,outgoing = (a-b).normalized(), (c-b).normalized()
        trim = min(.75,(a-b).Length/3,(c-b).Length/3)
        start,finish = b + incoming*trim,b + outgoing*trim
        edges.append(cq.Edge.makeLine(previous,start))
        edges.append(cq.Edge.makeBezier([start,b,finish]))
        previous = finish
    edges.append(cq.Edge.makeLine(previous,points[-1]))
    path = cq.Wire.assembleEdges(edges)
    profile = cq.Plane(origin=points[0],normal=(points[1]-points[0]).normalized())
    return cq.Workplane(profile).circle(diameter/2).sweep(path)


def harness():
    parts = {}
    for i,(tx,ty) in enumerate(C.DAC_PADS):
        if i<7:
            x,y = DAC_X+2.54, DAC_FAR_Y-(1.905+i*2.54)
        else:
            x,y = DAC_X+22.86, DAC_FAR_Y-17.145
        parts[f"DAC_lead_{i+1}"] = wire([(x,y,DAC_Z+1.57),(x,y,10.1),
            (tx,y,10.1),(tx,ty,10.1),(tx,ty,C.TOP)],.55)
    # Keyed pair in the bay. Wire diameters and free lengths are fit assumptions.
    for i,(tx,ty) in enumerate(C.BATTERY_PADS):
        h = 8.4+1.4*i
        parts[f"cell_lead_{i+1}"] = wire([(PACK_X,34.8+.65*i,h),(28.3-.8*i,34.8+.65*i,h),
            (28.3-.8*i,41.0+2.4*i,h),(32.5,41.0+2.4*i,h)],.8)
        parts[f"pigtail_{i+1}"] = wire([(49,41.0+2.4*i,h),(tx,41.0+2.4*i,h),
                                         (tx,ty,h),(tx,ty,C.TOP)],.8)
    return parts


def module_shapes():
    lcd = box(LCD_X, LCD_Y, LCD_Z, LCD_LENGTH, LCD_WIDTH, LCD_THICK)
    pack = box(PACK_X, PACK_Y, PACK_Z, *PACK)
    sx,sy = C.SD
    sd = box(0,0,C.TOP+.3,25.4,22.86,1.6,2.54)
    for u in (2.54,22.86):
        sd = sd.cut(peg(u,20.32,C.TOP,2.5,2.0))
    sd = sd.union(box(5.4,6.65,C.TOP+1.9,14.45,15.65,1.9))
    sd = sd.rotate((0,0,0),(0,0,1),90).translate((sx,sy,0))
    # USB nose overhangs the module body on the -X side.
    mx,my = C.XIAO
    xiao = box(mx-10.5,my-8.9,C.TOP,21,17.8,1.4,.7)
    xiao = xiao.union(box(mx-12.0,my-4.6,C.TOP+1.4,7.8,9.2,3.4))
    xiao = xiao.union(box(mx-3.7,my-7.7,C.TOP+1.4,13.3,15.4,3.6,.7))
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
    tray = tray.union(box(PACK_X+6, 37.05, FRONT, 30, 1.2, 1.4))
    # Three rests at the original DAC mounting holes, two undersize locating pins.
    for index, (u, v) in enumerate([(2.54, 22.86), (29.21, 2.54), (29.21, 22.86)]):
        x, y = DAC_X + v, DAC_FAR_Y - u
        tray = tray.union(peg(x, y, FRONT, 4.4, DAC_Z-FRONT))
        if index != 2:
            tray = tray.union(peg(x, y, DAC_Z, 1.8, 1.0))
    # Open-topped port notches support vertical loading. Generous for bench plugs.
    jack_x = DAC_X + 16.75915
    tray = tray.cut(box(jack_x-4.2, -1, FRONT, 8.4, WALL+2, SEAM))
    tray = tray.cut(box(-1, C.XIAO[1]-6.25, C.TOP+1.0, WALL+2, 12.5, SEAM))
    # Card and USB share the left edge. The card breakout sits partly in a
    # recess below its slot, with a wide drop-in notch for the module body.
    tray = tray.cut(box(-1,C.SD[1]-.35,C.TOP+.2,WALL+2,26.1,SEAM))
    # The populated board stays in the tray when the lid lifts. Two lower pins
    # locate it. The rear edge rests on a shelf tied into the perimeter wall.
    for x,y in C.LOCATORS:
        tray = tray.union(peg(x,y,FRONT,2.0,C.PCB_Z-FRONT))
        tray = tray.union(peg(x,y,C.PCB_Z,1.3,C.THICKNESS))
    tray = tray.union(box(29.5,89.35,FRONT,29.0,1.5,C.PCB_Z-FRONT))
    # Both straight flexes can leave the tray with the lid removed.
    tray = tray.cut(box(WIDTH-WALL-0.2, LCD_Y-0.2, FRONT, WALL+2, LCD_WIDTH-1.4, SEAM))

    lid = box(0, 0, SEAM, WIDTH, LENGTH, BACK, RADIUS)
    # Return wall closes the flex edge. A gap around its ends avoids a rigid press fit.
    lid = lid.union(box(WIDTH-WALL, LCD_Y+0.2, FRONT+0.35,
                        WALL, LCD_WIDTH-2.2, SEAM-FRONT-0.35))
    for x, y, w, l in [(1.9, 9, 1.2, 17), (6, 1.9, 11, 1.2), (42, LENGTH-3.1, 17, 1.2)]:
        lid = lid.union(box(x, y, SEAM-1.2, w, l, 1.2))
    # Close the two ends of the SD drop-in notch above the module substrate.
    outer = box(0,0,0,WIDTH,LENGTH,DEPTH,RADIUS)
    for ya,yb in [(C.SD[1]+.1,C.SD[1]+4.9),(C.SD[1]+21.5,C.SD[1]+25.3)]:
        land = box(0,ya,C.TOP+2.25,WALL,yb-ya,SEAM-C.TOP-2.25)
        lid = lid.union(land.intersect(outer))
    # The shims under the SD board and these matching stops limit card insertion loads.
    for y in (C.SD[1]+4.05,C.SD[1]+21.1):
        lid = lid.union(peg(4.8,y,C.TOP+2.1,1.7,SEAM-C.TOP-2.1))
    for x,y in C.SEATS:
        # Capture lands sit above bare FR4 with a 0.2 mm lift allowance.
        lid = lid.union(peg(x,y,C.TOP+.2,2.1,SEAM-C.TOP-.2))
    return {"tray": tray.clean(), "lid": lid.clean()}


def flat_tail(outline, y_native_to_case, z):
    # Input pairs are (distance past bottom edge, distance from native front-left).
    points = [(LCD_X+LCD_LENGTH+d, y_native_to_case-u) for d, u in outline]
    return cq.Workplane("XY").polyline(points).close().extrude(0.20).translate((0, 0, z))


def tails():
    # Nominal tip spans/lengths from the drawing. Shoulders and layer heights schematic.
    return {
        "LCD_tail_flat_reference": flat_tail([(0,12.14),(0,45.94),(14,45.94),(14,29.75),
            (52.30,29.75),(52.30,20.25),(14,20.25),(14,12.14)], LCD_Y+LCD_WIDTH, C.LCD.root_z),
        "touch_tail_flat_reference": flat_tail([(0,4),(0,10.5),(11,10.5),(11,12),(24,12),
            (24,9),(34.95,9),(34.95,5.5),(24,5.5),(24,2),(11,2),(11,4)], LCD_Y+LCD_WIDTH, 2.0),
    }


COLORS = {"tray":"#7c8b94", "lid":"#afbbc1", "panel":"#404d58", "cell":"#98bdad",
          "XIAO_Plus_envelope":"#609eb5", "SD_envelope":"#818fc1", "DAC_6309":"#386755",
          "LCD_tail_flat_reference":"#e6a64f", "touch_tail_flat_reference":"#c7802d"}


COLORS.update({f"DAC_lead_{n}":"#a4aab0" for n in range(1,9)})
for group in ("cell_lead","pigtail"):
    COLORS[group+"_1"] = "#c6433c"
    COLORS[group+"_2"] = "#343638"
COLORS.update({"SD_shim_1":"#aaa8a1","SD_shim_2":"#aaa8a1"})
COLORS["battery_plug_space"] = "#bd8884"
COLORS.update({"carrier":"#31785e","J1_socket":"#63585a","J2_socket":"#63585a",
               "J1_ribbon":"#db9b40","J2_ribbon":"#eeae60","touch_controller_reserve":"#383b37"})
COLORS.update({row[0]:"#756655" for row in C.PASSIVES})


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
    parts = shell | electronics | carrier_parts() | harness()
    for (a, sa), (b, sb) in combinations(parts.items(), 2):
        assert volume_overlap(sa, sb) < 0.001, f"interference: {a} and {b}"
    # Keep the extra 0.80 mm rear locator height free even with rectangular envelopes.
    locators = box(LCD_X, LCD_Y, LCD_Z+LCD_THICK, LCD_LENGTH, LCD_WIDTH, 0.80)
    for name in ("lid", "carrier","XIAO_Plus_envelope", "SD_envelope"):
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

    # Straight insertion corridors for USB, microSD and the headphone plug.
    for probe in [box(-6,C.XIAO[1]-5.25,C.TOP+1.15,8,10.5,3.85),
                  box(-7,C.SD[1]+7.8,C.TOP+1.65,10,12,1.6),
                  box(DAC_X+16.75915-3,-7,DAC_Z+3.87248-3,6,9,6)]:
        for n in ("tray","lid","carrier"):
            assert volume_overlap(probe,parts[n]) < 0.001, ("port",n)
    for t in (C.LCD,C.TOUCH):
        # Open-lid actuator/tool envelope above the connector.
        sweep = box(t.mouth-5.0,t.y-t.body_width/2,C.TOP+2.01,6.5,t.body_width,2.5)
        for name,solid in parts.items():
            if name!="lid":
                assert volume_overlap(sweep,solid)<0.001, ("latch",t.ref,name)
    pack_max = box(PACK_X,2.45,PACK_Z,50,34,10+1.5)
    for name,solid in parts.items():
        if name!="cell" and not name.startswith("cell_lead_"):
            assert volume_overlap(pack_max,solid)<.001, ("103450 reserve",name)
    for name, part in (shell | {"carrier_blank":parts["carrier"].translate((0,0,-C.PCB_Z))}).items():
        print_part = part if name != "lid" else part.rotate((0,0,0), (1,0,0), 180).translate((0,LENGTH,DEPTH))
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
