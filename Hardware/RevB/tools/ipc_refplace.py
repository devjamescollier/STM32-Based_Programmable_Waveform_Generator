#!/usr/bin/env python3
"""Phase 5: move reference designators named in a DRC report's silk warnings to a clear spot.
Usage: <mcp-venv>/bin/python ipc_refplace.py drc.json [--apply]
Clear = text bbox (+0.15) misses every pad (F), every hole, every F.Silkscreen footprint graphic and
every other designator; >= 0.3 mm inside the board edge. Candidates: around the footprint courtyard,
0 deg and 90 deg, sorted by distance. Unplaceable designators are hidden (listed)."""
import json
import math
import re
import sys
from kipy import KiCad
from kipy.geometry import Vector2

BL_F_SILK, BL_F_CRTYD, BL_EDGE = 40, 50, 47  # kipy BoardLayer: F.SilkS, F.CrtYd, Edge.Cuts
drc = json.load(open(sys.argv[1]))
APPLY = "--apply" in sys.argv
RESTORE = [a.split("=", 1)[1].split(",") for a in sys.argv if a.startswith("--restore=")]
want = set(RESTORE[0]) if RESTORE else set()
for v in ([] if RESTORE else drc["violations"]):
    if v["type"] in ("silk_overlap", "silk_over_copper") and not v.get("excluded"):
        for i in v["items"]:
            m = re.match(r"Reference field of (\S+)", i["description"])
            if m:
                want.add(m.group(1))

b = KiCad().get_board()
fps = {f.reference_field.text.value: f for f in b.get_footprints()}
nm = lambda v: v / 1e6


def bbox(item):
    bb = b.get_item_bounding_box(item)
    return (nm(bb.pos.x), nm(bb.pos.y), nm(bb.pos.x + bb.size.x), nm(bb.pos.y + bb.size.y))


def ov(a, c, m=0.0):
    return not (a[2] + m <= c[0] or c[2] + m <= a[0] or a[3] + m <= c[1] or c[3] + m <= a[1])


obst = []          # (bbox, tag)
court = {}
for r, f in fps.items():
    cy = []
    for it in f.definition.items:
        cls = type(it).__name__
        lay = getattr(it, "layer", None)
        if cls == "Pad":
            try:
                obst.append((bbox(it), f"pad {r}.{it.number}"))
            except Exception:
                pass
        elif lay == BL_F_SILK and cls not in ("Field", "BoardText"):
            obst.append((bbox(it), f"silk {r}"))
        elif lay == BL_F_CRTYD:
            cy.append(bbox(it))
    if cy:
        court[r] = (min(c[0] for c in cy), min(c[1] for c in cy), max(c[2] for c in cy), max(c[3] for c in cy))
refbox = {}
for r, f in fps.items():
    t = f.reference_field.text
    if f.reference_field.visible and t.attributes.visible and t.layer == BL_F_SILK and r not in want:
        refbox[r] = bbox(t)
for t in b.get_text():
    if t.layer == BL_F_SILK:
        obst.append((bbox(t), "text"))
edge = [s for s in b.get_shapes() if s.layer == BL_EDGE]
EX = (min(nm(min(s.start.x, s.end.x)) for s in edge), min(nm(min(s.start.y, s.end.y)) for s in edge),
      max(nm(max(s.start.x, s.end.x)) for s in edge), max(nm(max(s.start.y, s.end.y)) for s in edge))

moves, hides = {}, []
for r in sorted(want):
    f = fps[r]
    t = f.reference_field.text
    cur = bbox(t)
    w0, h0 = cur[2] - cur[0], cur[3] - cur[1]
    if t.attributes.angle % 180 != 0:
        w0, h0 = h0, w0          # normalise to horizontal extents
    c = court.get(r, cur)
    cx, cy = (c[0] + c[2]) / 2, (c[1] + c[3]) / 2
    cands = []
    for ang in (0, 90):
        w, h = (w0, h0) if ang == 0 else (h0, w0)
        for s in (-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5):
            cands += [(cx + s, c[1] - h / 2 - 0.15, ang, w, h), (cx + s, c[3] + h / 2 + 0.15, ang, w, h),
                      (c[0] - w / 2 - 0.15, cy + s, ang, w, h), (c[2] + w / 2 + 0.15, cy + s, ang, w, h)]
    cands.sort(key=lambda q: math.hypot(q[0] - cx, q[1] - cy) + (0.3 if q[2] != (t.attributes.angle % 180) else 0))
    done = False
    for x, y, ang, w, h in cands:
        box = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
        if box[0] < EX[0] + 0.3 or box[1] < EX[1] + 0.3 or box[2] > EX[2] - 0.3 or box[3] > EX[3] - 0.3:
            continue
        if any(ov(box, o, 0.15) for o, tag in obst if not tag.endswith(" " + r) and tag != f"silk {r}"):
            continue
        if any(ov(box, o, 0.15) for o, tag in obst if tag.startswith(f"pad {r}.")):
            continue
        if any(ov(box, o, 0.1) for rr, o in refbox.items() if rr != r):
            continue
        moves[r] = (x, y, ang)
        refbox[r] = box
        done = True
        break
    if not done:
        hides.append(r)

print("moves:", {k: tuple(round(v, 2) for v in val) for k, val in moves.items()})
print("hide (no clear spot):", hides)
if APPLY:
    changed = []
    for r, (x, y, ang) in moves.items():
        f = fps[r]
        f.reference_field.text.position = Vector2.from_xy(round(x * 1e6), round(y * 1e6))
        f.reference_field.text.attributes.angle = float(ang)
        f.reference_field.text.layer = BL_F_SILK
        changed.append(f)
    for r in ([] if RESTORE else hides):
        f = fps[r]
        f.reference_field.text.attributes.visible = False
        changed.append(f)
    k = b.begin_commit()
    b.update_items(changed)
    b.push_commit(k, "Phase 5: reposition/hide crowded reference designators")
    print(f"applied to {len(changed)} footprints")
