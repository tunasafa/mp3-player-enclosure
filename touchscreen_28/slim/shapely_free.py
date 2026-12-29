"""Point-in-outline test without extra packages, for KiCad's bundled Python."""
from math import hypot


def clear_of(outline, p, margin):
    x, y = p
    inside, nearest = False, 1e9
    for (ax, ay), (bx, by) in zip(outline, outline[1:]+outline[:1]):
        if (ay > y) != (by > y) and x < (bx-ax)*(y-ay)/(by-ay)+ax:
            inside = not inside
        t = max(0, min(1, ((x-ax)*(bx-ax)+(y-ay)*(by-ay))/((bx-ax)**2+(by-ay)**2)))
        nearest = min(nearest, hypot(x-ax-t*(bx-ax), y-ay-t*(by-ay)))
    return inside and nearest >= margin
