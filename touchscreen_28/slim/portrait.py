"""Serviceable portrait enclosure, built in the display drawing datum (millimetres)."""
from itertools import combinations
import components as HW
import cadquery as cq
import trimesh
import carrier as C

from geometry import box, peg, wire, substrate, folded_parts, volume_overlap, connected_surface

X0,Y0,WIDTH,LENGTH = C.X0,C.Y0,C.WIDTH,C.LENGTH
DEPTH = 12.9
SKIN,ROOF,WALL,SPLIT = .60,.65,1.15,5.25
GLASS_X, GLASS_Y, GLASS_Z = C.ROOT_X-69.2,39.,C.PANEL_FACE
GLASS_TOP = GLASS_Z+4.08
CELL_X, CELL_Y, CELL_Z = 77.6,39.,.75
DAC_X,DAC_FAR,DAC_Z = -1.45,70.55,5.68
SCREWS = [(x,y) for x in (32.1,95.) for y in (37.35,90.65)]
RADIUS = 5.3
SD_BULGE = 1.55
LIP_Z = .40
LCD_OVERLAP = 1.25  # From the module outline. Minimum overlap on the smaller glass is 0.90.
PORT_FACE_GAP = .20
JACK_X,JACK_Z = DAC_X+16.75915,DAC_Z+3.87248
JACK_FACE_Y = 37.06  # Leading circular face in the registered #6309 STEP.
COLORS = {"microSD_card":"#242529","SD_4682":"#516463","PH_housing":"#e9e4da","J4_header":"#e4ddc9","DAC_6309":"#386755",
          "tray":"#465459","lid":"#58676a","panel":"#a4a9a7","pixels":"#1c292f",
          "cell":"#a8b8b5"}
COLORS.update({f"DAC_lead_{n}":"#a4aab0" for n in range(1,9)})
COLORS.update({"cell_lead_1":"#c6433c","cell_lead_2":"#343638"})
COLORS.update({f"button_{i}":"#d9dcd6" for i in (1,2,3)})
COLORS.update({"SD_shim_1":"#aaa8a1","SD_shim_2":"#aaa8a1"})
COLORS.update({"carrier":"#31785e","J1_socket":"#63585a","J2_socket":"#63585a",
               "J1_ribbon":"#db9b40","J2_ribbon":"#eeae60","touch_controller_reserve":"#383b37"})
PART_COLORS = {"R":"#2b2d2f","C":"#8a6a4f","S":"#8f9496"}
COLORS.update({row[0]:PART_COLORS.get(row[0][0],"#303335") for row in C.copper()["parts"]})


COLORS.update({"XIAO_Plus":"#33393b","XIAO_PCB":"#233839","XIAO_lands":"#bda16b","XIAO_USB":"#b4bbbd",
               "XIAO_antenna":"#c5a36c","XIAO_shield":"#a9afb3","XIAO_K1":"#505352",
               "XIAO_K2":"#505352","XIAO_J3":"#51484a"})

def back_profile(offset=0):
    # Two tangent ramps thin the body over the low SD and flex hardware.
    high,low=DEPTH-offset,11.3-offset
    return (cq.Workplane("XZ",origin=(0,Y0+WIDTH+1,0)).moveTo(X0-1,-2)
            .lineTo(X0-1,high).lineTo(43.5,high)
            .bezier([(47.3,high),(49.4,low),(53.2,low)],includeCurrent=True)
            .lineTo(67.5,low)
            .bezier([(71.3,low),(73.4,high),(77.2,high)],includeCurrent=True)
            .lineTo(X0+LENGTH+1,high).lineTo(X0+LENGTH+1,-2).close().extrude(WIDTH+2+SD_BULGE))


def body_blank(inset,z,h):
    # Local, tangent-sided relief over the latched card. Tray and lid share the profile.
    base=box(X0+inset,Y0+inset,z,LENGTH-2*inset,WIDTH-2*inset,h,RADIUS-inset)
    y=Y0+inset
    extra=(cq.Workplane("XY").workplane(offset=z).moveTo(32,y)
           .bezier([(35,y),(38,y-SD_BULGE),(41,y-SD_BULGE)],includeCurrent=True)
           .lineTo(54,y-SD_BULGE)
           .bezier([(57,y-SD_BULGE),(60,y),(63,y)],includeCurrent=True)
           .lineTo(63,y+1).lineTo(32,y+1).close().extrude(h))
    return base.union(extra)

