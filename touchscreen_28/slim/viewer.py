"""Embed the actual portrait assembly as a standalone HTML file."""
import base64
import json
import sys
from collections import defaultdict
import components as HW
from pathlib import Path
import numpy as np
import portrait as P
import carrier as C
from geometry import route_point

def encode(data):
    return base64.b64encode(data).decode("ascii")

def triangles(shape):
    vertices, faces = shape.val().tessellate(0.045, 0.15)
    return np.array([v.toTuple() for v in vertices], dtype="<f4")[np.array(faces)]


def copper_meshes():
    # The viewer shows the outer copper and exposed lands.
    artwork = {"top_traces": [], "back_traces": [], "lands": []}
    def quad(group,points,z):
        a,b,c,d = [(x,y,z) for x,y in points]
        artwork[group].extend([a,b,c,a,c,d])
    for _,layer,w,*ends in C.copper()["tracks"]:
        a,b = np.array(ends[:2]),np.array(ends[2:])
        vector = b-a
        if not vector.any():
            continue
        normal = np.array([-vector[1],vector[0]])*(w/(2*np.linalg.norm(vector)))
        top = layer=="F.Cu"
        quad("top_traces" if top else "back_traces",[a+normal,a-normal,b-normal,b+normal],
             C.TOP+.004 if top else C.PCB_Z-.004)
    for p in C.lands():
        if p.ref=="U1" and 24<=int(p.number)<=31:
            continue  # Covered by solder mask.
        if p.shape=="circle":
            angles = np.linspace(0,np.pi*2,25)
            unit = np.column_stack((np.cos(angles),np.sin(angles)))
            outside=unit*p.w/2+[p.x,p.y]
            inside=unit*p.drill/2+[p.x,p.y]
            for i in range(24):
                quad("lands",[outside[i],outside[i+1],inside[i+1],inside[i]],C.TOP+.009)
        else:
            x,y,w,h=p.x,p.y,p.w/2,p.h/2
            quad("lands",[(x-w,y-h),(x+w,y-h),(x+w,y+h),(x-w,y+h)],C.TOP+.009)
    for group,color in [("lands","#cbb98b"),("top_traces","#408966"),("back_traces","#568d7b")]:
        # Duplicate back-facing triangle winding on the reverse copper view.
        points = np.asarray(artwork[group],dtype="<f4").reshape(-1,3,3)
        if group=="back_traces":
            points=points[:,::-1]
        yield group,color,points


# Names group coloured submeshes into the physical item selected in the inspector.
# The last number is the layer order for the exploded illustration.
PARTS = {
    "tray": ("Front tray","Enclosure CAD · print part",0),
    "lid": ("Rear cover","Enclosure CAD · print part",5),
    "panel": ("YT280S030-DCT display","Panel drawing · maximum stack and rear locating posts", -1),
    "cell": ("103450 battery","Factory manual p. 2 · nominal 50 × 34 × 10 mm pouch",1),
    "carrier": ("Custom carrier PCB","Routed carrier · substrate, holes and outer copper",2),
    "XIAO_Plus": ("XIAO ESP32S3 Plus","Seeed Plus V1.0 PCB and shared package CAD · reconstructed assembly",3),
    "DAC_6309": ("Adafruit 6309 DAC","Adafruit assembly STEP · board, jack and components",3),
    "microSD_card": ("Installed microSD card","15 × 11 mm card · seated position from the Adafruit X1 footprint",3),
    "SD_4682": ("Adafruit 4682 microSD","Adafruit assembly STEP · carrier header row aligned to breakout",3),
    "PH_housing": ("PH2.0 battery plug","Factory manual p. 3 · JST PHR-2 envelope, fully seated",3),
    "J4_header": ("J4 · battery socket","JST S2B-PH-SM4-TB · ePH drawing dimensions",3),
    "buttons": ("Volume and play buttons","Enclosure CAD · three printed caps",4),
    "J1_socket": ("J1 · LCD socket","KiCad Hirose FH12-18S CAD · bottom contact, closed latch",3),
    "J2_socket": ("J2 · touch socket","KiCad Hirose FH12-6S CAD · bottom contact, closed latch",3),
    "J1_ribbon": ("LCD flex · 18 contacts","Drawing length and width · routed fold and insertion require a trial",2),
    "J2_ribbon": ("Touch flex · 6 contacts","Drawing length and width · routed fold and insertion require a trial",2),
    "passives": ("Factory-fitted parts","KiCad package CAD · positions from the finished board",3),
    "shims": ("microSD support shims","Design dimensions · fit on printed carrier blank",2),
    "leads": ("Proposed wire routes","Modelled centre lines · lengths and bends require a trial",4),
    "touch_controller_reserve": ("Touch IC clearance","Reserved volume · assembled chip height pending",2),
}
RESERVES={"touch_controller_reserve"}
SMALL={row[0] for row in C.copper()["parts"]}

