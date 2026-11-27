"""Place unscaled component geometry in the carrier's mechanical datum (mm)."""
import json
import sys
from functools import lru_cache
import cadquery as cq
import carrier as C
from geometry import box, peg

VENDOR = C.HERE / "vendor"
SHARED = C.HERE.parents[1] / "revision_04"
sys.path.insert(0, str(SHARED))
from make_components import step_parts

@lru_cache(maxsize=None)
def model(file):
    return cq.importers.importStep(str(VENDOR/file))

def socket(t):
    # KiCad's STEP +X follows increasing land numbers. The mouth is at local -Y.
    return model(f"FH12-{t.pins}S.step").rotate((0,0,0),(0,0,1),90).translate((t.mouth-4.4,t.y,C.TOP))

def sd_board():
    return model("4682.step").rotate((0,0,0),(0,0,1),180).translate((*C.SD,C.TOP+.30))

def installed_card():
    # X1 R180 at (19.685, 6.731) on Adafruit's Eagle board. The middle
    # dashed outline is the latched position; the outer outline is ejected.
    rear=6.731+16.92
    left=19.685-11.29
    outline=[(.85,0),(10.15,0),(11,-.85),(11,-14.7),(10.7,-15),(1.70,-15),
             (1.70,-9.5),(0,-7.85),(0,-7.2),(.55,-6.6),(0,-6),(0,-.85)]
    plate=cq.Workplane("XY").polyline(outline).close().extrude(.70)
    plate=plate.union(box(.85,-.65,.70,9.3,.64,.30))
    card=plate.translate((left,rear,2.50)).rotate((0,0,0),(0,0,1),180)
    return card.translate((*C.SD,C.TOP+.30))

def passive(ref,x,y):
    return model(ref[0]+"_0805_2012Metric.step").translate((x,y,C.TOP))

def battery_housing():
    # PHR-2 drawing, viewed from the side. The two apertures follow its 2 mm pitch.
    # The factory manual identifies the PH family only. Internal crimps are omitted.
    profile=[(0,.55),(.60,.55),(.60,0),(6.35,0),(6.35,1.15),(6.85,1.65),
             (6.85,3.30),(6.35,3.30),(6.35,4.50),(5.25,4.50),(4.85,4.10),(0,4.10)]
    body=cq.Workplane("XZ").polyline(profile).close().extrude(5.8).translate((35.65,88.05,6.45))
    for y in (83.15,85.15):
        body=body.cut(box(35.60,y,7.55,7.0,1.65,1.8))
    return body

