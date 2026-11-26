"""Embed the exact assembly meshes and an installed three.js r166 module for offline viewing."""
import base64
import json
import sys
from pathlib import Path

import numpy as np

from build import COLORS, HERE, LCD_X, LCD_Y, LCD_Z, box, enclosure, module_shapes, tails, carrier_parts, harness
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
    wires,_ = routes(HERE/"pcb/carrier.ses")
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


def main(three):
    geometries = []
    shapes = enclosure() | module_shapes() | carrier_parts() | harness() | tails()
    # A display-only overlay shows the actual 57.6 x 43.2 active zone inside the bezel.
    shapes["pixels"] = box(LCD_X + 2.6, LCD_Y + 3.4, LCD_Z-0.01, 57.6, 43.2, 0.01)
    colors = COLORS | {"pixels": "#223541"}
    for name, shape in shapes.items():
        if name == "DAC_6309":
            # Same source and transform as the assembly, with per-face manufacturer colors.
            batches = json.loads((HERE.parent/"touchscreen_metal/vendor/audio_face_meshes.json").read_text())
            from build import DAC_X, DAC_FAR_Y, DAC_Z
            for batch in batches:
                points = np.frombuffer(base64.b64decode(batch["positions"]), dtype="<f4").reshape(-1,3)
                mapped = np.column_stack((points[:,1]+DAC_X, DAC_FAR_Y-points[:,0], points[:,2]+DAC_Z))
                geometries.append([name, batch["color"], encode(mapped.astype("<f4").tobytes())])
        else:
            geometries.append([name, colors[name], encode(triangles(shape).tobytes())])
    geometries.extend([name,color,encode(points.tobytes())] for name,color,points in copper_meshes())
    template = (HERE/"viewer_template.html").read_text()
    for key, path in [("THREE", "build/three.module.min.js"), ("CONTROLS", "examples/jsm/controls/OrbitControls.js")]:
        template = template.replace(f"__{key}__", encode((three/path).read_bytes()))
    template = template.replace("__GEOMETRY__", json.dumps(geometries, separators=(",",":")))
    template = template.replace("__LICENSE__", (three/"LICENSE").read_text())
    (HERE/"preview.html").write_text(template)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
