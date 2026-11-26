"""Embed the actual portrait assembly as a standalone HTML file."""
import base64
import json
import sys
from pathlib import Path
import numpy as np
import portrait as P
from make_preview import copper_meshes, triangles

def encode(data):
    return base64.b64encode(data).decode("ascii")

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
