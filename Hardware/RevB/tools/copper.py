#!/usr/bin/env python3
"""Phase 4 helper (run with the MCP venv python, which has kipy).

  copper.py dump  OUT.json                         read-only snapshot of live copper
  copper.py render SNAP.json X1 Y1 X2 Y2 OUT.png [F|B|FB] [NET,NET...]
  copper.py check SNAP.json PLAN.json              clearance-check a routing plan (no writes)
  copper.py apply SNAP.json PLAN.json "message"    check, then create tracks/vias + delete ids in ONE commit

PLAN.json: {"delete": [track/via ids], "tracks": [{"net":N,"layer":"F"|"B","w":0.3,"pts":[[x,y],...]}],
            "vias": [{"net":N,"x":..,"y":..}]}
Rules checked: 0.20 mm copper-copper (other nets), 0.50 mm copper-to-edge, vias 0.6/0.3.
Shapes are conservative: roundrect/oval pads are treated as their full rectangle.
"""
import json
import math
import os
import subprocess
import sys

CLR, EDGE_CLR, VIA_D, VIA_DRILL = 0.20, 0.50, 0.6, 0.3
F_CU, B_CU = 3, 34  # kipy BoardLayer enum values for F.Cu / B.Cu


# ---------------------------------------------------------------- geometry
def _seg_pt(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - x1 - t * dx, py - y1 - t * dy)


def _seg_seg(a, b):
    (x1, y1, x2, y2), (x3, y3, x4, y4) = a, b

    def ccw(ax, ay, bx, by, cx, cy):
        return (cy - ay) * (bx - ax) - (by - ay) * (cx - ax)
    d1, d2 = ccw(x3, y3, x4, y4, x1, y1), ccw(x3, y3, x4, y4, x2, y2)
    d3, d4 = ccw(x1, y1, x2, y2, x3, y3), ccw(x1, y1, x2, y2, x4, y4)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return 0.0
    return min(_seg_pt(x1, y1, x3, y3, x4, y4), _seg_pt(x2, y2, x3, y3, x4, y4),
               _seg_pt(x3, y3, x1, y1, x2, y2), _seg_pt(x4, y4, x1, y1, x2, y2))


def _rect_poly(p):
    a = math.radians(p["angle"])
    c, s = math.cos(a), math.sin(a)
    hw, hh = p["w"] / 2, p["h"] / 2
    pts = []
    for dx, dy in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)):
        pts.append((p["x"] + dx * c + dy * s, p["y"] - dx * s + dy * c))
    return pts


def _inside(px, py, poly):
    sign = None
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        cr = (x2 - x1) * (py - y1) - (y2 - y1) * (px - x1)
        if sign is None:
            sign = cr > 0
        elif (cr > 0) != sign and abs(cr) > 1e-12:
            return False
    return True


def seg_to_pad(seg, p):
    """Edge-to-edge distance between a zero-width segment and a pad's copper."""
    x1, y1, x2, y2 = seg
    if p["shape"] == "circle":
        return _seg_pt(p["x"], p["y"], x1, y1, x2, y2) - p["w"] / 2
    poly = _rect_poly(p)
    if _inside(x1, y1, poly) or _inside(x2, y2, poly):
        return 0.0
    return min(_seg_seg(seg, (poly[i][0], poly[i][1], poly[(i + 1) % 4][0], poly[(i + 1) % 4][1])) for i in range(4))


