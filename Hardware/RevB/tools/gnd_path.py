#!/usr/bin/env python3
"""Shortest GND copper path on one layer between two pads (read-only, live board over IPC).

  gnd_path.py LAYER A B [X1 Y1 X2 Y2] [--png OUT.png]     (A/B = REF.PAD or @x,y)

LAYER: F or B. Copper = filled GND zone polygons + GND tracks + GND pads on that layer,
rasterised at 0.05 mm; 8-connected Dijkstra from the first pad to the second.
Reports path length (mm) or 'no copper path'. Run with the MCP venv python (kipy).
"""
import heapq
import math
import sys

import kipy
from kipy.util.units import to_mm

RES = 0.05
LAYER = {"F": 3, "B": 34}


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    png = sys.argv[sys.argv.index("--png") + 1] if "--png" in sys.argv else None
    if png:
        a = [x for x in a if x != png]
    lay, s_ref, t_ref = LAYER[a[0]], a[1], a[2]
    x1, y1, x2, y2 = map(float, a[3:7]) if len(a) >= 7 else (126.5, 79.0, 188.5, 127.0)
    W, H = int((x2 - x1) / RES) + 1, int((y2 - y1) / RES) + 1
    grid = bytearray(W * H)
    b = kipy.KiCad().get_board()

    def fill_poly(pts, val):
        n = len(pts)
        for j in range(H):
            y = y1 + (j + 0.5) * RES
            xs = []
            for i in range(n):
                (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
                if (ay <= y < by) or (by <= y < ay):
                    xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                i0 = max(0, int(math.ceil((xs[k] - x1) / RES - 0.5)))
                i1 = min(W - 1, int(math.floor((xs[k + 1] - x1) / RES - 0.5)))
                for i in range(i0, i1 + 1):
                    grid[j * W + i] = val

    def pts_of(chain):
        return [(to_mm(n.point.x), to_mm(n.point.y)) for n in chain.nodes if n.has_point]

    for z in b.get_zones():
        if z.net.name != "GND":
            continue
        for pwh in z.filled_polygons.get(lay, []):
            fill_poly(pts_of(pwh.outline), 1)
            for h in pwh.holes:
                fill_poly(pts_of(h), 0)

    def disk_line(ax, ay, bx, by, r):
        L = math.hypot(bx - ax, by - ay)
        steps = max(1, int(L / (RES / 2)))
        rr = int(r / RES) + 1
        for s in range(steps + 1):
            cx, cy = ax + (bx - ax) * s / steps, ay + (by - ay) * s / steps
            ci, cj = int((cx - x1) / RES), int((cy - y1) / RES)
            for dj in range(-rr, rr + 1):
                for di in range(-rr, rr + 1):
                    i, j = ci + di, cj + dj
                    if 0 <= i < W and 0 <= j < H and math.hypot(x1 + (i + .5) * RES - cx, y1 + (j + .5) * RES - cy) <= r:
                        grid[j * W + i] = 1

    for t in b.get_tracks():
        if t.net.name == "GND" and t.layer == lay:
            disk_line(to_mm(t.start.x), to_mm(t.start.y), to_mm(t.end.x), to_mm(t.end.y), to_mm(t.width) / 2)
    for v in b.get_vias():
        if v.net.name == "GND":
            vx, vy = to_mm(v.position.x), to_mm(v.position.y)
            disk_line(vx, vy, vx, vy, 0.3)

    pads = {}
    for f in b.get_footprints():
        ref = f.reference_field.text.value
        for p in f.definition.pads:
            pads[f"{ref}.{p.number}"] = p
            if p.net.name != "GND":
                continue
            cl = [c for c in p.padstack.copper_layers if c.layer == lay] or (
                p.padstack.copper_layers if len(p.padstack.copper_layers) == 1 and p.padstack.copper_layers[0].layer in (lay, 0) else [])
            if not cl and p.padstack.layers and lay not in p.padstack.layers:
                continue
            c = (cl or p.padstack.copper_layers)[0]
            w, h = to_mm(c.size.x), to_mm(c.size.y)
            ang = math.radians(p.padstack.angle.degrees if hasattr(p.padstack, "angle") else 0) + math.radians(f.orientation.degrees)
            px, py = to_mm(p.position.x), to_mm(p.position.y)
            ca, sa = math.cos(ang), math.sin(ang)
            corners = [(px + dx * ca + dy * sa, py - dx * sa + dy * ca) for dx, dy in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2))]
            fill_poly(corners, 1)

    def cell(ref):
        if ref.startswith("@"):
            x, y = map(float, ref[1:].split(","))
            return int((x - x1) / RES), int((y - y1) / RES)
        p = pads[ref]
        return int((to_mm(p.position.x) - x1) / RES), int((to_mm(p.position.y) - y1) / RES)

    (si, sj), (ti, tj) = cell(s_ref), cell(t_ref)
    for nm, (i, j) in ((s_ref, (si, sj)), (t_ref, (ti, tj))):
        if not grid[j * W + i]:
            print(f"{nm}: pad centre not on GND copper of this layer"); return
    dist = {(si, sj): 0.0}
    prev = {}
    pq = [(0.0, si, sj)]
    D = math.sqrt(2) * RES
    while pq:
        d, i, j = heapq.heappop(pq)
        if (i, j) == (ti, tj):
            break
        if d > dist[(i, j)]:
            continue
        for di, dj, c in ((1, 0, RES), (-1, 0, RES), (0, 1, RES), (0, -1, RES), (1, 1, D), (1, -1, D), (-1, 1, D), (-1, -1, D)):
            ni, nj = i + di, j + dj
            if 0 <= ni < W and 0 <= nj < H and grid[nj * W + ni]:
                nd = d + c
                if nd < dist.get((ni, nj), 1e9):
                    dist[(ni, nj)] = nd; prev[(ni, nj)] = (i, j)
                    heapq.heappush(pq, (nd, ni, nj))
    straight = math.hypot((ti - si) * RES, (tj - sj) * RES)
    if (ti, tj) not in dist:
        print(f"{a[0]}.Cu: NO copper path {s_ref} -> {t_ref} (straight {straight:.2f} mm)")
        path = []
    else:
        print(f"{a[0]}.Cu: path {s_ref} -> {t_ref} = {dist[(ti, tj)]:.2f} mm (straight {straight:.2f} mm; 8-connected grid, ≤ +8 %)")
        path, c = [], (ti, tj)
        while c in prev:
            path.append(c); c = prev[c]
    if png:
        import struct, zlib
        sc = 4
        rows = []
        pset = set(path)
        for j in range(H):
            r = bytearray()
            for i in range(W):
                col = (220, 40, 40) if (i, j) in pset else ((60, 120, 200) if grid[j * W + i] else (245, 245, 245))
                r += bytes(col) * sc
            for _ in range(sc):
                rows.append(b"\x00" + bytes(r))
        raw = b"".join(rows)
        def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
        open(png, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W * sc, H * sc, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
        print("png", png)


main()