def skin_profile():
    exterior=body_blank(0,0,DEPTH)
    exterior=exterior.faces(">Z").edges().chamfer(.95)
    return exterior.faces("<Z").edges().chamfer(.45).intersect(back_profile())

def usb_section(width,height,start,end):
    return (cq.Workplane("YZ",origin=(start,0,0)).center(*HW.usb_axis())
            .slot2D(width,height).extrude(end-start))

def jack_section(radius,start,end):
    return (cq.Workplane("XZ",origin=(0,end,0)).center(JACK_X,JACK_Z)
            .circle(radius).extrude(end-start))

def port_faces():
    return HW.xiao_parts()["XIAO_USB"].val().BoundingBox().xmin-PORT_FACE_GAP,JACK_FACE_Y-PORT_FACE_GAP

def ports():
    u,j=port_faces()
    # An outer shoulder counterbore and a short final throat leave both connectors usable.
    usb=usb_section(9.70,3.90,X0-1,u-.35).union(usb_section(8.78,3.04,X0-1,u+.6))
    jack=jack_section(3.40,Y0-1,j-.35).union(jack_section(2.06,Y0-1,j+.6))
    return {"usb":usb,"audio":jack}

def case_parts():
    exterior=skin_profile()
    inner=body_blank(WALL,SKIN,DEPTH-SKIN-ROOF)
    body=exterior.cut(inner.intersect(back_profile(ROOF)))
    tray=body.intersect(box(X0-1,Y0-SD_BULGE-1,-1,LENGTH+2,WIDTH+SD_BULGE+2,SPLIT+1))
    # Rear-loaded glass seats on one continuous front-face land.
    window=box(GLASS_X+LCD_OVERLAP,GLASS_Y+LCD_OVERLAP,-1,
               69.2-2*LCD_OVERLAP,50-2*LCD_OVERLAP,2,.6)
    pocket=box(GLASS_X-.20,GLASS_Y-.20,LIP_Z,69.60,50.40,8,.18)
    tray=tray.cut(window).cut(pocket)
    lid=body.intersect(box(X0-1,Y0-SD_BULGE-1,SPLIT,LENGTH+2,WIDTH+SD_BULGE+2,DEPTH))
    # The outer step enters a register in the cover. Both remain single printable solids.
    lip=body_blank(0,SPLIT-.05,.65).cut(body_blank(.50,SPLIT-.10,.80))
    groove=body_blank(-.05,SPLIT-.05,.80).cut(body_blank(.65,SPLIT-.10,.90))
    tray=tray.union(lip)
    lid=lid.cut(groove)
    # Two edge rails and mounting-hole pins locate the intact headphone board.
    rail_relief=DAC_Z+.15-(SPLIT-.1)
    tray=tray.union(box(X0+.7,39.7,SPLIT-.25,4.75,29.3,DAC_Z-SPLIT+.25))
    tray=tray.union(peg(DAC_X+2.54,DAC_FAR-29.21,DAC_Z,1.6,.95))
    lid=lid.cut(box(X0+.55,39.55,SPLIT-.1,5.2,29.65,rail_relief))
    # A second ledge supports the opposite edge at the jack end, outside the glass.
    tray=tray.union(box(14.8,Y0+.8,SPLIT-.35,7.6,2.65,DAC_Z-SPLIT+.35))
    lid=lid.cut(box(14.65,Y0+.65,SPLIT-.1,7.9,2.95,rail_relief))
    for x,y in C.LOCATORS:
        tray=tray.union(peg(x,y,SKIN-.05,2.12,C.PCB_Z-SKIN+.05))
        tray=tray.union(peg(x,y,C.PCB_Z,1.32,C.THICKNESS))
    for x,y in C.SEATS[2:]:
        # Additional supports are clear of the glass XY projection.
        tray=tray.union(peg(x,y,SKIN-.05,1.90,C.PCB_Z-SKIN+.05))
    # The cell seats on the 0.60 mm front skin with allowance for 0.15 mm liner.
    for y in (50.,72.):
        tray=tray.union(box(CELL_X-.99,y,SKIN-.05,.65,7,1.35))
    for y in (CELL_Y-.95,CELL_Y+50+.35):
        tray=tray.union(box(83,y,SKIN-.05,7,.60,1.25,.28))
    tray=tray.union(box(CELL_X+34+.35,51,SKIN-.05,.63,21,1.25,.28))
    for x,y in SCREWS:
        tray=tray.union(peg(x,y,SKIN-.1,2.86,8.9-SKIN+.1))
        tray=tray.cut(peg(x,y,5.65,1.05,4))
        lid=lid.cut(peg(x,y,SPLIT-.1,3.08,9.0-SPLIT+.1))
        lid=lid.union(peg(x,y,9.00,2.96,DEPTH-9.00-.20))
        lid=lid.cut(peg(x,y,8.95,1.6,4.1)).cut(peg(x,y,DEPTH-1.0,2.92,1.2))
    # Board hold-down ends sit 0.20 mm above each support location.
    for x,y in C.SEATS[:3]:
        lid=lid.union(peg(x,y,C.TOP+.20,1.85,DEPTH-ROOF-C.TOP-.15))
    for x in (DAC_X+2.54,DAC_X+22.86):
        lid=lid.union(peg(x,DAC_FAR-29.21,DAC_Z+1.57+.23,2.0,DEPTH-ROOF-DAC_Z-1.57-.18))
    lid=lid.union(peg(DAC_X+22.86,DAC_FAR-29.21,DAC_Z+.85,1.5,.99))
    # Flat internal lands terminate ahead of the connector noses so the lid lifts vertically.
    u,j=port_faces()
    lid=lid.cut(usb_section(11.60,5.45,u,u+1))
    lid=lid.union(jack_section(3.80,Y0+.30,j)).cut(groove)
    # Three captive caps slide in from inside the cover and rest against its side wall.
    for x in C.BUTTON_X.values():
        lid=lid.cut(box(x-3.1,Y0+WIDTH-WALL-.5,6.42,6.2,WALL+1,1.96).edges("|Y").fillet(.7))
    for opening in ports().values():
        lid=lid.cut(opening)
        tray=tray.cut(opening)
    return {"tray":tray.clean(),"lid":lid.intersect(exterior).clean()}


