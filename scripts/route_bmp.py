"""Reroute the BMP280 I2C lines as their own branch: J5 -> ESP pin, joining the
ADS1115 branch only at the ESP pad. Other copper is kept and treated as obstacles.
usage: python3 route_bmp.py in.kicad_pcb out.kicad_pcb"""
import pcbnew, numpy as np, heapq, math, sys
from matplotlib.path import Path
from pcbnew import VECTOR2I, FromMM
SRC, OUT = sys.argv[1], sys.argv[2]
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

LINES = [("I2C_SCL", "J5.3", "J1.2", "U1.3"), ("I2C_SDA", "J5.4", "J1.5", "U1.4")]
# ---- obstacle map ----------------------------------------------------------
netnames = sorted({p.GetNetname() for f in b.GetFootprints() for p in f.Pads() if p.GetNetname()} |
                  {t.GetNetname() for t in b.GetTracks()})
NB = {n: i for i, n in enumerate(netnames)}
nxt = len(NB)
OWN = {}; SH = {}
for net, bmp, esp, ads in LINES:
    OWN[net] = nxt; SH[net] = nxt + 1; nxt += 2
NONET = 62
pads = []
padbit = {}
for net, bmp, esp, ads in LINES:
    padbit[bmp] = OWN[net]; padbit[esp] = SH[net]
for f in b.GetFootprints():
    for p in f.Pads():
        name = f.GetReference() + "." + p.GetNumber()
        bb = p.GetBoundingBox()
        lys = (1,) if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD else (0, 1)
        bit = padbit.get(name, NB[p.GetNetname()] if p.GetNetname() else NONET)
        pads.append(dict(name=name, bit=bit, lys=lys, x=mm(p.GetPosition().x) - OX, y=mm(p.GetPosition().y) - OY,
                         hx=mm(bb.GetWidth()) / 2, hy=mm(bb.GetHeight()) / 2,
                         rnd=p.GetShape() in (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL)))
def pad_dist(pd, X, Y):
    if pd['rnd'] and abs(pd['hx'] - pd['hy']) < 1e-3:
        return np.hypot(X - pd['x'], Y - pd['y']) - pd['hx']
    return np.hypot(np.maximum(np.abs(X - pd['x']) - pd['hx'], 0), np.maximum(np.abs(Y - pd['y']) - pd['hy'], 0))
def win(x1, y1, x2, y2):
    return (max(int((y1 - Y0) / G) - 1, 0), min(int((y2 - Y0) / G) + 2, NY), max(int((x1 - X0) / G) - 1, 0), min(int((x2 - X0) / G) + 2, NX))
M = {k: [np.zeros((NY, NX), np.int64) for _ in range(2)] for k in 'TVN'}
def mark(layers, dfun, bbox, half, bit):
    radii = {'T': half + CL + TW / 2 + MARG, 'V': half + CL + 0.1 + VIA / 2 + MARG, 'N': half + CL + TW / 2 + NEAR}
    R = max(radii.values())
    j1, j2, i1, i2 = win(bbox[0] - R, bbox[1] - R, bbox[2] + R, bbox[3] + R)
    d = dfun(GX[j1:j2, i1:i2], GY[j1:j2, i1:i2]); v = np.int64(1) << bit
    for l in layers:
        for k, rr in radii.items():
            M[k][l][j1:j2, i1:i2] |= np.where(d < rr, v, 0)
for pd in pads:
    h = max(pd['hx'], pd['hy'])
    mark(pd['lys'], lambda X, Y, pd=pd: pad_dist(pd, X, Y), (pd['x'] - h, pd['y'] - h, pd['x'] + h, pd['y'] + h), 0, pd['bit'])
def mark_seg(l, a, c, bit, w):
    mark((l,), lambda X, Y: segdist(X, Y, a[0], a[1], c[0], c[1]), (min(a[0], c[0]), min(a[1], c[1]), max(a[0], c[0]), max(a[1], c[1])), w / 2, bit)
for t in b.GetTracks():
    bit = NB[t.GetNetname()] if t.GetNetname() else NONET
    if t.GetClass() == "PCB_VIA":
        p = P(t.GetPosition()); r = mm(t.GetWidth()) / 2
        mark((0, 1), lambda X, Y, p=p, r=r: np.hypot(X - p[0], Y - p[1]) - r, (p[0], p[1], p[0], p[1]), 0, bit)
    else:
        mark_seg(LAYER[t.GetLayer()], P(t.GetStart()), P(t.GetEnd()), bit, mm(t.GetWidth()))

