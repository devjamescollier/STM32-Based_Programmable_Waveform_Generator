#!/usr/bin/env python3
"""HW-16 items 2/4: generate GND stitching-via candidates and filter them.
Usage: stitch.py cu.json geom.json out_plan.json
Candidates: edge rows 1.5 mm in (5 mm pitch), 5 mm interior grid, a ring around the analog
section (2.5 mm pitch), and both sides of every B.Cu signal segment > 3 mm (1.0 mm offset).
Kept if: outside all courtyards (+0.1), >= 0.55 mm edge-to-edge from other-net copper (pads/tracks/vias),
>= 0.8 mm from any hole edge, >= 1.0 mm (centre) from the board edge, >= 2.0 mm from other GND vias."""
import json
import math
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from copper import seg_to_pad, _seg_pt  # noqa: E402

cu = json.load(open(sys.argv[1]))
geom = json.load(open(sys.argv[2]))
VR = 0.3
xs = [c for e in cu["outline"] for c in (e[0], e[2])]
ys = [c for e in cu["outline"] for c in (e[1], e[3])]
BX1, BX2, BY1, BY2 = min(xs), max(xs), min(ys), max(ys)
ANALOG = ["U2", "U5", "R1", "R2", "R3", "R4", "C1", "Q3", "Q4", "R7", "R8", "C14", "R15", "C2", "J3", "C11", "C12"]

cands = []  # (x, y, why)
p = 5.0
for i in range(int((BX2 - BX1 - 3) / p) + 1):
    x = BX1 + 1.5 + i * p
    cands += [(x, BY1 + 1.5, "edge"), (x, BY2 - 1.5, "edge")]
for j in range(int((BY2 - BY1 - 3) / p) + 1):
    y = BY1 + 1.5 + j * p
    cands += [(BX1 + 1.5, y, "edge"), (BX2 - 1.5, y, "edge")]
for i in range(1, int((BX2 - BX1) / p)):
    for j in range(1, int((BY2 - BY1) / p)):
        cands.append((BX1 + i * p + 1.0, BY1 + j * p + 1.0, "grid"))
bb = [geom[r]["courtyard"] for r in ANALOG if geom.get(r, {}).get("courtyard")]
ax1, ay1 = min(b[0] for b in bb) - 0.9, min(b[1] for b in bb) - 0.9
ax2, ay2 = max(b[2] for b in bb) + 0.9, max(b[3] for b in bb) + 0.9
step = 2.5
for k in range(int((ax2 - ax1) / step) + 1):
    x = ax1 + k * step
    cands += [(x, ay1, "ring"), (x, ay2, "ring")]
for k in range(int((ay2 - ay1) / step) + 1):
    y = ay1 + k * step
    cands += [(ax1, y, "ring"), (ax2, y, "ring")]
for t in cu["tracks"]:
    if t["layer"] != "B" or t["net"] == "GND":
        continue
    L = math.hypot(t["x2"] - t["x1"], t["y2"] - t["y1"])
    if L <= 3.0:
        continue
    ux, uy = (t["x2"] - t["x1"]) / L, (t["y2"] - t["y1"]) / L
    nx, ny = -uy, ux
    n = max(2, int(L / 4) + 1)
    for k in range(n):
        f = (k + 0.5) / n
        cx, cy = t["x1"] + f * (t["x2"] - t["x1"]), t["y1"] + f * (t["y2"] - t["y1"])
        off = t["w"] / 2 + 1.0
        cands += [(cx + nx * off, cy + ny * off, "bslot:" + t["net"]), (cx - nx * off, cy - ny * off, "bslot:" + t["net"])]

court = [v["courtyard"] for v in geom.values() if v.get("courtyard")]
holes = [(q["x"], q["y"], q["drill"] / 2 if q["drill"] else q["w"] / 2) for q in cu["pads"] if q["type"] in (1, 4)]
gvias = [(v["x"], v["y"]) for v in cu["vias"] if v["net"] == "GND"]


def ok(x, y):
    if not (BX1 + 1.0 <= x <= BX2 - 1.0 and BY1 + 1.0 <= y <= BY2 - 1.0):
        return "edge"
    for c in court:
        if c[0] - 0.1 <= x <= c[2] + 0.1 and c[1] - 0.1 <= y <= c[3] + 0.1:
            return "courtyard"
    for q in cu["pads"]:
        if q["net"] == "GND" and q["type"] != 4:
            continue
        if seg_to_pad((x, y, x, y), q) - VR < 0.55:
            return "pad"
    for t in cu["tracks"]:
        if t["net"] == "GND":
            continue
        if _seg_pt(x, y, t["x1"], t["y1"], t["x2"], t["y2"]) - t["w"] / 2 - VR < 0.55:
            return "track"
    for v in cu["vias"]:
        if v["net"] != "GND" and math.hypot(v["x"] - x, v["y"] - y) - v["d"] / 2 - VR < 0.55:
            return "via"
    for hx, hy, r in holes:
        if math.hypot(hx - x, hy - y) - r - VR < 0.8:
            return "hole"
    for gx, gy in gvias:
        if math.hypot(gx - x, gy - y) < 2.0:
            return "near-gnd-via"
    return None


kept, why = [], {}
for x, y, tag in cands:
    x, y = round(x, 2), round(y, 2)
    r = ok(x, y)
    if r is None:
        kept.append({"net": "GND", "x": x, "y": y, "tag": tag})
        gvias.append((x, y))
    else:
        why[r] = why.get(r, 0) + 1
json.dump({"delete": [], "tracks": [], "vias": kept}, open(sys.argv[3], "w"), indent=1)
by = {}
for v in kept:
    by[v["tag"].split(":")[0]] = by.get(v["tag"].split(":")[0], 0) + 1
print(f"candidates {len(cands)}, kept {len(kept)} {by}, rejected {why}")
