"""Reroute the BMP280 I2C lines as their own branch: J5 -> ESP pin, joining the
ADS1115 branch only at the ESP pad. Other copper is kept and treated as obstacles.
usage: python3 route_bmp.py in.kicad_pcb out.kicad_pcb"""
import pcbnew, numpy as np, heapq, math, sys
from matplotlib.path import Path
from pcbnew import VECTOR2I, FromMM
SRC, OUT = sys.argv[1], sys.argv[2]  # OUT = plan json
OX, OY = 100.0, 40.0
G = 0.25; X0, Y0 = -1.0, -1.0
NX, NY = int(82 / G), int(150 / G); N = NX * NY
TW, CL, EDGE, VIA, MARG, NEAR, BCOST, VIACOST = 0.4, 0.4, 0.6, 0.8, 0.04, 0.9, 3.0, 40
OUTLINE = [(0, 0), (20, 0), (27, 7), (57.3, 7), (78.4, 28.2), (78.4, 118.8), (57.3, 140), (27, 140), (20, 147), (0, 147)]
HOLES = [(45, 25), (45, 122)]; HOLE_R = 4.5
xs = X0 + np.arange(NX) * G; ys = Y0 + np.arange(NY) * G
GX, GY = np.meshgrid(xs, ys)
inside = Path(OUTLINE).contains_points(np.stack([GX.ravel(), GY.ravel()], 1)).reshape(NY, NX)
def segdist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    t = np.clip(((px - ax) * dx + (py - ay) * dy) / L2, 0, 1) if L2 > 0 else 0
    return np.hypot(px - (ax + t * dx), py - (ay + t * dy))
edged = np.full((NY, NX), 1e9)
for i in range(len(OUTLINE)):
    edged = np.minimum(edged, segdist(GX, GY, *OUTLINE[i], *OUTLINE[(i + 1) % len(OUTLINE)]))
holed = np.min([np.hypot(GX - hx, GY - hy) for hx, hy in HOLES], axis=0)
staticT = inside & (edged >= EDGE + TW / 2 + MARG) & (holed >= HOLE_R + TW / 2 + MARG)
staticV = inside & (edged >= EDGE + VIA / 2 + MARG) & (holed >= HOLE_R + VIA / 2 + MARG)

b = pcbnew.LoadBoard(SRC); mm = pcbnew.ToMM
def P(v): return (mm(v.x) - OX, mm(v.y) - OY)
LAYER = {pcbnew.B_Cu: 0, pcbnew.F_Cu: 1}

# ---- which existing I2C copper belongs only to the BMP branch? -------------
def onseg(p, a, c, tol=0.05):
    dx, dy = c[0] - a[0], c[1] - a[1]; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy)) < tol
def graph(net):
    nodes = {f.GetReference() + "." + p.GetNumber(): ('pad', p) for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == net}
    for i, t in enumerate([t for t in b.GetTracks() if t.GetNetname() == net]):
        nodes[f"t{i}"] = ('trk', t)
    def pts(k):
        kd, o = nodes[k]
        if kd == 'pad': return []
        return [P(o.GetPosition())] if o.GetClass() == "PCB_VIA" else [P(o.GetStart()), P(o.GetEnd())]
    def touch(k, q):
        kd, o = nodes[k]
        if kd == 'pad': return o.HitTest(VECTOR2I(FromMM(q[0] + OX), FromMM(q[1] + OY)))
        if o.GetClass() == "PCB_VIA": return math.dist(q, P(o.GetPosition())) < 0.05
        return onseg(q, P(o.GetStart()), P(o.GetEnd()))
    def same(a, c):
        (ka, oa), (kc, oc) = nodes[a], nodes[c]
        if 'pad' in (ka, kc) or "PCB_VIA" in (oa.GetClass(), oc.GetClass()): return True
        return oa.GetLayer() == oc.GetLayer()
    adj = {k: set() for k in nodes}
    for a in nodes:
        for q in pts(a):
            for c in nodes:
                if c != a and same(a, c) and touch(c, q): adj[a].add(c); adj[c].add(a)
    return nodes, adj
def bfs_path(adj, s, t, banned):
    par = {s: None}; q = [s]
    while q:
        x = q.pop(0)
        if x == t:
            out = []
            while x: out.append(x); x = par[x]
            return out
        for y in adj[x]:
            if y not in par and y not in banned: par[y] = x; q.append(y)
    return None

LINES = [("I2C_SCL", "J5.3", "J1.2", "U1.3"), ("I2C_SDA", "J5.4", "J1.5", "U1.4")]
import json
LINES = [("I2C_SCL", "J5.3", "J1.2", "U1.3"), ("I2C_SDA", "J5.4", "J1.5", "U1.4")]
drop = set()
for net, bmp, esp, ads in LINES:
    nodes, adj = graph(net)
    keep = bfs_path(adj, ads, esp, {bmp})
    assert keep, f"ADS->ESP path for {net} goes through the BMP pad"
    drop |= {o.m_Uuid.AsString() for k, (kd, o) in nodes.items() if kd == 'trk' and k not in keep}
# stub trimming on plain data (segments that used to continue into the BMP branch)
edits = {}
for net, *_ in LINES:
    segs = {t.m_Uuid.AsString(): [t.GetLayer(), P(t.GetStart()), P(t.GetEnd())]
            for t in b.GetTracks() if t.GetNetname() == net and t.GetClass() == "PCB_TRACK" and t.m_Uuid.AsString() not in drop}
    vias = [P(t.GetPosition()) for t in b.GetTracks() if t.GetNetname() == net and t.GetClass() == "PCB_VIA" and t.m_Uuid.AsString() not in drop]
    pads_ = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == net]
    def inpad(q): return any(p.HitTest(VECTOR2I(FromMM(q[0] + OX), FromMM(q[1] + OY))) for p in pads_)
    while True:
        changed = False
        for u, (ly, a, c) in list(segs.items()):
            conn = [q for q in vias if onseg(q, a, c)]
            for u2, (ly2, a2, c2) in segs.items():
                if u2 != u and ly2 == ly:
                    conn += [q for q in (a2, c2) if onseg(q, a, c)]
                    conn += [q for q in (a, c) if onseg(q, a2, c2)]
            conn += [q for q in (a, c) if inpad(q)]
            dang = [e for e in (a, c) if not any(math.dist(e, q) < 0.05 for q in conn)]
            if not dang: continue
            if len(dang) == 2:
                del segs[u]; drop.add(u); edits.pop(u, None); changed = True; break
            e = dang[0]; other = c if e == a else a
            q = min(conn, key=lambda q: math.dist(q, e))
            if math.dist(q, other) < 0.05:
                del segs[u]; drop.add(u); edits.pop(u, None)
            else:
                segs[u] = [ly, q, other]; edits[u] = [q[0] + OX, q[1] + OY, other[0] + OX, other[1] + OY]
            changed = True; break
        if not changed: break
json.dump(dict(drop=sorted(drop), edits=edits), open(OUT, "w"))
print("plan: remove", len(drop), "BMP-only items, trim", len(edits), "stub(s)")
