"""Embed the actual portrait assembly as a standalone HTML file."""
import base64
import json
import sys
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


def export(three):
    shapes=P.case_parts() | P.modules() | P.leads()
    geometry=[]
    for name,shape in shapes.items():
        if name=="DAC_6309":
            batches=json.loads((P.C.HERE.parents[1]/"touchscreen_metal/vendor/audio_face_meshes.json").read_text())
            for batch in batches:
                p=np.frombuffer(base64.b64decode(batch["positions"]),dtype="<f4").reshape(-1,3)
                points=np.column_stack((P.DAC_FAR-p[:,0]-P.Y0,
                    P.X0+P.LENGTH-P.DAC_X-p[:,1],p[:,2]+P.DAC_Z))
                geometry.append([name,batch["color"],encode(points.astype("<f4").tobytes())])
        else:
            geometry.append([name,P.COLORS[name],encode(triangles(P.portrait(shape)).tobytes())])
    for name,color,mesh in copper_meshes():
        p=mesh.reshape(-1,3)
        placed=np.column_stack((p[:,1]-P.Y0,P.X0+P.LENGTH-p[:,0],p[:,2]))
        geometry.append([name,color,encode(placed.astype("<f4").tobytes())])
    data=(P.C.HERE/"viewer_template.html").read_text()
    data=data.replace("__GEOMETRY__",json.dumps(geometry,separators=(",",":")))
    for key,file in [("THREE","build/three.module.min.js"),("CONTROLS","examples/jsm/controls/OrbitControls.js")]:
        data=data.replace("__"+key+"__",encode((three/file).read_bytes()))
    (P.C.HERE/"preview.html").write_text(data.replace("__LICENSE__",(three/"LICENSE").read_text()))

if __name__=="__main__":
    export(Path(sys.argv[1]))
