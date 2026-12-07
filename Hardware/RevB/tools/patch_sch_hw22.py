#!/usr/bin/env python3
"""HW-22 scripted edits (user-approved 2026-12-05), applied with Eeschema closed:
1. Title block: rev "A" -> "B", date -> 2026-12-05.
2. Copy LCSC/MPN fields onto every placed unit of U5 (TLV2372) that lacks them.
Touches nothing else. Usage: patch_sch_hw22.py <file.kicad_sch>
"""
import re
import sys

path = sys.argv[1]
s = open(path, encoding="utf-8").read()
orig = s

# 1. Title block (exactly one occurrence expected)
tb = re.search(r"\(title_block.*?\n\t\)", s, re.S)
assert tb, "title_block not found"
block = tb.group(0)
new_block = re.sub(r'\(rev "[^"]*"\)', '(rev "B")', block)
new_block = re.sub(r'\(date "[^"]*"\)', '(date "2026-12-05")', new_block)
s = s[: tb.start()] + new_block + s[tb.end():]

# 2. U5 units
FIELDS = '''    (property "LCSC" "C27204" (at {x} {y} 0)
      (effects (font (size 1.27 1.27)) (hide yes))
    )
    (property "MPN" "TLV2372IDR" (at {x} {y} 0)
      (effects (font (size 1.27 1.27)) (hide yes))
    )
'''
out = []
pos = 0
patched = 0
for m in re.finditer(r'\(lib_id "Amplifier_Operational:TLV2372"\)', s):
    start = m.start()
    if start < pos:
        continue
    end = s.find("\n\t(", start)  # next top-level item ends this symbol block
    blk = s[start:end]
    if '(property "LCSC"' in blk:
        continue
    at = re.search(r"\(at ([\-\d.]+) ([\-\d.]+)", blk)
    pin = blk.find("\n\t\t(pin ")
    assert at and pin != -1, "unexpected U5 block layout"
    ins = start + pin + 1
    out.append(s[pos:ins])
    out.append(FIELDS.format(x=at.group(1), y=at.group(2)))
    pos = ins
    patched += 1
out.append(s[pos:])
s = "".join(out)

assert s.count("(") - s.count(")") == orig.count("(") - orig.count(")"), "paren balance changed"
open(path, "w", encoding="utf-8").write(s)
print(f"title block patched; U5 units patched: {patched}")
