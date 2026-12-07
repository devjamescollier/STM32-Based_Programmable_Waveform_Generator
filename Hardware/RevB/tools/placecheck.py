#!/usr/bin/env python3
"""Offline placement checker. Reads live geometry (work/geom.json from ipc_geometry.py),
applies a proposed placement {ref: (x, y, rot)}, and reports courtyard overlaps,
mounting-hole keep-out hits and courtyards outside the board outline.
Courtyards are axis-aligned bboxes (all rotations are multiples of 90 deg)."""
import json
import math
import sys

BOARD = (126.45, 79.05, 188.45, 127.05)          # G4-B outline
HOLES = [(129.95, 123.55), (129.95, 87.0), (155.5, 82.55), (184.95, 108.0)]
HOLE_R = 3.45                                     # MountingHole_3.2mm_M3 courtyard radius
EDGE_EXEMPT = {"J1", "J2", "J3"}                  # edge connectors may cross the outline


def rel_box(v):
    """Courtyard relative to the origin at rotation 0 (undo current rotation)."""
    c = v["courtyard"]
    pts = [(c[0] - v["x"], c[1] - v["y"]), (c[2] - v["x"], c[3] - v["y"])]
    return [rot(p, -v["rot"]) for p in pts]


def rot(p, deg):
    # KiCad: +angle is CCW on screen with +y down  ->  (x, y) -> (x cos + y sin, -x sin + y cos)
    a = math.radians(deg)
    x, y = p
    return (x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a))


def box_at(v, x, y, r):
    p = [rot(q, r) for q in rel_box(v)]
    xs = [q[0] for q in p]
    ys = [q[1] for q in p]
    return (x + min(xs), y + min(ys), x + max(xs), y + max(ys))


def ov(a, b, m=0.0):
    return not (a[2] + m <= b[0] or b[2] + m <= a[0] or a[3] + m <= b[1] or b[3] + m <= a[1])


def check(geom, placement, focus=None):
    boxes = {}
    for ref, v in geom.items():
        if not v["courtyard"]:
            continue
        x, y, r = placement.get(ref, (v["x"], v["y"], v["rot"]))
        boxes[ref] = box_at(v, x, y, r)
    problems = []
    refs = sorted(boxes)
    for i, a in enumerate(refs):
        b0 = boxes[a]
        on_board = ov(b0, BOARD)
        if not on_board:
            continue
        for b in refs[i + 1:]:
            if (focus and a not in focus and b not in focus):
                continue
            if ov(b0, boxes[b]):
                problems.append(f"overlap {a} / {b}")
        for hx, hy in HOLES:
            # circle-vs-box distance
            dx = max(b0[0] - hx, 0, hx - b0[2])
            dy = max(b0[1] - hy, 0, hy - b0[3])
            if math.hypot(dx, dy) < HOLE_R and (not focus or a in focus):
                problems.append(f"hole ({hx},{hy}) / {a}")
        if a not in EDGE_EXEMPT and (not focus or a in focus):
            if b0[0] < BOARD[0] or b0[1] < BOARD[1] or b0[2] > BOARD[2] or b0[3] > BOARD[3]:
                problems.append(f"off-board {a} {tuple(round(q, 2) for q in b0)}")
    return problems, boxes


if __name__ == "__main__":
    geom = json.load(open(sys.argv[1]))
    placement = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {}
    probs, boxes = check(geom, {k: tuple(v) for k, v in placement.items()}, focus=set(placement) or None)
    for p in probs:
        print(p)
    print(f"{len(probs)} problem(s)")
