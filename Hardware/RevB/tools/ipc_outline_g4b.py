#!/usr/bin/env python3
"""HW-21 (G4-B): move Edge.Cuts left edge 131.45 -> 126.45 and right edge 183.45 -> 188.45,
over IPC in one undoable commit. Refuses to run unless the outline is exactly the Rev A rectangle."""
from kipy import KiCad
from kipy.board_types import BoardLayer
from kipy.geometry import Vector2

OLD_L, OLD_R, NEW_L, NEW_R = 131.45, 183.45, 126.45, 188.45
nm = lambda v: round(v * 1e6)
board = KiCad().get_board()
segs = [s for s in board.get_shapes() if s.layer == BoardLayer.BL_Edge_Cuts]
assert len(segs) == 4 and all(type(s).__name__ == "BoardSegment" for s in segs), "unexpected outline"
xs = {round(p.x / 1e6, 3) for s in segs for p in (s.start, s.end)}
assert xs == {OLD_L, OLD_R}, f"outline already changed? x values {xs}"


def fix(p):
    x = round(p.x / 1e6, 3)
    return Vector2.from_xy(nm(NEW_L if x == OLD_L else NEW_R), p.y)


for s in segs:
    s.start = fix(s.start)
    s.end = fix(s.end)
c = board.begin_commit()
board.update_items(segs)
board.push_commit(c, "HW-21: G4-B outline +5 mm left and right")
for s in board.get_shapes():
    if s.layer == BoardLayer.BL_Edge_Cuts:
        print((s.start.x / 1e6, s.start.y / 1e6), (s.end.x / 1e6, s.end.y / 1e6))
