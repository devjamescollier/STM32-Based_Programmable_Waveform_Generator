#!/usr/bin/env python3
"""HW-16 check: SPI1_SCK B.Cu hops vs analog parts, and GND stitching vias flanking each hop.
Read-only over IPC (MCP venv python). Courtyard = F.CrtYd bounding box of each footprint."""
import math
import kipy
from kipy.util.units import to_mm

NET, B_CU, CRT = "SPI1_SCK", 34, 50
ANALOG = ["U5", "R1", "R2", "R3", "R4", "C1", "Q3", "Q4", "R7", "R8", "C14"]
b = kipy.KiCad().get_board()


def seg_pt(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - x1 - t * dx, py - y1 - t * dy), t


def seg_rect(s, r):
    (x1, y1, x2, y2), (rx1, ry1, rx2, ry2) = s, r
    if any(rx1 <= x <= rx2 and ry1 <= y <= ry2 for x, y in ((x1, y1), (x2, y2))):
        return 0.0
    edges = [(rx1, ry1, rx2, ry1), (rx2, ry1, rx2, ry2), (rx2, ry2, rx1, ry2), (rx1, ry2, rx1, ry1)]
    d = min(min(seg_pt(ex, ey, x1, y1, x2, y2)[0] for ex, ey in ((e[0], e[1]), (e[2], e[3]))) for e in edges)
    d = min([d] + [min(seg_pt(x, y, *e)[0] for x, y in ((x1, y1), (x2, y2))) for e in edges])
    # crossing test
    def ccw(a, b_, c): return (c[1] - a[1]) * (b_[0] - a[0]) - (b_[1] - a[1]) * (c[0] - a[0])
    for e in edges:
        p1, p2, p3, p4 = (x1, y1), (x2, y2), (e[0], e[1]), (e[2], e[3])
        if (ccw(p1, p2, p3) > 0) != (ccw(p1, p2, p4) > 0) and (ccw(p3, p4, p1) > 0) != (ccw(p3, p4, p2) > 0):
            return 0.0
    return d


crt = {}
for f in b.get_footprints():
    ref = f.reference_field.text.value
    if ref not in ANALOG:
        continue
    xs, ys = [], []
    for sh in f.definition.shapes:
        if sh.layer != CRT:
            continue
        bb = sh.bounding_box() if hasattr(sh, "bounding_box") else None
        for attr in ("start", "end", "top_left", "bottom_right"):
            if hasattr(sh, attr):
                p = getattr(sh, attr); xs.append(to_mm(p.x)); ys.append(to_mm(p.y))
        if hasattr(sh, "polygons"):
            for pwh in sh.polygons:
                for n in pwh.outline.nodes:
                    if n.has_point:
                        xs.append(to_mm(n.point.x)); ys.append(to_mm(n.point.y))
    crt[ref] = (min(xs), min(ys), max(xs), max(ys))

segs = [t for t in b.get_tracks() if t.net.name == NET and t.layer == B_CU]
# group B.Cu segments into hops (connected chains)
pts = [((round(to_mm(t.start.x), 3), round(to_mm(t.start.y), 3)), (round(to_mm(t.end.x), 3), round(to_mm(t.end.y), 3))) for t in segs]
hops, used = [], set()
for i in range(len(pts)):
    if i in used:
        continue
    chain, stack = [i], [i]; used.add(i)
    while stack:
        k = stack.pop()
        for j in range(len(pts)):
            if j not in used and set(pts[j]) & set(pts[k]):
                used.add(j); chain.append(j); stack.append(j)
    hops.append([pts[c] for c in chain])
gvias = [(to_mm(v.position.x), to_mm(v.position.y)) for v in b.get_vias() if v.net.name == "GND"]
print(f"{NET}: {len(segs)} B.Cu segments in {len(hops)} hop(s); total {sum(math.dist(a, c) for a, c in pts):.2f} mm")
for n, h in enumerate(hops, 1):
    L = sum(math.dist(a, c) for a, c in h)
    print(f"\nHop {n}: {L:.2f} mm, segments {h}")
    near = sorted((min(seg_rect((a[0], a[1], c[0], c[1]), crt[r]) for a, c in h), r) for r in crt)
    print("  courtyard clearance (mm): " + ", ".join(f"{r} {d:.2f}" for d, r in near))
    # flanking GND vias: within 2.5 mm of the hop, classify by side of the hop's main direction
    a0, a1 = h[0][0], h[-1][1]
    allp = [p for s in h for p in s]
    (sx, sy), (ex, ey) = min(allp), max(allp)
    dx, dy = ex - sx, ey - sy
    side = {+1: [], -1: []}
    for vx, vy in gvias:
        d = min(seg_pt(vx, vy, a[0], a[1], c[0], c[1])[0] for a, c in h)
        if d <= 2.5:
            cr = dx * (vy - sy) - dy * (vx - sx)
            side[1 if cr > 0 else -1].append((round(vx, 2), round(vy, 2), round(d, 2)))
    print(f"  GND vias ≤ 2.5 mm, side A: {side[1]}")
    print(f"  GND vias ≤ 2.5 mm, side B: {side[-1]}")