def modules():
    panel=box(GLASS_X,GLASS_Y,GLASS_Z,69.2,50,4.08,.12)
    for x in (GLASS_X+.475,C.ROOT_X-.475):
        for y in (GLASS_Y+.48,GLASS_Y+49.52):
            panel=panel.union(peg(x,y,GLASS_TOP,.95,.8))
    pixels=box(GLASS_X+2.6,GLASS_Y+3.4,GLASS_Z,57.6,43.2,.025)
    panel=panel.cut(pixels)
    battery=box(CELL_X,CELL_Y,CELL_Z,34,50,10)
    dac=cq.importers.importStep(str(C.HERE.parents[1]/"revision_04/vendor/6309.step"))
    dac=dac.rotate((0,0,0),(0,0,1),-90).translate((DAC_X,DAC_FAR,DAC_Z))
    parts={"panel":panel,"pixels":pixels,"cell":battery,"SD_4682":HW.sd_board(),"microSD_card":HW.installed_card(),"PH_housing":HW.battery_housing(),"DAC_6309":dac,
           "J4_header":HW.battery_header(),"carrier":substrate()}
    parts["XIAO_Plus"]=cq.Workplane(obj=cq.Compound.makeCompound([w.val() for w in HW.xiao_parts().values()]))
    parts.update(folded_parts())
    for t in (C.LCD,C.TOUCH):
        parts[t.ref+"_socket"]=HW.socket(t)
    parts.update(HW.small_parts())
    for i,x in enumerate(C.BUTTON_X.values()):
        parts[f"button_{i+1}"]=HW.button_cap(x)
    for i,x in enumerate((C.SD[0]-4.1,C.SD[0]-20.5)):
        parts[f"SD_shim_{i+1}"]=box(x,C.SD[1]-20.1,C.TOP,2.,1.6,.3)
    return parts