# ---------------------------------------------------------------- dump (read-only)
def dump(out):
    from kipy import KiCad
    from kipy.board_types import BoardLayer
    b = KiCad().get_board()
    lname = lambda v: BoardLayer.Name(v)
    snap = {"pads": [], "tracks": [], "vias": [], "outline": []}
    for fp in b.get_footprints():
        ref = fp.reference_field.text.value
        for it in fp.definition.items:
            if type(it).__name__ != "Pad":
                continue
            ps = it.padstack
            cl = ps.copper_layers[0] if ps.copper_layers else None
            layers = [lname(l) for l in ps.layers]
            cu = [l for l in layers if l in ("BL_F_Cu", "BL_B_Cu")]
            if any(l == "BL_F_Cu" for l in layers) and any(l == "BL_B_Cu" for l in layers):
                cu = ["BL_F_Cu", "BL_B_Cu"]
            if it.pad_type in (1,):  # PTH: all copper layers
                cu = ["BL_F_Cu", "BL_B_Cu"]
            shape = {1: "circle"}.get(cl.shape, "rect") if cl else "circle"
            snap["pads"].append(dict(
                ref=ref, num=it.number, net=it.net.name if it.net else "",
                x=it.position.x / 1e6, y=it.position.y / 1e6,
                w=cl.size.x / 1e6 if cl else 0, h=cl.size.y / 1e6 if cl else 0,
                angle=ps.angle.degrees, shape=shape, type=it.pad_type,
                drill=(ps.drill.diameter.x / 1e6 if ps.drill and ps.drill.diameter.x else 0),
                layers=["F" if l == "BL_F_Cu" else "B" for l in cu]))
    for t in b.get_tracks():
        if not hasattr(t, "start"):
            continue
        snap["tracks"].append(dict(id=t.id.value, net=t.net.name, w=t.width / 1e6,
                                   layer="F" if t.layer == F_CU else ("B" if t.layer == B_CU else str(t.layer)),
                                   x1=t.start.x / 1e6, y1=t.start.y / 1e6, x2=t.end.x / 1e6, y2=t.end.y / 1e6,
                                   arc=type(t).__name__ != "Track"))
    for v in b.get_vias():
        snap["vias"].append(dict(id=v.id.value, net=v.net.name, x=v.position.x / 1e6, y=v.position.y / 1e6,
                                 d=v.diameter / 1e6, drill=v.drill_diameter / 1e6))
    for s in b.get_shapes():
        if s.layer == BoardLayer.BL_Edge_Cuts and hasattr(s, "start"):
            snap["outline"].append((s.start.x / 1e6, s.start.y / 1e6, s.end.x / 1e6, s.end.y / 1e6))
    json.dump(snap, open(out, "w"))
    print(f"{len(snap['pads'])} pads, {len(snap['tracks'])} tracks, {len(snap['vias'])} vias -> {out}")


# ---------------------------------------------------------------- render
def render(snap, x1, y1, x2, y2, out, layers="FB", nets=None):
    s = json.load(open(snap))
    hl = set(nets.split(",")) if nets else set()
    W = 1400
    sc = W / (x2 - x1)
    H = int((y2 - y1) * sc)
    T = lambda x, y: ((x - x1) * sc, (y - y1) * sc)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">', f'<rect width="{W}" height="{H}" fill="#101010"/>']
    col = {"F": "#c0392b", "B": "#2e86de"}
    for L in ("B", "F"):
        if L not in layers:
            continue
        for t in s["tracks"]:
            if t["layer"] != L:
                continue
            a, b = T(t["x1"], t["y1"]), T(t["x2"], t["y2"])
            c = "#f1c40f" if t["net"] in hl else col[L]
            o.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{c}" stroke-width="{t["w"] * sc:.1f}" stroke-linecap="round" opacity="0.85"/>')
    for p in s["pads"]:
        if not any(l in layers for l in p["layers"]) and p["type"] != 4:
            continue
        c = "#f1c40f" if p["net"] in hl else ("#888" if p["type"] == 4 else "#27ae60")
        if p["shape"] == "circle":
            a = T(p["x"], p["y"])
            o.append(f'<circle cx="{a[0]:.1f}" cy="{a[1]:.1f}" r="{p["w"] / 2 * sc:.1f}" fill="{c}" opacity="0.8"/>')
        else:
            pts = " ".join(f"{T(*q)[0]:.1f},{T(*q)[1]:.1f}" for q in _rect_poly(p))
            o.append(f'<polygon points="{pts}" fill="{c}" opacity="0.8"/>')
        a = T(p["x"], p["y"])
        o.append(f'<text x="{a[0]:.1f}" y="{a[1]:.1f}" font-size="{max(9, 0.55 * sc):.0f}" fill="#fff" text-anchor="middle">{p["ref"]}.{p["num"]}</text>')
        o.append(f'<text x="{a[0]:.1f}" y="{a[1] + 0.6 * sc:.1f}" font-size="{max(8, 0.45 * sc):.0f}" fill="#ddd" text-anchor="middle">{p["net"].lstrip("/")[:10]}</text>')
    for v in s["vias"]:
        a = T(v["x"], v["y"])
        c = "#f1c40f" if v["net"] in hl else "#bbb"
        o.append(f'<circle cx="{a[0]:.1f}" cy="{a[1]:.1f}" r="{v["d"] / 2 * sc:.1f}" fill="none" stroke="{c}" stroke-width="2"/>')
    for e in s["outline"]:
        a, b = T(e[0], e[1]), T(e[2], e[3])
        o.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="#ff0" stroke-width="2"/>')
    # 1 mm grid ticks
    for gx in range(math.ceil(x1), int(x2) + 1):
        a = T(gx, y1)
        o.append(f'<text x="{a[0]:.1f}" y="12" font-size="10" fill="#666">{gx}</text>' if gx % 2 == 0 else "")
    for gy in range(math.ceil(y1), int(y2) + 1):
        a = T(x1, gy)
        o.append(f'<text x="2" y="{a[1]:.1f}" font-size="10" fill="#666">{gy}</text>' if gy % 2 == 0 else "")
    o.append("</svg>")
    svg = out[:-4] + ".svg"
    open(svg, "w").write("\n".join(o))
    subprocess.run(["qlmanage", "-t", "-s", str(W), "-o", os.path.dirname(out) or ".", svg], capture_output=True)
    os.replace(svg + ".png", out)
    print("rendered", out)


