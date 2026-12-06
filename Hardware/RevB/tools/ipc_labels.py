#!/usr/bin/env python3
"""HW-19/HW-20: place silkscreen labels near anchors, clear of pads/holes/silk/courtyards/edge.
Usage: <mcp-venv>/bin/python ipc_labels.py [--apply]
Text: 1.0 mm high, 0.15 mm stroke (HW-20 minimums). Width estimate 0.83*h per char (calibrated on
the board's existing stroke-font text), height 1.87*h incl. stroke."""
import math
import sys
from kipy import KiCad
from kipy.board_types import BoardText
from kipy.geometry import Vector2
from kipy.proto.board.board_types_pb2 import BoardLayer as L

F_SILK, F_CRTYD, EDGE = L.Value("BL_F_SilkS"), L.Value("BL_F_Fab"), L.Value("BL_Edge_Cuts")  # bodies = F.Fab outlines
H, STROKE = 1.0, 0.15
APPLY = "--apply" in sys.argv
b = KiCad().get_board()
fps = {f.reference_field.text.value: f for f in b.get_footprints()}
nm = lambda v: v / 1e6


def pad_xy(ref, num):
    for it in fps[ref].definition.items:
        if type(it).__name__ == "Pad" and it.number == num:
            return nm(it.position.x), nm(it.position.y)
    raise KeyError((ref, num))


def fpxy(ref):
    f = fps[ref]
    return nm(f.position.x), nm(f.position.y)


# (text, anchor, allow-inside-own-courtyard-of, search radius)
LABELS = [
    ("SIN", fpxy("D1"), None, 4), ("TRI", fpxy("D2"), None, 4), ("SQR", fpxy("D3"), None, 4),
    ("AMP", fpxy("D4"), None, 4), ("FREQ", (fpxy("D5")[0], fpxy("D5")[1] + 3.6), None, 1.5),
    ("RST", pad_xy("J1", "1"), "J1", 2.5), ("GND", pad_xy("J1", "2"), "J1", 2.5), ("CLK", pad_xy("J1", "3"), "J1", 2.5),
    ("DIO", pad_xy("J1", "4"), "J1", 2.5), ("3V3", pad_xy("J1", "5"), "J1", 2.5),
    ("1", (pad_xy("J1", "1")[0] - 1.6, pad_xy("J1", "1")[1]), "J1", 2.0),
    ("GND", pad_xy("J3", "1"), None, 5), ("OUT", pad_xy("J3", "2"), None, 5), ("≥10kΩ", (182.6, 104.8), None, 2),
    ("WAVE", fpxy("SW1"), None, 11), ("RESET", fpxy("SW2"), None, 7), ("MODE", fpxy("SW3"), None, 7),
    ("ADJ", fpxy("RV1"), None, 9), ("5V USB", fpxy("J2"), None, 8),
    ("GND", fpxy("TP1"), None, 4), ("DAC", fpxy("TP2"), None, 4), ("SIN", fpxy("TP3"), None, 4), ("SQR", fpxy("TP4"), None, 4),
    ("Rev B 2026-12", (163.0, 81.5), None, 12),
]


def bbox(item):
    bb = b.get_item_bounding_box(item)
    return (nm(bb.pos.x), nm(bb.pos.y), nm(bb.pos.x + bb.size.x), nm(bb.pos.y + bb.size.y))


def ov(a, c, m=0.0):
    return not (a[2] + m <= c[0] or c[2] + m <= a[0] or a[3] + m <= c[1] or c[3] + m <= a[1])


hard, court = [], {}
for r, f in fps.items():
    cy = []
    for it in f.definition.items:
        lay = getattr(it, "layer", None)
        if type(it).__name__ in ("Field", "FootprintField"):
            continue   # fields have no KIID for bounding boxes; the reference text is added below
        if type(it).__name__ == "Pad":
            hard.append(bbox(it))
        elif lay == F_SILK:
            hard.append(bbox(it))
        elif lay == F_CRTYD:
            cy.append(bbox(it))
    if cy:
        court[r] = (min(c[0] for c in cy), min(c[1] for c in cy), max(c[2] for c in cy), max(c[3] for c in cy))
    t = f.reference_field.text
    if t.layer == F_SILK:
        hard.append(bbox(t))
for t in b.get_text():
    if t.layer == F_SILK:
        hard.append(bbox(t))
edge = [s for s in b.get_shapes() if s.layer == EDGE and hasattr(s, "start")]
EX = (min(nm(min(s.start.x, s.end.x)) for s in edge), min(nm(min(s.start.y, s.end.y)) for s in edge),
      max(nm(max(s.start.x, s.end.x)) for s in edge), max(nm(max(s.start.y, s.end.y)) for s in edge))

placed = []
for text, (ax, ay), own, rad in LABELS:
    sx = 0.8 if own == "J1" else 1.0
    caps = not any(ch in "gjpqy" for ch in text)
    w0, h0 = len(text) * 0.83 * sx + STROKE, (1.4 if caps else 1.87) * H
    best = None
    steps = [i * 0.25 for i in range(int(rad / 0.25) + 1)]
    cands = sorted({(round(ax + dx, 2), round(ay + dy, 2)) for dx in steps + [-s for s in steps] for dy in steps + [-s for s in steps]
                    if math.hypot(dx, dy) <= rad}, key=lambda q: math.hypot(q[0] - ax, q[1] - ay))
    for (x, y), ang in [(q, a) for q in cands for a in (0, 90)]:
        w, h = (w0, h0) if ang == 0 else (h0, w0)
        box = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
        if box[0] < EX[0] + 0.5 or box[1] < EX[1] + 0.5 or box[2] > EX[2] - 0.5 or box[3] > EX[3] - 0.5:
            continue
        if any(ov(box, o, 0.15) for o in hard):
            continue
        if any(ov(box, c, 0.0) for r, c in court.items() if r != own):
            continue
        if any(ov(box, p[1], 0.2) for p in placed):
            continue
        best = (x, y, box, ang)
        break
    print(f"{text!r:16s} -> {('(%.2f, %.2f) %d deg' % (best[0], best[1], best[3])) if best else 'NO SPOT'}")
    if best:
        placed.append((text, best[2], best[0], best[1], best[3], sx))

if APPLY:
    items = []
    for text, box, x, y, ang, sx in placed:
        t = BoardText()
        t.value = text
        t.layer = F_SILK
        t.position = Vector2.from_xy(round(x * 1e6), round(y * 1e6))
        t.attributes.size = Vector2.from_xy(round(sx * 1e6), round(H * 1e6))
        t.attributes.stroke_width = round(STROKE * 1e6)
        t.attributes.horizontal_alignment = 2   # centre
        t.attributes.vertical_alignment = 2     # centre
        t.attributes.angle = float(ang)
        items.append(t)
    k = b.begin_commit()
    b.create_items(items)
    b.push_commit(k, "HW-19/HW-20: silkscreen labels")
    print(f"created {len(items)} labels")