def group(name):
    if name=="pixels": return "panel"
    if name.startswith("SD_shim"): return "shims"
    if name.startswith(("cell_lead","DAC_lead")): return "leads"
    if name.startswith("button_"): return "buttons"
    if name in SMALL: return "passives"
    return name

def viewer_data():
    batches=defaultdict(list)
    def add(name,color,mesh,finish="polymer"):
        # Index repeated vertices at full Float32 precision in the same mm datum.
        xyz=np.ascontiguousarray(mesh,dtype="<f4").reshape(-1,3)
        pts,ids=np.unique(xyz,axis=0,return_inverse=True)
        index_type="<u2" if len(pts)<=65536 else "<u4"
        batches[name].append([color,encode(pts.tobytes()),encode(ids.astype(index_type).tobytes()),np.dtype(index_type).itemsize,finish])
    shapes=P.case_parts() | P.modules() | P.leads()
    for name,shape in shapes.items():
        if name=="XIAO_Plus":
            for ref,sub in HW.xiao_parts().items():
                finish={"XIAO_USB":"steel","XIAO_shield":"steel","XIAO_lands":"gold","XIAO_antenna":"gold","XIAO_PCB":"pcb"}.get(ref,"polymer")
                add(name,P.COLORS[ref],triangles(P.portrait(sub)),finish)
        elif name=="DAC_6309":
            colored=json.loads((C.HERE.parents[1]/"touchscreen_metal/vendor/audio_face_meshes.json").read_text())
            for batch in colored:
                p=np.frombuffer(base64.b64decode(batch["positions"]),dtype="<f4").reshape(-1,3)
                rgb=batch["color"]
                finish="pcb" if max(rgb)<.02 else ("gold" if rgb[0]>rgb[2]*1.4 else "steel" if .3<max(rgb)<.99 else "polymer")
                add(name,rgb,np.column_stack((P.DAC_FAR-p[:,0]-P.Y0,
                    P.X0+P.LENGTH-P.DAC_X-p[:,1],p[:,2]+P.DAC_Z)),finish)
        elif name=="SD_4682" or name in ("J1_socket","J2_socket"):
            # Use the same rigid assembly as the STEP, retaining distinguishable subparts.
            colors=(["#293b3d","#aab1b0","#b39983","#b6a183","#3d4141","#3d4141"]
                    if name=="SD_4682" else ["#dfdfcf","#514744","#b3ad95"])
            solids=shape.solids().vals()
            if len(colors)!=len(solids): raise ValueError(f"Review {name} CAD colours")
            finishes=["pcb","steel","ceramic","ceramic","polymer","polymer"] if name=="SD_4682" else ["polymer","polymer","steel"]
            for solid,color,finish in zip(solids,colors,finishes):
                add(name,color,triangles(P.portrait(P.cq.Workplane(obj=solid))),finish)
        else:
            key=group(name)
            finish={"tray":"pla","lid":"pla","panel":"aluminium","pixels":"display","cell":"foil","carrier":"pcb",
                    "passives":"ceramic","J1_ribbon":"flex","J2_ribbon":"flex","leads":"wire"}.get(name,{"leads":"wire","passives":"ceramic"}.get(key,"polymer"))
            add(key,P.COLORS[name],triangles(P.portrait(shape)),finish)
    for key,_,color,shape in P.surface_details():
        add(key,color,triangles(P.portrait(shape)),"glass" if key=="panel" else "gold")
    for _,color,mesh in copper_meshes():
        p=mesh.reshape(-1,3)
        add("carrier",color,np.column_stack((p[:,1]-P.Y0,P.X0+P.LENGTH-p[:,0],p[:,2])),"gold" if color=="#cbb98b" else "pcb")
    if set(batches)!=set(PARTS): raise ValueError("Viewer inventory differs from CAD")
    review={}
    for t in (C.LCD,C.TOUCH):
        socket,ribbon=t.ref+"_socket",t.ref+"_ribbon"
        common=P.volume_overlap(shapes[socket],shapes[ribbon])
        review[socket]=review[ribbon]=f"Seated tip intersects the rigid closed socket by {common:.2f} mm³. Verify latch closure and insertion on the actual sample."
    def port_info(s):
        bounds=P.portrait(s).val().BoundingBox()
        return list(bounds.center.toTuple())
    def photo(file,origin,right,down):
        return {"image":"data:image/jpeg;base64,"+encode((C.HERE/"textures"/file).read_bytes()),
                "origin":origin,"right":right,"down":down}
    # Texture axes are in assembled portrait mm. Their dot product remains valid
    # when the group or camera moves. Apply the image only to upward-facing faces.
    cell=P.portrait(shapes["cell"]).val().BoundingBox()
    pcb=P.portrait(HW.xiao_parts()["XIAO_PCB"]).val().BoundingBox()
    usb=P.portrait(HW.xiao_parts()["XIAO_USB"]).val().BoundingBox()
    maps={"cell":photo("cell-face.jpg",[cell.xmin,cell.ymax],[cell.xlen,0],[0,-cell.ylen]),
          "XIAO_Plus":photo("xiao-top.jpg",[pcb.xmin,usb.ymax],[pcb.xlen,0],[0,pcb.ymin-usb.ymax]),
          "SD_4682":photo("sd-top.jpg",[C.SD[1]-22.86-P.Y0,P.X0+P.LENGTH-C.SD[0]],[0,25.4],[22.86,0]),
          "DAC_6309":photo("dac-top.jpg",[P.DAC_FAR-P.Y0,P.X0+P.LENGTH-P.DAC_X-25.4],[-31.75,0],[0,25.4])}
    panel=P.portrait(shapes["panel"]).val().BoundingBox()
    maps["panel"]=photo("panel-back.jpg",[panel.xmin,panel.ymax],[panel.xlen,0],[0,-panel.ylen])
    for tail,start,end,width,file in [(C.LCD,14,47.3,9.50,"lcd-flex.jpg"),(C.TOUCH,24,30.95,3.50,"touch-flex.jpg")]:
        x0,_=route_point(tail,start,0)
        x1,_=route_point(tail,end,0)
        maps[tail.ref+"_ribbon"]=photo(file,[tail.y+width/2-P.Y0,P.X0+P.LENGTH-x0],[-width,0],[0,x0-x1])
    return {"photos":maps,"parts":[{"id":key,"name":name,"source":source,"layer":layer,
                      "review":review.get(key,""),"reserve":key in RESERVES,"meshes":batches[key]}
                     for key,(name,source,layer) in PARTS.items()],
            "ports":{key:port_info(s) for key,s in P.ports().items()}}