# ---------------------------------------------------------------- check
def plan_items(plan):
    segs, vias = [], []
    for t in plan.get("tracks", []):
        for a, b in zip(t["pts"], t["pts"][1:]):
            segs.append(dict(net=t["net"], layer=t["layer"], w=t["w"], x1=a[0], y1=a[1], x2=b[0], y2=b[1]))
    for v in plan.get("vias", []):
        vias.append(dict(net=v["net"], x=v["x"], y=v["y"], d=VIA_D, drill=VIA_DRILL))
    return segs, vias


def check(snap, plan):
    s = json.load(open(snap)) if isinstance(snap, str) else snap
    dele = set(plan.get("delete", []))
    tracks = [t for t in s["tracks"] if t["id"] not in dele and not t["arc"]]
    vias0 = [v for v in s["vias"] if v["id"] not in dele]
    segs, vias = plan_items(plan)
    errs = []
    xs = [c for e in s["outline"] for c in (e[0], e[2])]
    ys = [c for e in s["outline"] for c in (e[1], e[3])]
    bx1, bx2, by1, by2 = min(xs), max(xs), min(ys), max(ys)

    def edge_d(x, y):
        return min(x - bx1, bx2 - x, y - by1, by2 - y)
    for g in segs:
        sg = (g["x1"], g["y1"], g["x2"], g["y2"])
        hw = g["w"] / 2
        for e in (edge_d(g["x1"], g["y1"]), edge_d(g["x2"], g["y2"])):
            if e - hw < EDGE_CLR:
                errs.append(f"edge {g['net']} {sg} {e - hw:.3f}")
        for p in s["pads"]:
            if g["layer"] not in p["layers"] and p["type"] != 4:
                continue
            if p["net"] == g["net"] and p["type"] != 4:
                continue
            d = seg_to_pad(sg, p) - hw
            lim = CLR if p["type"] != 4 else 0.25
            if d < lim - 1e-6:
                errs.append(f"pad {p['ref']}.{p['num']}[{p['net']}] vs {g['net']} {g['layer']} {sg} d={d:.3f}")
        for t in tracks + [dict(x, id=None) for x in segs if x is not g]:
            if t["layer"] != g["layer"] or t["net"] == g["net"]:
                continue
            d = _seg_seg(sg, (t["x1"], t["y1"], t["x2"], t["y2"])) - hw - t["w"] / 2
            if d < CLR - 1e-6:
                errs.append(f"track[{t['net']}] vs {g['net']} {g['layer']} {sg} d={d:.3f}")
        for v in vias0 + vias:
            if v["net"] == g["net"]:
                continue
            d = _seg_pt(v["x"], v["y"], *sg) - hw - v["d"] / 2
            if d < CLR - 1e-6:
                errs.append(f"via[{v['net']}]@({v['x']},{v['y']}) vs {g['net']} {sg} d={d:.3f}")
    for v in vias:
        for p in s["pads"]:
            if p["net"] == v["net"] and p["type"] != 4:
                continue
            d = seg_to_pad((v["x"], v["y"], v["x"], v["y"]), p) - v["d"] / 2
            if d < CLR - 1e-6:
                errs.append(f"via {v['net']}@({v['x']},{v['y']}) vs pad {p['ref']}.{p['num']}[{p['net']}] d={d:.3f}")
        for t in tracks:
            if t["net"] == v["net"]:
                continue
            d = _seg_pt(v["x"], v["y"], t["x1"], t["y1"], t["x2"], t["y2"]) - t["w"] / 2 - v["d"] / 2
            if d < CLR - 1e-6:
                errs.append(f"via {v['net']}@({v['x']},{v['y']}) vs track[{t['net']}] d={d:.3f}")
        for w in vias0 + [x for x in vias if x is not v]:
            hd = math.hypot(w["x"] - v["x"], w["y"] - v["y"]) - (w["drill"] + v["drill"]) / 2
            if w["net"] != v["net"] and math.hypot(w["x"] - v["x"], w["y"] - v["y"]) - (w["d"] + v["d"]) / 2 < CLR:
                errs.append(f"via {v['net']}@({v['x']},{v['y']}) vs via {w['net']}")
            if hd < 0.25:
                errs.append(f"hole-to-hole {v['net']}@({v['x']},{v['y']}) {hd:.3f}")
        if edge_d(v["x"], v["y"]) - v["d"] / 2 < EDGE_CLR:
            errs.append(f"via edge {v['net']}@({v['x']},{v['y']})")
    return errs


