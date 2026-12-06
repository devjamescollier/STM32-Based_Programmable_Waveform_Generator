#!/usr/bin/env python3
"""Diff two KiCad netlists (.net, kicadsexpr) by pin -> net and by component fields.

Usage: netdiff.py BASE.net NEW.net [--rename OLD=NEW ...]
--rename maps Rev A designators to Rev B ones (e.g. TH1=F1, D2=D3, D3=D2)
so pure renames do not show up as differences.
"""
import re
import sys


def parse(path):
    s = open(path, encoding="utf-8").read()
    pins = {}
    heads = list(re.finditer(r'\(net\s+\(code "?\d+"?\)\s+\(name "([^"]*)"\)', s))
    for i, m in enumerate(heads):
        start = m.end()
        end = heads[i + 1].start() if i + 1 < len(heads) else len(s)
        body = s[start:end]
        for r, p in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', body):
            pins.setdefault((r, p), set()).add(m.group(1))
    comps = {}
    for m in re.finditer(r'\(comp\s+\(ref "([^"]+)"\)(.*?)\(sheetpath', s, re.S):
        body = m.group(2)
        f = dict(re.findall(r'\(field\s+\(name "([^"]+)"\)\s+"([^"]*)"\)', body))
        v = re.search(r'\(value "([^"]*)"\)', body)
        fp = re.search(r'\(footprint "([^"]*)"\)', body)
        f["Value"] = v.group(1) if v else ""
        f["Footprint"] = fp.group(1) if fp else ""
        comps[m.group(1)] = f
    return pins, comps


def main():
    a, b = sys.argv[1], sys.argv[2]
    ren = {}
    if "--rename" in sys.argv:
        for kv in sys.argv[sys.argv.index("--rename") + 1:]:
            o, n = kv.split("=")
            ren[o] = n
    pa, ca = parse(a)
    pb, cb = parse(b)
    pa = {(ren.get(r, r), p): n for (r, p), n in pa.items()}
    ca = {ren.get(r, r): f for r, f in ca.items()}

    print("== Pin/net changes (ref.pin: old -> new)")
    for k in sorted(set(pa) | set(pb)):
        x, y = pa.get(k), pb.get(k)
        if x != y:
            print(f"  {k[0]}.{k[1]}: {sorted(x) if x else '-'} -> {sorted(y) if y else '-'}")
    print("== Component changes")
    for r in sorted(set(ca) | set(cb)):
        x, y = ca.get(r), cb.get(r)
        if x is None and y is not None:
            print(f"  + {r}: {y.get('Value')} {y.get('Footprint')} LCSC={y.get('LCSC','')}")
        elif y is None:
            print(f"  - {r}")
        elif x is not None:
            d = {k: (x.get(k), y.get(k)) for k in set(x) | set(y) if x.get(k) != y.get(k)}
            if d:
                print(f"  ~ {r}: " + "; ".join(f"{k}: {o!r}->{n!r}" for k, n_o in sorted(d.items()) for o, n in [n_o]))


if __name__ == "__main__":
    main()
