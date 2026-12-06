#!/usr/bin/env python3
"""HW-16 item 1 over IPC (one commit), then refill:
 - B.Cu GND zone outline: old board rectangle -> G4-B outline (126.45..188.45 x 79.05..127.05); settings untouched.
 - New F.Cu GND zone: copy of the B.Cu zone with clearance 0.25, min width 0.20, outline inset 0.5 mm.
Refuses if the board already has an F.Cu zone or the B.Cu zone outline is not the Rev A rectangle."""
from kipy import KiCad
from kipy.geometry import Vector2

F_CU, B_CU = 3, 34
nm = lambda v: round(v * 1e6)
board = KiCad().get_board()
zones = board.get_zones()
assert not any(F_CU in list(z.layers) for z in zones), "F.Cu zone already exists"
bz = [z for z in zones if list(z.layers) == [B_CU] and z.net.name == "GND"]
assert len(bz) == 1, "expected exactly one B.Cu GND zone"
bz = bz[0]
pts = [(n.point.x / 1e6, n.point.y / 1e6) for n in bz.outline.outline.nodes]
assert sorted(pts) == sorted([(131.45, 79.05), (183.45, 79.05), (183.45, 127.05), (131.45, 127.05)]), pts


def set_rect(zone, x1, y1, x2, y2):
    from kipy.geometry import PolyLineNode
    poly = zone.outline
    poly.outline.clear()
    for x, y in [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]:
        poly.outline.append(PolyLineNode.from_xy(nm(x), nm(y)))
    zone.outline = poly


set_rect(bz, 126.45, 79.05, 188.45, 127.05)

fz = bz.clone() if hasattr(bz, "clone") else None
assert fz is not None
fz.layers = [F_CU]
fz.clearance = nm(0.25)
fz.min_thickness = nm(0.20)
fz.priority = 0
set_rect(fz, 126.95, 79.55, 187.95, 126.55)

c = board.begin_commit()
board.update_items([bz])
board.create_items([fz])
board.push_commit(c, "HW-16: F.Cu GND pour; B.Cu GND zone outline to G4-B board edge")
board.refill_zones()
for z in board.get_zones():
    print(list(z.layers), z.net.name, "clearance", z.clearance / 1e6, "min", z.min_thickness / 1e6,
          "outline", [(n.point.x / 1e6, n.point.y / 1e6) for n in z.outline.outline.nodes], "filled", z.filled)
