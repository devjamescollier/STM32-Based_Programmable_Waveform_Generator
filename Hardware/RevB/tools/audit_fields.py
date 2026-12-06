#!/usr/bin/env python3
"""List placed symbols (excluding power/flags) with empty LCSC/MPN/Datasheet fields."""
import re, sys
s = open(sys.argv[1], encoding="utf-8").read()
s = s[s.index("(lib_symbols"):]
# skip lib_symbols block by finding placed symbols: they carry (lib_id ...)
for m in re.finditer(r'\(symbol\s*\(lib_id "([^"]+)"\)(.*?)\(instances', s, re.S):
    lib, body = m.group(1), m.group(2)
    if lib.startswith("power:"):
        continue
    p = dict(re.findall(r'\(property "([^"]+)" "([^"]*)"', body))
    unit = re.search(r'\(unit (\d+)\)', body)
    missing = [k for k in ("LCSC", "MPN", "Datasheet") if not p.get(k)]
    if missing:
        print(f'{p.get("Reference")} (unit {unit.group(1) if unit else 1}) {p.get("Value")}: missing {missing}')