def apply(snap, plan, msg):
    errs = check(snap, plan)
    if errs:
        print("\n".join(errs))
        sys.exit("refusing to apply: clearance errors")
    from kipy import KiCad
    from kipy.board_types import Track, Via
    from kipy.geometry import Vector2
    from kipy.proto.common.types import KIID
    b = KiCad().get_board()
    nets = {n.name: n for n in b.get_nets()}
    V = lambda x, y: Vector2.from_xy(round(x * 1e6), round(y * 1e6))
    new = []
    segs, vias = plan_items(plan)
    for g in segs:
        t = Track()
        t.start, t.end = V(g["x1"], g["y1"]), V(g["x2"], g["y2"])
        t.width = round(g["w"] * 1e6)
        t.layer = F_CU if g["layer"] == "F" else B_CU
        t.net = nets[g["net"]]
        new.append(t)
    for v in vias:
        via = Via()
        via.position = V(v["x"], v["y"])
        via.diameter = round(VIA_D * 1e6)
        via.drill_diameter = round(VIA_DRILL * 1e6)
        via.net = nets[v["net"]]
        new.append(via)
    c = b.begin_commit()
    if plan.get("delete"):
        ids = []
        for i in plan["delete"]:
            k = KIID()
            k.value = i
            ids.append(k)
        b.remove_items_by_id(ids)
    if new:
        b.create_items(new)
    b.push_commit(c, msg)
    print(f"applied: deleted {len(plan.get('delete', []))}, created {len(segs)} segments + {len(vias)} vias")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "dump":
        dump(sys.argv[2])
    elif cmd == "render":
        render(sys.argv[2], *map(float, sys.argv[3:7]), sys.argv[7], *(sys.argv[8:10]))
    elif cmd == "check":
        e = check(sys.argv[2], json.load(open(sys.argv[3])))
        print("\n".join(e) if e else "clean")
        print(f"{len(e)} problem(s)")
    elif cmd == "apply":
        apply(sys.argv[2], json.load(open(sys.argv[3])), sys.argv[4])
