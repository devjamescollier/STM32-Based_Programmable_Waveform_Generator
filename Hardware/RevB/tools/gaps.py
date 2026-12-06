#!/usr/bin/env python3
"""HW-23: list copper-to-copper gaps < LIMIT between different nets (tracks, pads, vias; zones excluded).
Pads are conservative rectangles/circles. Usage: gaps.py cu.json [limit]"""
import json, math, sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from copper import seg_to_pad, _seg_seg, _seg_pt, _rect_poly
s = json.load(open(sys.argv[1])); LIM = float(sys.argv[2]) if len(sys.argv) > 2 else 0.25
items = []
for t in s["tracks"]:
    items.append(("T", t["net"], t["layer"], (t["x1"], t["y1"], t["x2"], t["y2"]), t["w"] / 2, t))
for v in s["vias"]:
    for L in "FB":
        items.append(("V", v["net"], L, (v["x"], v["y"], v["x"], v["y"]), v["d"] / 2, v))
pads = [(p, L) for p in s["pads"] if p["type"] != 4 for L in p["layers"]]
out = []
for i, a in enumerate(items):
    for b in items[i + 1:]:
        if a[1] == b[1] or a[2] != b[2] or not a[1] or not b[1]:
            continue
        d = _seg_seg(a[3], b[3]) - a[4] - b[4]
        if d < LIM:
            out.append((round(d, 3), a[2], f"{a[0]}[{a[1]}]", f"{b[0]}[{b[1]}]", tuple(round(c, 2) for c in a[3][:2])))
    for p, L in pads:
        if p["net"] == a[1] or L != a[2] or not p["net"]:
            continue
        d = seg_to_pad(a[3], p) - a[4]
        if d < LIM:
            out.append((round(d, 3), L, f"{a[0]}[{a[1]}]", f"pad {p['ref']}.{p['num']}[{p['net']}]", tuple(round(c, 2) for c in a[3][:2])))
seen = set(); res = []
for o in sorted(out):
    k = (o[2], o[3], o[1])
    if k in seen: continue
    seen.add(k); res.append(o)
print(f"{len(res)} unique gap(s) < {LIM} mm (min allowed 0.20):")
for o in res: print("  ", o)
