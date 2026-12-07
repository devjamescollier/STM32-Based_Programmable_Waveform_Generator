#!/usr/bin/env python3
"""READ-ONLY: dump live-board footprint geometry over IPC (kipy) to JSON.
Per footprint: position, rotation, layer, bounding box, courtyard bbox, pads (number, net, x, y, size).
Usage: <mcp-venv>/bin/python ipc_geometry.py out.json"""
import json
import sys
from kipy import KiCad
from kipy.board_types import BoardLayer


def mm(v):
    return round(v / 1e6, 4)


kicad = KiCad()
board = kicad.get_board()
out = {}
for fp in board.get_footprints():
    ref = fp.reference_field.text.value
    pads = []
    crt = []
    for item in fp.definition.items:
        cls = type(item).__name__
        if cls == "Pad":
            net = item.net.name if item.net else ""
            pads.append(dict(num=item.number, net=net, x=mm(item.position.x), y=mm(item.position.y)))
        elif hasattr(item, "layer") and item.layer == BoardLayer.BL_F_CrtYd or getattr(item, "layer", None) == BoardLayer.BL_B_CrtYd:
            try:
                bb = board.get_item_bounding_box(item)
                crt.append((mm(bb.pos.x), mm(bb.pos.y), mm(bb.pos.x + bb.size.x), mm(bb.pos.y + bb.size.y)))
            except Exception:
                pass
    cy = None
    if crt:
        cy = [min(c[0] for c in crt), min(c[1] for c in crt), max(c[2] for c in crt), max(c[3] for c in crt)]
    out[ref] = dict(
        x=mm(fp.position.x), y=mm(fp.position.y), rot=round(fp.orientation.degrees, 3),
        layer=str(fp.layer), lib=str(fp.definition.id), courtyard=cy, pads=pads,
        value=fp.value_field.text.value,
    )
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(f"{len(out)} footprints written to {sys.argv[1]}")
