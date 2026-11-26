"""Embed the exact assembly meshes and an installed three.js r166 module for offline viewing."""
import base64
import json
import sys
from pathlib import Path

import numpy as np

from build import COLORS, HERE, LCD_X, LCD_Y, LCD_Z, box, enclosure, module_shapes, tails


def encode(data):
    return base64.b64encode(data).decode("ascii")


def triangles(shape):
    vertices, faces = shape.val().tessellate(0.045, 0.15)
    return np.array([v.toTuple() for v in vertices], dtype="<f4")[np.array(faces)]


def main(three):
    geometries = []
    shapes = enclosure() | module_shapes() | tails()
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
    template = (HERE/"viewer_template.html").read_text()
    for key, path in [("THREE", "build/three.module.min.js"), ("CONTROLS", "examples/jsm/controls/OrbitControls.js")]:
        template = template.replace(f"__{key}__", encode((three/path).read_bytes()))
    template = template.replace("__GEOMETRY__", json.dumps(geometries, separators=(",",":")))
    template = template.replace("__LICENSE__", (three/"LICENSE").read_text())
    (HERE/"preview.html").write_text(template)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
