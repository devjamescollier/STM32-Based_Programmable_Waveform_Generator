#!/usr/bin/env python3
"""VER-02: JLCPCB BOM (Comment,Designator,Footprint,LCSC Part #,Quantity) from the KiCad BOM export,
grouped by LCSC + footprint, plus a verification table against the local JLCPCB catalog snapshot."""
import csv, json, sqlite3, sys, collections
raw, out_bom, out_rep = sys.argv[1:4]
import os
DB = os.environ.get("JLCPCB_DB", os.path.expanduser("~/Library/Application Support/kicad-mcp/jlcpcb_parts.db"))  # local JLCPCB catalog snapshot (SQLite)
rows = list(csv.DictReader(open(raw)))
grp = collections.OrderedDict()
for r in rows:
    k = (r["LCSC"], r["Footprint"].split(":")[-1])
    g = grp.setdefault(k, {"refs": [], "value": r["Value"], "mpn": r["MPN"]})
    g["refs"] += [x for x in r["Reference"].split(",") if x]
db = sqlite3.connect(DB)
def natkey(ref):
    import re
    m = re.match(r"([A-Z]+)(\d+)", ref); return (m.group(1), int(m.group(2)))
with open(out_bom, "w", newline="") as f:
    w = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity"])
    for (lcsc, fp), g in sorted(grp.items(), key=lambda kv: natkey(sorted(kv[1]["refs"], key=natkey)[0])):
        refs = sorted(g["refs"], key=natkey)
        comment = f'{g["mpn"]} {g["value"]}' if g["mpn"] and g["value"] not in g["mpn"] else g["mpn"] or g["value"]
        w.writerow([comment, ", ".join(refs), fp, lcsc, len(refs)])
rep = ["| Designators | LCSC | MPN (schematic) | MPN (catalog) | Package (catalog) | Type | Stock (2026-10-27) | Unit price @10 boards (USD) | Check |", "|---|---|---|---|---|---|---|---|---|"]
tot = 0.0; ext = 0; missing = []
for (lcsc, fp), g in grp.items():
    q = db.execute("select mfr_part, package, library_type, stock, price_json from components where lcsc=?", (lcsc,)).fetchone()
    refs = ", ".join(sorted(g["refs"], key=natkey)); n = len(g["refs"])
    if not q:
        rep.append(f"| {refs} | {lcsc} | {g['mpn']} | — | — | — | **not in snapshot** | — | **recheck live** |"); missing.append(lcsc); continue
    mpn, pkg, typ, stock, pj = q
    price = None
    try:
        br = sorted(json.loads(pj), key=lambda b: b.get("qty", b.get("qFrom", 0)))
        need = 10 * n
        for b in br:
            if b.get("qty", b.get("qFrom", 0)) <= need: price = float(b.get("price", 0))
    except Exception:
        pass
    ok = "✓" if mpn.replace("#", "").upper().startswith(g["mpn"].replace("#", "").upper()[:8]) else "**MPN differs**"
    if typ == "Extended": ext += 1
    if price: tot += price * n
    rep.append(f"| {refs} | {lcsc} | {g['mpn']} | {mpn} | {pkg} | {typ} | {stock} | {price if price is not None else '?'} | {ok} |")
rep.append("")
rep.append(f"Lines: {len(grp)}; placements: {sum(len(g['refs']) for g in grp.values())}; Extended lines: {ext}; not in snapshot: {missing or 'none'}; parts cost per board at 10 boards ≈ USD {tot:.2f} (excludes JLCPCB setup/Extended fees and those not in snapshot).")
open(out_rep, "w").write("\n".join(rep) + "\n")
print("\n".join(rep[-3:]))