def surface_details():
    """Zero-thickness face markings from the YT280S030-DCT drawing."""
    def face(x,y,z,w,h):
        points=[cq.Vector(px,py,z) for px,py in ((x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y))]
        return cq.Workplane(obj=cq.Face.makeFromWires(cq.Wire.makePolygon(points)))
    glass=face(GLASS_X+.35,GLASS_Y+.25,GLASS_Z,68.5,49.5)
    active=face(GLASS_X+2.60,GLASS_Y+3.40,GLASS_Z,57.60,43.20)
    details=[("panel","Touch cover glass","#141a1c",cq.Workplane(obj=glass.val().cut(active.val())))]
    for t in (C.LCD,C.TOUCH):
        pads=[]
        for i in range(t.pins):
            y=t.y+(i-(t.pins-1)/2)*.5
            pads.append(face(t.tip,y-.15,C.MATE_Z-.15,3.5,.30).val())
        details.append((t.ref+"_ribbon",t.ref+" flex contacts","#ceab58",
                       cq.Workplane(obj=cq.Compound.makeCompound(pads))))
    return details


def leads():
    parts={}
    for i,(tx,ty) in enumerate(C.DAC_PADS):
        x,y=(DAC_X+2.54,DAC_FAR-(1.905+i*2.54)) if i<7 else (DAC_X+22.86,DAC_FAR-17.145)
        lane=(24.55,23.89,23.23,22.57,21.91,20.74,19.75,19.93)[i]
        h=10.95 if i<7 else 11.65
        path=[(x,y,DAC_Z+1.57),(x,y,h),(lane,y,h),(lane,ty,h),(tx,ty,h),(tx,ty,C.TOP)]
        if i==6:
            path[3:4]=[(lane,39.65,h),(24.1,39.65,h)]
        parts[f"DAC_lead_{i+1}"]=wire(path,.50)
    for i in range(2):
        # Across the lower edge, above the buttons, then straight into the back of the plug.
        x=79.0+1.6*i
        h=9.0+.85*i
        y=90.15+.84*i
        lane=87.4+.85*i
        pin_y=C.BATTERY_JACK[1]-1+2*i
        parts[f"cell_lead_{i+1}"]=wire([(x,89,h),(x,y,h),(75.9-i*.9,y,h),(75.9-i*.9,lane,h),(44-i*1.4,lane,h),
            (44-i*1.4,pin_y,h),(39.5-i*.6,pin_y,HW.PIN_Z),(HW.JACK_X+1.2,pin_y,HW.PIN_Z)],.7)
    return parts


def aperture_probes():
    u,j=port_faces()
    return (usb_section(8.34,2.56,X0-4,u+.20),usb_section(9.15,3.40,X0-4,u-.36),
            jack_section(1.78,Y0-4,j+.20),jack_section(3.10,Y0-4,j-.36))


def portrait(shape):
    # Save in a reader-facing portrait datum. USB at top, grip below.
    return shape.rotate((0,0,0),(0,0,1),-90).translate((-Y0,X0+LENGTH,0))


