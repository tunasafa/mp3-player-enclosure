"""Build router input and editable KiCad PCB from the carrier definition (mm)."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
import re

import carrier as C

OUT = C.HERE / "pcb"
PADS = C.lands()
NETS = sorted({p.net for p in PADS if p.net})
GROUPS = defaultdict(list)
for p in PADS:
    GROUPS[p.ref].append(p)
SCALE = 1000
LAYERS = getattr(C,"COPPER_LAYERS",["F.Cu","B.Cu"])
VALUES = {"U1":"XIAO ESP32S3 Plus","U2":"Adafruit 4682","J1":"FH12-18S-0.5SH",
          "J2":"FH12-6S-0.5SH","J3":"DAC 6309 wires","J4":"Battery pigtail",
          **{r:v for r,v,*_ in C.PASSIVES}}


def coord(v):
    return str(round(v*SCALE))


def pin_type(p):
    return f'P{coord(p.w)}x{coord(p.h)}_{p.shape}_{coord(p.drill)}'


def router_input(path):
    # DSN is Y-up in microns. All component landmarks share the case XY datum.
    unique = {pin_type(p):p for p in PADS}
    coords = " ".join(coord(v) for point in C.OUTLINE+[C.OUTLINE[0]] for v in point)
    rows = ['(pcb carrier','(parser (string_quote ") (space_in_quoted_tokens on))',
            '(resolution um 1) (unit um)','(structure',
            ' '.join(f'(layer {layer} (type signal))' for layer in LAYERS),
            f'(boundary (path pcb 0 {coords}))','(via Via_650_300)','(rule (width 200) (clearance 180))']
    for x,y in C.LOCATORS:
        rows.append(f'(keepout "" (circle signal 2800 {coord(x)} {coord(y)}))')
    rows += [')','(placement']
    for ref,pads in GROUPS.items():
        rows.append(f'(component {ref} (place {ref} {coord(pads[0].x)} {coord(pads[0].y)} front 0))')
    rows += [')','(library']
    for ref,pads in GROUPS.items():
        rows.append(f'(image {ref}')
        for p in pads:
            rows.append(f'(pin {pin_type(p)} {p.number} {coord(p.x-pads[0].x)} {coord(p.y-pads[0].y)})')
        rows.append(')')
    for key,p in unique.items():
        rows.append(f'(padstack {key}')
        for layer in (LAYERS if p.drill else LAYERS[:1]):
            # Rectangular obstacles conservatively bound corner-rounded SMD lands.
            shape = (f'circle {layer} {coord(p.w)}' if p.shape=="circle" else
                     f'rect {layer} {coord(-p.w/2)} {coord(-p.h/2)} {coord(p.w/2)} {coord(p.h/2)}')
            rows.append(f'(shape ({shape}))')
        rows.append('(attach off))')
    via_shapes = ' '.join(f'(shape (circle {layer} 650))' for layer in LAYERS)
    rows += [f'(padstack Via_650_300 {via_shapes} (attach off))',')','(network']
    for net in NETS:
        pins = " ".join(f'{p.ref}-{p.number}' for p in PADS if p.net==net)
        rows.append(f'(net {net} (pins {pins}))')
    rails = ["GND","3V3","BAT_PLUS"]
    for name,nets,width in [('power',rails,300),('signals',[n for n in NETS if n not in rails],200)]:
        rows.append(f'(class {name} {" ".join(nets)} (circuit (use_via Via_650_300)) (rule (width {width}) (clearance 180)))')
    path.write_text('\n'.join(rows+[')','(wiring)',')'])+'\n')


def sexpr(path):
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()"]+',path.read_text())
    root,stack = [],[]
    current = root
    for t in tokens:
        if t=="(":
            child=[]; current.append(child); stack.append(current); current=child
        elif t==")":
            current=stack.pop()
        else:
            current.append(t.strip('"'))
    assert not stack and len(root)==1
    return root[0]


def children(node,key):
    return [e for e in node if isinstance(e,list) and e[0]==key]


def routes(path):
    board = children(sexpr(path),"routes")[0]
    _,unit,res = children(board,"resolution")[0]
    scale = {"um":.001,"mm":1.0}[unit]/int(res)
    wires,vias = [],[]
    for net in children(children(board,"network_out")[0],"net"):
        for wire in children(net,"wire"):
            _,layer,width,*pairs = children(wire,"path")[0]
            points = [(round(float(x)*scale,6),round(float(y)*scale,6)) for x,y in zip(pairs[::2],pairs[1::2])]
            wires.extend((net[1],layer,float(width)*scale,a,b) for a,b in zip(points,points[1:]) if a!=b)
        for via in children(net,"via"):
            vias.append((net[1],float(via[2])*scale,float(via[3])*scale))
    return wires,vias


def xy(x,y):
    return f'{x+70:.6f} {135-y:.6f}'


def uid(key):
    return str(uuid5(NAMESPACE_URL,'mytunas/28/carrier/'+key))


def board_output(wires,vias):
    net_id = {n:i+1 for i,n in enumerate(NETS)}
    inner_layers = ''.join(f'({i} "{name}" signal) ' for i,name in enumerate(LAYERS[1:-1],1))
    rows = ['(kicad_pcb (version 20240108) (generator "mytunas") (general (thickness 0.8)) (paper "A4")',
            f'(layers (0 "F.Cu" signal) {inner_layers}(31 "B.Cu" signal) (34 "B.Paste" user) (35 "F.Paste" user) (36 "B.SilkS" user) (37 "F.SilkS" user) (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (49 "F.Fab" user))',
            '(setup (pad_to_mask_clearance 0))','(net 0 "")']
    for n,i in net_id.items():
        rows.append(f'(net {i} "{n}")')
    for i,(a,b) in enumerate(zip(C.OUTLINE, C.OUTLINE[1:]+C.OUTLINE[:1])):
        rows.append(f'(gr_line (start {xy(*a)}) (end {xy(*b)}) (stroke (width 0.05) (type default)) (layer "Edge.Cuts") (uuid {uid("edge"+str(i))}))')
    for ref,pads in GROUPS.items():
        cx,cy = pads[0].x,pads[0].y
        rows += [f'(footprint "MP3:{ref}" (layer "F.Cu") (uuid {uid(ref)}) (at {xy(cx,cy)})',
                 f'(property "Reference" "{ref}" (at 0 -1.8) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12))))',
                 f'(property "Value" "{VALUES[ref]}" (at 0 0) (layer "F.Fab") (effects (font (size .7 .7) (thickness .12))))']
        for p in pads:
            kind="thru_hole" if p.drill else "smd"
            metal=(f'(drill {p.drill}) (layers "*.Cu" "*.Mask")' if p.drill else '(layers "F.Cu" "F.Paste" "F.Mask")')
            rounding='(roundrect_rratio 0.1)' if p.shape=='roundrect' else ''
            if ref=="U1" and 15<=int(p.number)<=23:
                # Seeed clips the two inward corners on its extra castellation lands.
                corners = "top_left top_right" if int(p.number)<=20 else "bottom_left bottom_right"
                rounding += f' (chamfer_ratio 0.35) (chamfer {corners})'
            net = f'(net {net_id[p.net]} "{p.net}")' if p.net else ''
            rows.append(f'(pad "{p.number}" {kind} {p.shape} (at {p.x-cx:.6f} {cy-p.y:.6f}) (size {p.w} {p.h}) {metal} {rounding} {net} (uuid {uid(ref+"."+p.number)}))')
        rows.append(')')
    for i,(x,y) in enumerate(C.LOCATORS):
        rows.append(f'(footprint "MP3:Locator" (layer "F.Cu") (at {xy(x,y)}) (uuid {uid("loc"+str(i))}) (pad "" np_thru_hole circle (at 0 0) (size 1.8 1.8) (drill 1.8) (layers "*.Cu" "*.Mask")))')
    legends = [(9.6,37.6,"DAC 1"),(55.0,42.5,"+"),(55.0,45.5,"-"),(39.5,73,"LCD"),(51,87,"TOUCH"),
               (C.LCD.mouth+2.1,68.25,"F1"),(C.TOUCH.mouth+2.1,83.0,"F1"),
               (45,52,"CARRIER A"),(12,65,"SD"),(26,51,"U1")]
    for i,(x,y,label) in enumerate(getattr(C,"LEGENDS",legends)):
        rows.append(f'(gr_text "{label}" (at {xy(x,y)}) (layer "F.SilkS") (uuid {uid("ink"+str(i))}) (effects (font (size .8 .8) (thickness .14))))')
    for i,(net,layer,w,a,b) in enumerate(wires):
        rows.append(f'(segment (start {xy(*a)}) (end {xy(*b)}) (width {w:.4f}) (layer "{layer}") (net {net_id[net]}) (uuid {uid("s"+str(i))}))')
    for i,(net,x,y) in enumerate(vias):
        rows.append(f'(via (at {xy(x,y)}) (size .65) (drill .3) (layers "F.Cu" "B.Cu") (net {net_id[net]}) (uuid {uid("v"+str(i))}))')
    (OUT/"carrier.kicad_pcb").write_text('\n'.join(rows+[')'])+'\n')
    with (OUT/"connections.csv").open('w',newline='') as f:
        w=csv.writer(f);w.writerow(["reference","socket_or_land","net","destination_or_flex_contact","case_x_mm","case_y_mm"])
        for p in PADS:
            dst=""
            if p.ref=="J3": dst="DAC "+C.DAC_PINS[int(p.number)-1]
            if p.ref=="J4": dst="pack +" if p.number=="1" else "pack -"
            if p.ref in ("J1","J2") and p.number.isdigit():
                tail = C.LCD if p.ref=="J1" else C.TOUCH
                dst="flex "+str(tail.flex_pin(int(p.number)))
            point=C.case_xy(p.x,p.y) if hasattr(C,"case_xy") else (p.x,p.y)
            w.writerow([p.ref,p.number,p.net or "open",dst,*point])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--dsn",type=Path)
    parser.add_argument("--ses",type=Path)
    args=parser.parse_args()
    if args.dsn: router_input(args.dsn)
    if args.ses: board_output(*routes(args.ses))