@lru_cache(maxsize=1)
def xiao_parts():
    """Plus V1.0 PCB and placements, with shared package geometry from Seeed's STEP."""
    spec=json.loads((VENDOR/"xiao_plus_layout.json").read_text())
    fp=spec["footprints"]
    mx,my=C.XIAO
    ox,oy=fp["U2"]["at"][:2]
    def case(x,y):
        return (mx+y-oy,my+x-ox)
    def position(ref):
        return case(*fp[ref]["at"][:2])

    # Board perimeter from Edge.Cuts. The other loops in this file are shield slots.
    edges=[]
    for segment in spec["outline"]:
        xyz=[cq.Vector(*case(*pt),C.TOP) for pt in segment]
        edges.append(cq.Edge.makeLine(*xyz) if len(xyz)==2 else cq.Edge.makeThreePointArc(*xyz))
    loops=cq.Wire.combine(edges,tol=.012)
    outline=max(loops,key=lambda w:w.Length())
    board=cq.Solid.extrudeLinear(outline,[w for w in loops if w is not outline],(0,0,spec["thickness"]))
    pcb=cq.Workplane(obj=board)
    rings=[]
    top=C.TOP+spec["thickness"]
    for pad in fp["U2"]["pads"]:
        if "drill" not in pad:
            continue
        u,v=pad["at"]
        x,y=mx-u,my+v
        pcb=pcb.cut(peg(x,y,C.TOP-.02,pad["drill"],spec["thickness"]+.04))
        ring=cq.Workplane("XY").circle(pad["size"][0]/2).circle(pad["drill"]/2).extrude(.025)
        rings.append(ring.translate((x,y,top)).val())
    # Clip the edge plating to the routed PCB silhouette.
    plating=cq.Workplane(obj=cq.Compound.makeCompound(rings)).intersect(
        cq.Workplane(obj=cq.Solid.extrudeLinear(outline,[],(0,0,spec["thickness"]+.05))))
    parts={"XIAO_PCB":pcb,"XIAO_lands":plating}
    packages=list(step_parts(SHARED/"vendor/XIAO-ESP32S3 v2.step"))
    def placed(rows,x,y,seat,alignment="center"):
        solids=[shape.moved(loc).rotate((0,0,0),(1,0,0),90).rotate((0,0,0),(0,0,1),180)
                for _,shape,loc,_ in rows]
        obj=cq.Compound.makeCompound(solids)
        b=obj.BoundingBox()
        ax=b.xmin if alignment=="mouth" else (b.xmin+b.xmax)/2
        return cq.Workplane(obj=obj.translate((x-ax,y-(b.ymin+b.ymax)/2,seat)))
    # The socket front in Seeed's Plus TOP.dxf is at sheet Y=92.8646.
    usb_rows=[r for r in packages if r[0].startswith(("BOSS-","MIRROR","CHAMFER","CUT-"))]
    port_x,port_y=case(fp["USB0"]["at"][0],92.8646)
    parts["XIAO_USB"]=placed(usb_rows,port_x,port_y,top-1,"mouth")
    # Seeed's SKTAAAE010 switch and U.FL package names match the Plus ECAD.
    for ref in ("K1","K2"):
        rows=[r for r in packages if r[0] in ("Body","Pins") and r[1].moved(r[2]).BoundingBox().zmin < -8]
        parts["XIAO_"+ref]=placed(rows,*position(ref),top-1)
    antenna=[r for r in packages if r[0].startswith("U.FL-")]
    parts["XIAO_antenna"]=placed(antenna,*position("ANT1"),top-1)
    # Shared shield outline. Register to the midpoints of the Plus PCB's shield slots.
    slots=[w.BoundingBox().center for w in loops if w is not outline]
    shield=[r for r in packages if r[0]=="Shield"]
    parts["XIAO_shield"]=placed(shield,(min(s.x for s in slots)+max(s.x for s in slots))/2,
                               (min(s.y for s in slots)+max(s.y for s in slots))/2,top-1)
    shield_shape=parts["XIAO_shield"]
    section=cq.Workplane("XY",origin=(0,0,top-.30)).newObject([shield_shape.val()]).section()
    tabs=[w.BoundingBox().center for w in section.val().Wires()]
    parts["XIAO_shield"]=shield_shape.translate((sum(v.x for v in slots)/len(slots)-sum(v.x for v in tabs)/len(tabs),0,0))
    # Hirose DF40C-30DP outline and two terminal rows from Seeed's J3 land data.
    x,y=position("J3")
    housing=box(x-2.97/2,y-7.52/2,top,2.97,7.52,1.14)
    housing=housing.cut(box(x-.72,y-3.15,top+.28,1.44,6.3,1))
    pieces=[housing.val()]
    for pad in fp["J3"]["pads"]:
        if pad["name"].isdigit():
            u,v=pad["at"]
            pieces.append(box(x+v-.20,y+u-.085,top,.40,.17,.18).val())
    parts["XIAO_J3"]=cq.Workplane(obj=cq.Compound.makeCompound(pieces))
    return parts

def usb_axis():
    # The port tongue is centred in the metal receptacle. Use the Seeed STEP datum.
    usb=xiao_parts()["XIAO_USB"]
    tongue=next(s for s in usb.solids().vals() if 6.69<s.BoundingBox().ylen<6.71)
    centre=tongue.BoundingBox().center
    return centre.y,centre.z