def build():
    everything=case_parts() | modules() | leads()
    # The factory-fitted parts sit still together, so test them as one body against the rest.
    # KiCad's courtyard check already covers their spacing from each other.
    small=[n for n,_ in HW.small_parts()]
    switches={n:everything[n] for n in C.BUTTON_X}
    parts={n:s for n,s in everything.items() if n not in small}
    parts["fitted_parts"]=cq.Workplane(obj=cq.Compound.makeCompound([v for n in small for v in everything[n].solids().vals()]))
    # Closed-latch library models simplify the compliant contacts. Report their
    # intersection with the seated stiffener separately, bounded to the insertion zone.
    for (a,sa),(b,sb) in combinations(parts.items(),2):
        if {a,b}=={"microSD_card","SD_4682"}:
            # The breakout STEP has rigid spring contacts and a schematic socket interior.
            common=sa.intersect(sb)
            cage=parts["SD_4682"].solids().vals()[1].BoundingBox()
            inside=box(cage.xmin,cage.ymin,cage.zmin,cage.xlen,cage.ylen,cage.zlen)
            assert sum(v.Volume() for v in common.cut(inside).solids().vals())<.001
            continue
        socket_pair=next((t for t in (C.LCD,C.TOUCH)
                          if {a,b}=={t.ref+"_ribbon",t.ref+"_socket"}),None)
        if socket_pair:
            t=socket_pair
            zone=box(t.tip-.01,t.y-t.body_width/2,C.MATE_Z-.16,C.ENGAGE+.02,t.body_width,.32)
            common=sa.intersect(sb)
            assert sum(v.Volume() for v in common.cut(zone).solids().vals())<.001,(a,b)
            print(f"{t.ref}: seated stiffener intersects closed library model by {sum(v.Volume() for v in common.solids().vals()):.3f} mm3; confirm on sample.")
            continue
        v=volume_overlap(sa,sb)
        if v>.001:
            raise ValueError(f"{a} / {b}: {v:.4f} mm3")
    reserve=box(CELL_X,CELL_Y,CELL_Z,34,50,11.5)
    for n,s in parts.items():
        if n!="cell" and not n.startswith("cell_lead_"):
            assert volume_overlap(reserve,s)<.001,("cell reserve",n)
    assert parts["panel"].val().distance(parts["DAC_6309"].val()) >= .25-1e-6,"display-to-DAC gap"
    posts=box(GLASS_X,GLASS_Y,GLASS_TOP,69.2,50,.80)
    for n,s in parts.items():
        if n not in ("tray","panel"):assert volume_overlap(posts,s)<.001,("rear panel posts",n)
    for t in (C.LCD,C.TOUCH):
        sweep=box(t.mouth-5,t.y-t.body_width/2,C.TOP+2.01,6.5,t.body_width,2.5)
        for n,s in parts.items():
            if n!="lid":assert volume_overlap(sweep,s)<.001,("open latch",t.ref,n)
    for trial in aperture_probes():
        for n in ("tray","lid","carrier"):
            assert volume_overlap(trial,parts[n])<.001,("plug passage",n)
    # The battery plug slides straight out of J4 with everything else in place.
    plug=parts["PH_housing"].val().BoundingBox()
    path=box(plug.xmin,plug.ymin,plug.zmin,plug.xlen+6.6,plug.ylen,plug.zlen)
    for n,s in parts.items():
        if n not in ("PH_housing","J4_header","lid","cell_lead_1","cell_lead_2"):
            assert volume_overlap(path,s)<.001,("battery plug removal",n)
    # Each cap travels far enough to click its switch, and cannot fall out of the cover.
    for i,ref in enumerate(C.BUTTON_X):
        cap=parts[f"button_{i+1}"]
        assert volume_overlap(cap.translate((0,-.30,0)),parts["lid"])<.001,("cap travel",ref)
        assert volume_overlap(cap.translate((0,-.06,0)),switches[ref])<.001<volume_overlap(cap.translate((0,-.25,0)),switches[ref]),("cap reach",ref)
        assert volume_overlap(cap.translate((0,.30,0)),parts["lid"])>.5,("cap retention",ref)
    # Check insertion up to the receptacle faces. The USB tongue, SD spring
    # contacts and actual plug overmould require a physical mating test.
    usb=parts["XIAO_Plus"]
    face=HW.xiao_parts()["XIAO_USB"].val().BoundingBox().xmin
    usb_approach=aperture_probes()[0].intersect(box(X0-6,Y0,0,face-X0+6,WIDTH,DEPTH))
    assert volume_overlap(usb_approach,usb)<.001
    u,j=port_faces()
    usb_land=usb_section(9.60,3.82,u-.14,u-.04).cut(usb_section(8.82,3.08,u-.16,u))
    jack_land=jack_section(2.80,j-.14,j-.04).cut(jack_section(2.09,j-.16,j))
    for land in (usb_land,jack_land):
        assert abs(volume_overlap(land,parts["lid"])-land.val().Volume())<.002,"continuous port face land"
    for x,y in SCREWS:
        washer=peg(x,y,DEPTH-1.09,2.80,.06).cut(peg(x,y,DEPTH-1.12,1.68,.12))
        assert abs(volume_overlap(washer,parts["lid"])-washer.val().Volume())<.001,"under-head gasket land"
        floor=peg(x,y,5.48,.95,.12)
        assert abs(volume_overlap(floor,parts["tray"])-floor.val().Volume())<.001,"blind screw pilot"
    # Card ejection/removal happens above the tray after the cover is lifted.
    card=parts["microSD_card"]
    c=card.val().BoundingBox()
    path=box(c.xmin,c.ymin-17,c.zmin,c.xlen,c.ylen+17,c.zlen)
    for name in ("tray","carrier","DAC_6309"):
        assert volume_overlap(path,parts[name])<.001,("card removal",name)
    wall=box(c.xmin,Y0-SD_BULGE+.05,c.zmin,c.xlen,.90,c.zlen)
    assert abs(volume_overlap(wall,parts["lid"])-wall.val().Volume())<.002,"closed SD wall"
    # Verify rear insertion and the complete annular bonding land, including corners.
    for dz in (.1,1,3,6,9):
        assert volume_overlap(parts["panel"].translate((0,0,dz)),parts["tray"])<.001,"panel insertion"
    rim=box(GLASS_X+.35,GLASS_Y+.25,LIP_Z-.08,68.5,49.5,.06,.15).cut(
        box(GLASS_X+LCD_OVERLAP-.03,GLASS_Y+LCD_OVERLAP-.03,LIP_Z-.10,
            69.2-2*LCD_OVERLAP+.06,50-2*LCD_OVERLAP+.06,.12,.55))
    assert abs(volume_overlap(rim,parts["tray"])-rim.val().Volume())<.005,"continuous display land"
    for dz in (.3,1.1,2.2,3.5,4.8,6.2,8.0):
        lifted=parts["lid"].translate((0,0,dz))
        caps=[parts[f"button_{i}"].translate((0,0,dz)) for i in (1,2,3)]
        for n,s in parts.items():
            if n!="lid" and not n.startswith("button_"):
                assert volume_overlap(lifted,s)<.001,("lid lift",dz,n)
                assert all(volume_overlap(cap,s)<.001 for cap in caps),("cap lift",dz,n)
    # A model may be collision-free even with components outside the shell.
    outer=skin_profile()
    for n,s in parts.items():
        if n not in ("tray","lid") and not n.startswith("button_"):
            assert sum(v.Volume() for v in s.cut(outer).solids().vals())<.001,("outside enclosure",n)
    for n in ("tray","lid","carrier"):
        p=portrait(parts[n])
        if n=="lid":p=p.rotate((0,0,0),(1,0,0),180).translate((0,LENGTH,DEPTH))
        if n=="carrier":p=p.translate((0,0,-C.PCB_Z))
        assert len(p.solids().vals())==1 and p.val().isValid(),("detached structure",n,len(p.solids().vals()))
        dest=C.HERE/("carrier_blank.stl" if n=="carrier" else n+".stl")
        cq.exporters.export(p,str(dest),tolerance=.025,angularTolerance=.1)
        mesh=trimesh.load_mesh(dest)
        assert mesh.is_volume and mesh.is_watertight and connected_surface(mesh) and abs(mesh.bounds[0,2])<.001,n
    # Three identical caps, printed flange down.
    caps=[HW.button_cap(0).rotate((0,0,0),(1,0,0),90).translate((9*i,0,0)) for i in range(3)]
    caps=cq.Workplane(obj=cq.Compound.makeCompound([w.val() for w in caps]))
    caps=caps.translate((0,0,-caps.val().BoundingBox().zmin))
    cq.exporters.export(caps,str(C.HERE/"buttons.stl"),tolerance=.02,angularTolerance=.1)
    mesh=trimesh.load_mesh(C.HERE/"buttons.stl")
    assert mesh.is_watertight and mesh.is_volume and len(mesh.split())==3,"button caps"
    asm=cq.Assembly(name="Portrait_28")
    for n,s in everything.items():
        col=bytes.fromhex(COLORS[n][1:])
        asm.add(portrait(s),name=n,color=cq.Color(*(i/255 for i in col)))
    for _,title,color,shape in surface_details():
        col=bytes.fromhex(color[1:])
        asm.add(portrait(shape),name=title,color=cq.Color(*(i/255 for i in col)))
    asm.export(str(C.HERE/"assembly.step"))
    print(f"{WIDTH+SD_BULGE:g} x {LENGTH:g} x {DEPTH:g} mm. {len(everything)} parts. Shell, clearance and print checks passed. Flex mating requires a physical trial.")
    return everything


if __name__=="__main__":
    build()
