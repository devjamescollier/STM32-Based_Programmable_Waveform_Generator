#!/usr/bin/env python3
"""Summarise a kicad-cli DRC JSON: counts, then every non-excluded error that does NOT involve a zone
(zone items are stale until refill), grouped by type with the involved items and positions."""
import collections, json, sys
d = json.load(open(sys.argv[1]))
v = [x for x in d["violations"] if not x.get("excluded")]
print("counts:", dict(collections.Counter((x["severity"], x["type"]) for x in v)))
print("unconnected:", len(d["unconnected_items"]), " parity:", len(d.get("schematic_parity", [])))
nz = [x for x in v if x["severity"] == "error" and not any("Zone" in i["description"] for i in x["items"])]
print(f"non-zone errors: {len(nz)}")
seen = set()
for x in sorted(nz, key=lambda x: x["type"]):
    key = (x["type"], tuple(sorted(i["description"][:55] for i in x["items"])))
    if key in seen:
        continue
    seen.add(key)
    print(f"  {x['type']:20s} " + " | ".join(f"{i['description'][:55]} @({i['pos']['x']:.2f},{i['pos']['y']:.2f})" for i in x["items"]))
if "-u" in sys.argv:
    for x in d["unconnected_items"]:
        print("  UNCONNECTED " + " | ".join(f"{i['description'][:50]} @({i['pos']['x']:.2f},{i['pos']['y']:.2f})" for i in x["items"]))
