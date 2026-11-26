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
from pcb_layout import routes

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
    wires,_ = routes(C.HERE/"pcb/carrier.ses")
    for _,layer,w,a,b in wires:
        if layer not in ("F.Cu","B.Cu"):
            continue
        a,b = np.array(a),np.array(b)
        vector = b-a
        normal = np.array([-vector[1],vector[0]])*(w/(2*np.linalg.norm(vector)))
        top = layer=="F.Cu"
        quad("top_traces" if top else "back_traces",[a+normal,a-normal,b-normal,b+normal],
             C.TOP+.004 if top else C.PCB_Z-.004)
    for p in C.lands():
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
    "SD_4682": ("Adafruit 4682 microSD","Adafruit assembly STEP · carrier header row aligned to breakout",3),
    "PH_housing": ("PH2.0 battery plug","Factory manual p. 3 · housing based on JST PHR-2 drawing",3),
    "J1_socket": ("J1 · LCD socket","KiCad Hirose FH12-18S CAD · bottom contact, closed latch",3),
    "J2_socket": ("J2 · touch socket","KiCad Hirose FH12-6S CAD · bottom contact, closed latch",3),
    "J1_ribbon": ("LCD flex · 18 contacts","Drawing length and width · routed fold and insertion require a trial",2),
    "J2_ribbon": ("Touch flex · 6 contacts","Drawing length and width · routed fold and insertion require a trial",2),
    "passives": ("Carrier resistors and capacitors","KiCad 0805 packages · exact fitted parts pending",3),
    "shims": ("microSD support shims","Design dimensions · fit on printed carrier blank",2),
    "leads": ("Proposed wire routes","Modelled centre lines · lengths and bends require a trial",4),
    "battery_plug_space": ("Mated plug clearance","Reserved volume · mating pigtail dimensions pending",3),
    "touch_controller_reserve": ("Touch IC clearance","Reserved volume · assembled chip height pending",2),
}
RESERVES={"battery_plug_space","touch_controller_reserve"}

def group(name):
    if name=="pixels": return "panel"
    if name.startswith("SD_shim"): return "shims"
    if name.startswith(("cell_lead","pigtail","DAC_lead")): return "leads"
    if name in {p[0] for p in C.PASSIVES}: return "passives"
    return name

def viewer_data():
    batches=defaultdict(list)
    def add(name,color,mesh):
        # Index repeated vertices at full Float32 precision in the same mm datum.
        xyz=np.ascontiguousarray(mesh,dtype="<f4").reshape(-1,3)
        pts,ids=np.unique(xyz,axis=0,return_inverse=True)
        index_type="<u2" if len(pts)<=65536 else "<u4"
        batches[name].append([color,encode(pts.tobytes()),encode(ids.astype(index_type).tobytes()),np.dtype(index_type).itemsize])
    shapes=P.case_parts() | P.modules() | P.leads()
    for name,shape in shapes.items():
        if name=="XIAO_Plus":
            for ref,sub in HW.xiao_parts().items():
                add(name,P.COLORS[ref],triangles(P.portrait(sub)))
        elif name=="DAC_6309":
            colored=json.loads((C.HERE.parents[1]/"touchscreen_metal/vendor/audio_face_meshes.json").read_text())
            for batch in colored:
                p=np.frombuffer(base64.b64decode(batch["positions"]),dtype="<f4").reshape(-1,3)
                add(name,batch["color"],np.column_stack((P.DAC_FAR-p[:,0]-P.Y0,
                    P.X0+P.LENGTH-P.DAC_X-p[:,1],p[:,2]+P.DAC_Z)))
        elif name=="SD_4682" or name in ("J1_socket","J2_socket"):
            # Use the same rigid assembly as the STEP, retaining distinguishable subparts.
            colors=(["#293b3d","#aab1b0","#b39983","#b6a183","#3d4141","#3d4141"]
                    if name=="SD_4682" else ["#dfdfcf","#514744","#b3ad95"])
            solids=shape.solids().vals()
            if len(colors)!=len(solids): raise ValueError(f"Review {name} CAD colours")
            for solid,color in zip(solids,colors):
                add(name,color,triangles(P.portrait(P.cq.Workplane(obj=solid))))
        else:
            add(group(name),P.COLORS[name],triangles(P.portrait(shape)))
    for key,_,color,shape in P.surface_details():
        add(key,color,triangles(P.portrait(shape)))
    for _,color,mesh in copper_meshes():
        p=mesh.reshape(-1,3)
        add("carrier",color,np.column_stack((p[:,1]-P.Y0,P.X0+P.LENGTH-p[:,0],p[:,2])))
    if set(batches)!=set(PARTS): raise ValueError("Viewer inventory differs from CAD")
    review={}
    for t in (C.LCD,C.TOUCH):
        socket,ribbon=t.ref+"_socket",t.ref+"_ribbon"
        common=P.volume_overlap(shapes[socket],shapes[ribbon])
        review[socket]=review[ribbon]=f"Seated tip intersects the rigid closed socket by {common:.2f} mm³. Verify latch closure and insertion on the actual sample."
    def port_info(s):
        bounds=P.portrait(s).val().BoundingBox()
        return list(bounds.center.toTuple())
    def marking(key,shape,lines,edge_band=0):
        b=P.portrait(shape).val().BoundingBox()
        return {"part":key,"centre":[b.center.x,b.center.y,b.zmax],"width":b.xlen,"height":b.ylen,
                "lines":lines,"edgeBand":edge_band}
    # Printed markings are visual only. Face sizes and positions come from the solid.
    markings=[marking("cell",shapes["cell"],["103450   3.7V","2000mAh   7.4Wh"],.15),
              marking("XIAO_Plus",HW.xiao_parts()["XIAO_shield"],["seeed studio","XIAO ESP32S3 Plus"])]
    return {"markings":markings,"parts":[{"id":key,"name":name,"source":source,"layer":layer,
                      "review":review.get(key,""),"reserve":key in RESERVES,"meshes":batches[key]}
                     for key,(name,source,layer) in PARTS.items()],
            "ports":dict(zip(["usb","card","audio"],map(port_info,P.ports())))}

def export(three):
    data=(C.HERE/"viewer_template.html").read_text()
    data=data.replace("__GEOMETRY__",json.dumps(viewer_data(),separators=(",",":")))
    for key,file in [("THREE","build/three.module.min.js"),("CONTROLS","examples/jsm/controls/OrbitControls.js")]:
        data=data.replace("__"+key+"__",encode((three/file).read_bytes()))
    (C.HERE/"preview.html").write_text(data.replace("__LICENSE__",(three/"LICENSE").read_text()))

if __name__=="__main__":
    export(Path(sys.argv[1]))
