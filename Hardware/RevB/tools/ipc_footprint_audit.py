#!/usr/bin/env python3
"""READ-ONLY: dump fabrication attributes / position / rotation of every footprint in the
board open in KiCad (IPC API via kipy) and compare with the .kicad_pcb on disk.
Usage: <mcp-venv>/bin/python ipc_footprint_audit.py <board.kicad_pcb>
Never calls any setter, commit or save."""
import re
import sys
from kipy import KiCad

disk = open(sys.argv[1], encoding="utf-8").read()
disk_fp = {}
for m in re.finditer(r'\n\t\(footprint "([^"]+)"(.*?)(?=\n\t\(footprint|\n\t\((?:gr_|segment|via|zone|arc|embedded|group))', disk, re.S):
    b = m.group(2)
    ref = re.search(r'\(property "Reference" "([^"]+)"', b).group(1)
    at = re.search(r'\n\t\t\(at ([\-\d.]+) ([\-\d.]+)(?: ([\-\d.]+))?\)', b)
    attr = re.search(r'\(attr ([^)]*)\)', b)
    disk_fp[ref] = dict(lib=m.group(1), x=float(at.group(1)), y=float(at.group(2)),
                        rot=float(at.group(3) or 0), attr=(attr.group(1) if attr else ""),
                        dnp="(dnp" in b and "(dnp yes)" in b)

kicad = KiCad()
board = kicad.get_board()
print("live board:", board.name)
diffs = 0
for fp in board.get_footprints():
    ref = fp.reference_field.text.value
    a = fp.attributes
    live = dict(
        lib=str(fp.definition.id.to_string() if hasattr(fp.definition.id, "to_string") else fp.definition.id),
        x=round(fp.position.x / 1e6, 4), y=round(fp.position.y / 1e6, 4),
        rot=round(fp.orientation.degrees, 3),
        dnp=getattr(a, "do_not_populate", None),
        excl_bom=getattr(a, "exclude_from_bill_of_materials", None),
        excl_pos=getattr(a, "exclude_from_position_files", None),
    )
    d = disk_fp.get(ref)
    flags = [k for k in ("dnp", "excl_bom", "excl_pos") if live[k]]
    notes = []
    if d is None:
        notes.append("NOT ON DISK")
    else:
        if abs(d["x"] - live["x"]) > 1e-3 or abs(d["y"] - live["y"]) > 1e-3:
            notes.append(f"pos disk ({d['x']},{d['y']}) live ({live['x']},{live['y']})")
        if abs(((d["rot"] - live["rot"]) + 180) % 360 - 180) > 1e-3:
            notes.append(f"rot disk {d['rot']} live {live['rot']}")
        if bool(d["dnp"]) != bool(live["dnp"]):
            notes.append(f"dnp disk {d['dnp']} live {live['dnp']}")
    if flags or notes:
        diffs += 1
        print(f"{ref:5s} flags={flags} {'; '.join(notes)}")
missing = set(disk_fp) - {fp.reference_field.text.value for fp in board.get_footprints()}
for r in sorted(missing):
    print(f"{r:5s} ON DISK BUT NOT LIVE")
print(f"footprints live={len(board.get_footprints())} disk={len(disk_fp)}; flagged/different: {diffs}")
