#!/usr/bin/env python3
"""HW-13 cosmetic layout patch (user-approved 2026-12-05), run with Eeschema closed.
1. Translate every top-level item lying wholly inside the SWD HEADER box
   (x 115.57..138.43, y 87.63..127) by DX = +22.86 mm (9 grid steps).
2. Replace the 4 USB MODULE border bus segments with a 6-segment outline:
   x 83.82..137.16, y 87.63..137.16, plus a lower-left extension to y 148.59 for x <= 107.95.
No electrical item outside the SWD box is touched.
"""
import re
import sys
import uuid

DX = 22.86
SWD = (115.5, 138.5, 87.5, 127.1)
OLD_USB_BUS = {
    ((83.82, 127.0), (114.3, 127.0)),
    ((83.82, 87.63), (83.82, 127.0)),
    ((114.3, 87.63), (114.3, 127.0)),
    ((114.3, 87.63), (83.82, 87.63)),
}
NEW_USB_BUS = [
    ((83.82, 87.63), (137.16, 87.63)),
    ((137.16, 87.63), (137.16, 137.16)),
    ((137.16, 137.16), (107.95, 137.16)),
    ((107.95, 137.16), (107.95, 148.59)),
    ((107.95, 148.59), (83.82, 148.59)),
    ((83.82, 148.59), (83.82, 87.63)),
]

path = sys.argv[1]
s = open(path, encoding="utf-8").read()
heads = list(re.finditer(r"\n\t\((wire|bus|label|global_label|junction|no_connect|text|symbol)\b", s))
# top-level end marker for the last item
tail_idx = re.search(r"\n\s*\(sheet_instances", s).start()


def fmt(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


def inside(pts, box):
    x0, x1, y0, y1 = box
    return pts and all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in pts)


out, pos, moved, removed = [], 0, 0, 0
bus_template = None
for k, m in enumerate(heads):
    start = m.start()
    end = heads[k + 1].start() if k + 1 < len(heads) else tail_idx
    seg = s[start:end]
    kind = m.group(1)
    if kind == "symbol" and "(lib_id" not in seg[:200]:
        continue
    if kind in ("wire", "bus"):
        pts = [(float(a), float(b)) for a, b in re.findall(r"\(xy ([\-\d.]+) ([\-\d.]+)\)", seg)][:2]
    else:
        at = re.search(r"\(at ([\-\d.]+) ([\-\d.]+)", seg)
        pts = [(float(at.group(1)), float(at.group(2)))] if at else []
    if kind == "bus":
        key = tuple(pts)
        if key in OLD_USB_BUS or tuple(reversed(key)) in OLD_USB_BUS:
            bus_template = bus_template or seg
            out.append(s[pos:start])
            pos = end
            removed += 1
            continue
    if inside(pts, SWD):
        def shift_at(mm):
            return f"(at {fmt(float(mm.group(1)) + DX)} {mm.group(2)}"

        def shift_xy(mm):
            return f"(xy {fmt(float(mm.group(1)) + DX)} {mm.group(2)})"
        new = re.sub(r"\(at ([\-\d.]+) ([\-\d.]+)", shift_at, seg)
        new = re.sub(r"\(xy ([\-\d.]+) ([\-\d.]+)\)", shift_xy, new)
        out.append(s[pos:start])
        out.append(new)
        pos = end
        moved += 1
out.append(s[pos:])
s2 = "".join(out)

assert removed == 4, f"expected 4 USB border segments, found {removed}"
assert bus_template is not None
new_bus = []
for (a, b), (c, d) in NEW_USB_BUS:
    t = re.sub(r"\(pts\s*\(xy [^)]*\)\s*\(xy [^)]*\)\s*\)",
               f"(pts\n\t\t\t(xy {fmt(a)} {fmt(b)}) (xy {fmt(c)} {fmt(d)})\n\t\t)", bus_template, count=1)
    t = re.sub(r'\(uuid "[^"]+"\)', f'(uuid "{uuid.uuid4()}")', t, count=1)
    new_bus.append(t)
ins = re.search(r"\n\s*\(sheet_instances", s2).start()
s2 = s2[:ins] + "".join(new_bus) + s2[ins:]
assert s2.count("(") - s2.count(")") == 0, "paren balance broken"
open(path, "w", encoding="utf-8").write(s2)
print(f"SWD items moved: {moved}; USB border segments replaced: {removed} -> {len(NEW_USB_BUS)}")
