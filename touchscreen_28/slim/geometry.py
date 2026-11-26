"""Shared solids and fit checks for the portrait enclosure."""
from math import pi, sin, cos

import cadquery as cq
import carrier as C


def box(x, y, z, w, l, h, radius=0):
    solid = cq.Workplane("XY").box(w, l, h, centered=(False, False, False))
    if radius:
        solid = solid.edges("|Z").fillet(radius)
    return solid.translate((x, y, z))


def peg(x, y, z, diameter, h):
    return cq.Workplane("XY").circle(diameter / 2).extrude(h).translate((x, y, z))


def substrate():
    pcb = cq.Workplane("XY").polyline(C.OUTLINE).close().extrude(C.THICKNESS).translate((0,0,C.PCB_Z))
    holes = [(p.x,p.y,p.drill) for p in C.lands() if p.drill]
    holes.extend((x,y,1.8) for x,y in C.LOCATORS)
    for x,y,d in holes:
        pcb = pcb.cut(peg(x,y,C.PCB_Z-0.1,d,C.THICKNESS+0.2))
    return pcb


def socket(t):
    width = t.body_width
    body = box(t.mouth-6.4,t.y-width/2,C.TOP,6.4,width,2)
    # Sectioned mating opening. The finished stiffener passes between the two jaws.
    tail_width = (t.pins-1)*0.5 + 1.0
    return body.cut(box(t.tip-0.15,t.y-tail_width/2-0.15,C.MATE_Z-0.21,
                        C.ENGAGE+0.25,tail_width+0.3,0.42))


def route_point(t, s, offset):
    # Signed offset from the neutral axis. Both legs are tangent to the semicircle.
    a = max(0, min(pi, (s-t.lead)/t.radius))
    if s <= t.lead:
        return (C.ROOT_X+s,t.root_z+offset)
    if s >= t.lead+pi*t.radius:
        return (C.ROOT_X+2*t.lead+pi*t.radius-s,C.MATE_Z-offset)
    return (C.ROOT_X+t.lead+(t.radius-offset)*sin(a),
            t.root_z+t.radius-(t.radius-offset)*cos(a))


def ribbon_section(t, start, end, ymin, ymax, thickness):
    limits = [start] + [v for v in (t.lead,t.lead+pi*t.radius) if start<v<end] + [end]
    wp = cq.Workplane("XZ",origin=(0,ymax,0)).moveTo(*route_point(t,start,thickness/2))
    def edge(wp,a,b,offset):
        if t.lead < (a+b)/2 < t.lead+pi*t.radius:
            return wp.threePointArc(route_point(t,(a+b)/2,offset),route_point(t,b,offset))
        return wp.lineTo(*route_point(t,b,offset))
    for a,b in zip(limits,limits[1:]):
        wp = edge(wp,a,b,thickness/2)
    wp = wp.lineTo(*route_point(t,end,-thickness/2))
    for a,b in reversed(list(zip(limits,limits[1:]))):
        wp = edge(wp,b,a,-thickness/2)
    return wp.close().extrude(ymax-ymin)


def folded_parts():
    parts = {}
    for t,sections in [
        (C.LCD, [(0,14,43.06,76.86,.18),(14,47.3,59.25,68.75,.18),
                 (47.3,52.3,59.25,68.75,.30)]),
        (C.TOUCH, [(0,13.3,78.5,85,.18),(13.3,24,77,87,.18),
                   (24,30.95,80,83.5,.18),(30.95,34.95,80,83.5,.30)])]:
        pieces = [ribbon_section(t,*section) for section in sections]
        solid = pieces[0]
        for piece in pieces[1:]:
            solid = solid.union(piece)
        parts[t.ref+"_ribbon"] = solid
        parts[t.ref+"_socket"] = socket(t)
    # Schematic controller island on the straight return leg of the narrow tail.
    x,_ = route_point(C.TOUCH,22.8,0)
    parts["touch_controller_reserve"] = box(x,78.1,C.MATE_Z+.09,7.5,7.8,1.1)
    return parts


def wire(points, diameter):
    """Round centreline elbows for a nominal insulated-wire corridor."""
    points = [cq.Vector(*p) for p in points]
    edges = []
    previous = points[0]
    for a,b,c in zip(points,points[1:],points[2:]):
        incoming,outgoing = (a-b).normalized(), (c-b).normalized()
        trim = min(.75,(a-b).Length/3,(c-b).Length/3)
        start,finish = b + incoming*trim,b + outgoing*trim
        edges.append(cq.Edge.makeLine(previous,start))
        edges.append(cq.Edge.makeBezier([start,b,finish]))
        previous = finish
    edges.append(cq.Edge.makeLine(previous,points[-1]))
    path = cq.Wire.assembleEdges(edges)
    profile = cq.Plane(origin=points[0],normal=(points[1]-points[0]).normalized())
    return cq.Workplane(profile).circle(diameter/2).sweep(path)


def volume_overlap(a, b):
    return sum(s.Volume() for s in a.intersect(b).solids().vals())


def connected_surface(mesh):
    # Traverse shared edges. A watertight STL can still contain detached closed shells.
    neighbors = [[] for _ in mesh.faces]
    for a, b in mesh.face_adjacency:
        neighbors[a].append(b)
        neighbors[b].append(a)
    seen = {0}
    pending = [0]
    while pending:
        for face in neighbors[pending.pop()]:
            if face not in seen:
                seen.add(face)
                pending.append(face)
    return len(seen) == len(mesh.faces)
