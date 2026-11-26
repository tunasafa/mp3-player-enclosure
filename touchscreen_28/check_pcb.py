"""Read back the KiCad board and check its copper geometry against the mechanical / pin plan."""
from collections import defaultdict
from pathlib import Path
import json
from shapely.geometry import Point, LineString, box, Polygon
from shapely.strtree import STRtree
from pcb_layout import OUT, PADS, NETS, LAYERS, children, sexpr
import carrier as C


def check():
    root = sexpr(OUT/"carrier.kicad_pcb")
    def coord(item):
        return float(item[1])-70,135-float(item[2])
    def child(obj,key):
        return children(obj,key)[0]
    def disk(x,y,r):
        return Point(x,y).buffer(r,quad_segs=32)
    outline = Polygon(C.OUTLINE)
    expected_edges = {tuple(sorted((a,b))) for a,b in zip(C.OUTLINE,C.OUTLINE[1:]+C.OUTLINE[:1])}
    assert {tuple(sorted(tuple(round(v,4) for v in coord(child(e,k))) for k in ("start","end")))
            for e in children(root,"gr_line")} == expected_edges
    assert abs(float(child(child(root,"general"),"thickness")[1])-C.THICKNESS)<1e-5
    nets = {n[1]:n[2] for n in children(root,"net")}
    stack=[layer[1] for layer in child(root,"layers")[1:] if layer[1].endswith(".Cu")]
    assert stack==LAYERS,stack
    lands = {(p.ref,p.number):p for p in PADS}
    geo=[]; names=[]; layers=[]; parents=[]; seen=set(); holes=[]
    def add(shape,net,sides):
        geo.append(shape);names.append(net);layers.append(set(sides));parents.append(len(parents))
    for fp in children(root,"footprint"):
        fx,fy=coord(child(fp,"at"))
        for p in children(fp,"pad"):
            n=p[1]
            dx,dy=map(float,child(p,"at")[1:3]);x,y=fx+dx,fy-dy
            if p[2]=="np_thru_hole":
                holes.append((round(x,4),round(y,4)));continue
            ref=fp[1].split(":")[-1]; key=(ref,n)
            spec=lands[key]; seen.add(key)
            net=child(p,"net")[2] if children(p,"net") else ""
            assert net==spec.net and max(abs(x-spec.x),abs(y-spec.y))<.0001,key
            w,h=map(float,child(p,"size")[1:])
            assert (w,h)==(spec.w,spec.h) and p[3]==spec.shape
            shape=disk(x,y,w/2) if p[3]=="circle" else box(x-w/2,y-h/2,x+w/2,y+h/2)
            if p[3]=="roundrect":
                r=.1*min(w,h)
                shape=box(x-w/2+r,y-h/2+r,x+w/2-r,y+h/2-r).buffer(r)
                if children(p,"chamfer"):
                    cut=min(w,h)*float(child(p,"chamfer_ratio")[1])
                    for corner in child(p,"chamfer")[1:]:
                        sx=1 if corner.endswith("right") else -1
                        sy=1 if corner.startswith("top") else -1
                        cx,cy=x+sx*w/2,y+sy*h/2
                        shape=shape.difference(Polygon([(cx,cy),(cx-sx*cut,cy),(cx,cy-sy*cut)]))
            if spec.drill:
                assert float(child(p,"drill")[1])==spec.drill
            add(shape,net or ref+"."+n,LAYERS if spec.drill else ["F.Cu"])
    assert seen==lands.keys() and sorted(holes)==sorted(C.LOCATORS)
    for s in children(root,"segment"):
        assert child(s,"layer")[1] in LAYERS
        add(LineString([coord(child(s,"start")),coord(child(s,"end"))]).buffer(float(child(s,"width")[1])/2),
            nets[child(s,"net")[1]],[child(s,"layer")[1]])
    for v in children(root,"via"):
        add(disk(*coord(child(v,"at")),float(child(v,"size")[1])/2),
            nets[child(v,"net")[1]],LAYERS)
    def leader(i):
        while parents[i]!=i:
            parents[i]=parents[parents[i]]
            i=parents[i]
        return i
    tree=STRtree(geo);min_gap=10.
    for i,g in enumerate(geo):
        assert outline.covers(g) and outline.boundary.distance(g)>=.22,("outside / edge",names[i])
        assert all(g.distance(Point(x,y))>.9+.18 for x,y in holes),("locator",names[i])
        for j in tree.query(g.buffer(.35)):
            if j<=i or not layers[i]&layers[j]:continue
            gap=g.distance(geo[j])
            if names[i]!=names[j]:
                min_gap=min(min_gap,gap)
                assert gap>=.176,(names[i],names[j],round(gap,4))
            elif gap<.0015:
                parents[leader(i)]=leader(j)
    for net in NETS:
        assert len({leader(i) for i,n in enumerate(names) if n==net})==1,("open",net)
    result=dict(connected_nets=len(NETS),footprints_with_electrical_lands=len({p.ref for p in PADS}),
                lands_checked=len(seen),routed_segments=len(children(root,"segment")),
                through_vias=len(children(root,"via")),minimum_different_net_gap_mm=round(min_gap,4),
                carrier_thickness_mm=C.THICKNESS)
    print(json.dumps(result,indent=2))
    return result


if __name__=="__main__": check()
