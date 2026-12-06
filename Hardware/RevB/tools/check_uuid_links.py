#!/usr/bin/env python3
"""Pre-F8 check: every PCB footprint's symbol path must resolve to a schematic symbol UUID
(otherwise Update PCB from Schematic deletes and re-adds the footprint, losing placement/routing).
Usage: check_uuid_links.py <sch> <pcb>"""
import re, sys
sch = open(sys.argv[1], encoding="utf-8").read(); pcb = open(sys.argv[2], encoding="utf-8").read()
owner = {}
for m in re.finditer(r'\n\t\(symbol\s*\n\t\t\(lib_id "[^"]+"\)(.*?)\n\t\)', sch, re.S):
    b = m.group(1)
    ref = re.search(r'\(property "Reference" "([^"]+)"', b).group(1)
    for u in re.findall(r'\n\t\t\(uuid "([^"]+)"\)', b):
        owner[u] = ref
bad = 0
for m in re.finditer(r'\n\t\(footprint "[^"]+"(.*?)(?=\n\t\(footprint|\n\t\((?:gr_|segment|via|zone|arc|embedded|group))', pcb, re.S):
    b = m.group(1)
    ref = re.search(r'\(property "Reference" "([^"]+)"', b).group(1)
    p = re.search(r'\(path "/([^"]+)"\)', b)
    tgt = owner.get(p.group(1)) if p else None
    tag = "OK" if tgt == ref else ("RENAME -> " + tgt if tgt else "NO SYMBOL (F8 will DELETE)")
    if tag != "OK":
        print(f"{ref:5s} {tag}"); bad += tgt is None
print(f"footprints without a symbol: {bad}")
