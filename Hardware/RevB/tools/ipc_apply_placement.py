#!/usr/bin/env python3
"""Apply a placement JSON {ref: [x, y, rot]} to the live board over IPC in ONE undoable commit.
Refuses if any footprint moved since the geometry snapshot (work/geom.json).
Usage: <mcp-venv>/bin/python ipc_apply_placement.py geom.json placement.json "commit message" """
import json
import sys
from kipy import KiCad
from kipy.geometry import Angle, Vector2

geom = json.load(open(sys.argv[1]))
plan = json.load(open(sys.argv[2]))
msg = sys.argv[3]
board = KiCad().get_board()
fps = {fp.reference_field.text.value: fp for fp in board.get_footprints()}
missing = [r for r in plan if r not in fps]
assert not missing, f"unknown refs {missing}"
for r in plan:
    fp, g = fps[r], geom[r]
    now = (round(fp.position.x / 1e6, 4), round(fp.position.y / 1e6, 4))
    assert abs(now[0] - g["x"]) < 1e-3 and abs(now[1] - g["y"]) < 1e-3, f"{r} moved since snapshot: {now}"
changed = []
for r, (x, y, rot) in plan.items():
    fp = fps[r]
    fp.position = Vector2.from_xy(round(x * 1e6), round(y * 1e6))
    fp.orientation = Angle.from_degrees(rot)
    changed.append(fp)
c = board.begin_commit()
board.update_items(changed)
board.push_commit(c, msg)
for fp in board.get_footprints():
    r = fp.reference_field.text.value
    if r in plan:
        print(f"{r:4s} -> ({fp.position.x / 1e6:.3f}, {fp.position.y / 1e6:.3f}) rot {fp.orientation.degrees:.1f}")