def export(three):
    data=(C.HERE/"viewer_template.html").read_text()
    reference=(C.HERE.parents[1]/"touchscreen_02/viewer.html").read_text()
    data=data.replace("__SHARED_STYLE__",reference.split("<style>",1)[1].split("</style>",1)[0])
    data=data.replace("__LIGHTING__",(C.HERE/"lighting.js").read_text())
    data=data.replace("__PLAYER__",(C.HERE/"player.js").read_text())
    data=data.replace("__GEOMETRY__",json.dumps(viewer_data(),separators=(",",":")))
    for key,file in [("THREE","build/three.module.min.js"),("CONTROLS","examples/jsm/controls/OrbitControls.js"),("UTILS","examples/jsm/utils/BufferGeometryUtils.js")]:
        data=data.replace("__"+key+"__",encode((three/file).read_bytes()))
    packages = three.parent
    libraries = [("PATH_TRACER", packages/"three-gpu-pathtracer"),
                 ("MESH_BVH", packages/"three-mesh-bvh")]
    licenses = [(three/"LICENSE").read_text()]
    for key,package in libraries:
        data=data.replace("__"+key+"__",encode((package/"build/index.module.js").read_bytes()))
        licenses.append((package/"LICENSE").read_text())
    data=data.replace("__PASS__",encode((three/"examples/jsm/postprocessing/Pass.js").read_bytes()))
    (C.HERE/"preview.html").write_text(data.replace("__LICENSE__","\n".join(licenses)))

if __name__=="__main__":
    export(Path(sys.argv[1]))