# ---- A* (same cost model as route3.py) -------------------------------------
DIRS = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]
def cell(x, y): return int(round((y - Y0) / G)) * NX + int(round((x - X0) / G))
def cxy(c):
    c %= N; return X0 + (c % NX) * G, Y0 + (c // NX) * G
def astar(sources, targets, fT, fV, fN):
    tx = [((t % N) % NX, (t % N) // NX) for t in targets]; tset = set(targets)
    def h(c):
        c %= N; i, j = c % NX, c // NX
        return min(max(abs(i - a), abs(j - q)) + 0.4142 * min(abs(i - a), abs(j - q)) for a, q in tx)
    g, par, pdir, hp, closed = {}, {}, {}, [], set()
    for s in sources:
        g[s] = 0.0; par[s] = None; pdir[s] = -1; heapq.heappush(hp, (h(s), 0.0, s))
    while hp:
        f, gc, c = heapq.heappop(hp)
        if c in closed: continue
        closed.add(c)
        if c in tset:
            path = []
            while c is not None: path.append(c); c = par[c]
            return path[::-1]
        l, cc = divmod(c, N); i, j = cc % NX, cc // NX
        ft, fn = fT[l], fN[l]; lm = BCOST if l == 0 else 1.0; d0 = pdir[c]
        for k, (dx, dy, w) in enumerate(DIRS):
            ni, nj = i + dx, j + dy
            if ni < 0 or nj < 0 or ni >= NX or nj >= NY: continue
            nc = nj * NX + ni
            if not ft[nc]: continue
            if dx and dy and not (ft[j * NX + ni] and ft[nj * NX + i]): continue
            n = l * N + nc
            if n in closed: continue
            ng = gc + w * lm + (0.5 if d0 >= 0 and d0 != k else 0) + (0 if fn[nc] else 1.6 * w)
            if ng < g.get(n, 1e18):
                g[n] = ng; par[n] = c; pdir[n] = k; heapq.heappush(hp, (ng + h(n), ng, n))
        if fV[0][cc] and fV[1][cc]:
            n = (1 - l) * N + cc
            if n not in closed and gc + VIACOST < g.get(n, 1e18):
                g[n] = gc + VIACOST; par[n] = c; pdir[n] = -1; heapq.heappush(hp, (g[n] + h(n), g[n], n))
    return None

import copy
M0 = {k: [a.copy() for a in v] for k, v in M.items()}
def attempt(lines, bc, vc):
    global M, BCOST, VIACOST
    M = {k: [a.copy() for a in v] for k, v in M0.items()}; BCOST, VIACOST = bc, vc
    new_tracks, new_vias, total = [], [], 0.0
    for net, bmp, esp, ads in lines:
        own, sh, partner = OWN[net], SH[net], NB[net]
        pe = next(p for p in pads if p['name'] == esp); pb = next(p for p in pads if p['name'] == bmp)
        inpad = pad_dist(pe, GX, GY) <= 0
        ign = ~((np.int64(1) << own) | (np.int64(1) << sh))
        ign2 = ign & ~(np.int64(1) << partner)
        fT = [((((M['T'][l] & ign) == 0) | (inpad & ((M['T'][l] & ign2) == 0))) & staticT).ravel().tobytes() for l in range(2)]
        fV = [((((M['V'][l] & ign) == 0)) & staticV).ravel().tobytes() for l in range(2)]
        fN = [((M['N'][l] & ign) == 0).ravel().tobytes() for l in range(2)]
        path = astar([l * N + cell(pb['x'], pb['y']) for l in pb['lys']], [l * N + cell(pe['x'], pe['y']) for l in pe['lys']], fT, fV, fN)
        if not path: return None
        runs, run = [], [path[0]]
        for a, c in zip(path, path[1:]):
            if a // N != c // N:
                if len(run) > 1: runs.append((a // N, run))
                new_vias.append((net, cxy(a))); run = [c]
            else: run.append(c)
        if len(run) > 1: runs.append((run[0] // N, run))
        for l, run in runs:
            p = [cxy(c) for c in run]; simp = [p[0]]
            for k in range(1, len(p) - 1):
                a, q, c = simp[-1], p[k], p[k + 1]
                if abs((q[0] - a[0]) * (c[1] - q[1]) - (q[1] - a[1]) * (c[0] - q[0])) > 1e-9: simp.append(q)
            simp.append(p[-1])
            for a, c in zip(simp, simp[1:]):
                new_tracks.append((net, l, a, c)); mark_seg(l, a, c, own, TW); total += math.dist(a, c)
    return total + 8 * len(new_vias), total, new_tracks, new_vias
best = None
for lines in (LINES, LINES[::-1]):
    for bc in (3.0, 1.5, 1.0):
        for vc in (40, 15):
            r = attempt(lines, bc, vc)
            if r:
                print("order", [l[0] for l in lines], "bcost", bc, "viacost", vc, "-> length %.1f mm, vias %d" % (r[1], len(r[3])))
                if best is None or r[0] < best[0]: best = r
score, total, new_tracks, new_vias = best
for net, *_ in LINES:
    L = sum(math.dist(a, c) for n, l, a, c in new_tracks if n == net)
    print(net, "BMP branch: length %.1f mm, vias %d" % (L, sum(1 for n, _ in new_vias if n == net)))
INV = {0: pcbnew.B_Cu, 1: pcbnew.F_Cu}
for net, l, a, c in new_tracks:
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(VECTOR2I(FromMM(a[0] + OX), FromMM(a[1] + OY))); t.SetEnd(VECTOR2I(FromMM(c[0] + OX), FromMM(c[1] + OY)))
    t.SetWidth(FromMM(TW)); t.SetLayer(INV[l]); t.SetNet(b.FindNet(net)); b.Add(t)
for net, p in new_vias:
    v = pcbnew.PCB_VIA(b); v.SetPosition(VECTOR2I(FromMM(p[0] + OX), FromMM(p[1] + OY)))
    v.SetWidth(FromMM(VIA)); v.SetDrill(FromMM(0.4)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(b.FindNet(net)); b.Add(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(OUT, b)
print("saved", OUT)
