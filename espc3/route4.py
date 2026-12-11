import pcbnew, numpy as np, heapq, math, random, sys, json
from matplotlib.path import Path

SRC, OUT = sys.argv[1], sys.argv[2]
TRIES = int(sys.argv[3]) if len(sys.argv) > 3 else 4
OX, OY = 100.0, 40.0
G = 0.254
X0, Y0 = 0.0, 0.0
NX, NY = int(80 / G), int(149 / G)
N = NX * NY
TW, CL, EDGE, VIA = 0.25, 0.2, 0.5, 0.8
WIDE = {}
NEAR = 0.3
BCOST = 3.0
MARG = 0.02
VIACOST = 40
import os
SINGLE = True
TORDER = {'+3V3': ['J1','J3','C4','C3','J4','C6','C5','U1','J5'],
          'GND': ['J1','J3','C4','C3','J4','C6','C5','U1','J5','R2','C1','R4','C2']}

OUTLINE = [(0, 0), (20, 0), (27, 7), (57.3, 7), (78.4, 28.2), (78.4, 118.8),
           (57.3, 140), (27, 140), (20, 147), (0, 147)]
HOLES = [(45, 25), (45, 122)]
HOLE_R = 4.5

xs = X0 + np.arange(NX) * G
ys = Y0 + np.arange(NY) * G
GX, GY = np.meshgrid(xs, ys)
inside = Path(OUTLINE).contains_points(np.stack([GX.ravel(), GY.ravel()], 1)).reshape(NY, NX)

def segdist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = np.clip(((px - ax) * dx + (py - ay) * dy) / L2, 0, 1) if L2 > 0 else 0
    return np.hypot(px - (ax + t * dx), py - (ay + t * dy))

edged = np.full((NY, NX), 1e9)
for i in range(len(OUTLINE)):
    edged = np.minimum(edged, segdist(GX, GY, *OUTLINE[i], *OUTLINE[(i + 1) % len(OUTLINE)]))
holed = np.min([np.hypot(GX - hx, GY - hy) for hx, hy in HOLES], axis=0)
staticT = inside & (edged >= EDGE + TW / 2 + MARG) & (holed >= HOLE_R + TW / 2 + MARG)
staticV = inside & (edged >= EDGE + VIA / 2 + MARG) & (holed >= HOLE_R + VIA / 2 + MARG)

board = pcbnew.LoadBoard(SRC)
netnames = sorted({p.GetNetname() for fp in board.GetFootprints() for p in fp.Pads() if p.GetNetname()})
NB = {n: i for i, n in enumerate(netnames)}
NONET = 62
mm = pcbnew.ToMM
pads = []
for fp in board.GetFootprints():
    for p in fp.Pads():
        bb = p.GetBoundingBox()
        lys = (1,) if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD else (0, 1)
        pads.append(dict(ref=fp.GetReference(), net=p.GetNetname(), lys=lys,
                         x=mm(p.GetPosition().x) - OX, y=mm(p.GetPosition().y) - OY,
                         hx=mm(bb.GetWidth()) / 2, hy=mm(bb.GetHeight()) / 2,
                         rnd=p.GetShape() in (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL)))

def pad_dist(pd, X, Y):
    if pd['rnd'] and abs(pd['hx'] - pd['hy']) < 1e-3:
        return np.hypot(X - pd['x'], Y - pd['y']) - pd['hx']
    return np.hypot(np.maximum(np.abs(X - pd['x']) - pd['hx'], 0), np.maximum(np.abs(Y - pd['y']) - pd['hy'], 0))

def win(x1, y1, x2, y2):
    return (max(int((y1 - Y0) / G) - 1, 0), min(int((y2 - Y0) / G) + 2, NY),
            max(int((x1 - X0) / G) - 1, 0), min(int((x2 - X0) / G) + 2, NX))

def mark(M, layers, dfun, bbox, half, bit):
    radii = {'T': half + CL + TW / 2 + MARG, 'W': half + CL + 0.8 / 2 + MARG,
             'V': half + CL + 0.1 + VIA / 2 + MARG, 'N': half + CL + TW / 2 + NEAR}
    R = max(radii.values())
    j1, j2, i1, i2 = win(bbox[0] - R, bbox[1] - R, bbox[2] + R, bbox[3] + R)
    d = dfun(GX[j1:j2, i1:i2], GY[j1:j2, i1:i2])
    v = np.int64(1) << bit
    for l in layers:
        for k, rr in radii.items():
            M[k][l][j1:j2, i1:i2] |= np.where(d < rr, v, 0)

def mark_pad(M, pd, bit):
    h = max(pd['hx'], pd['hy'])
    mark(M, pd.get('lys', (0, 1)), lambda X, Y: pad_dist(pd, X, Y), (pd['x'] - h, pd['y'] - h, pd['x'] + h, pd['y'] + h), 0, bit)

def mark_seg(M, l, a, b, bit, w):
    mark(M, (l,), lambda X, Y: segdist(X, Y, a[0], a[1], b[0], b[1]),
         (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])), w / 2, bit)

def mark_via(M, p, bit):
    mark(M, (0, 1), lambda X, Y: np.hypot(X - p[0], Y - p[1]) - VIA / 2, (p[0], p[1], p[0], p[1]), 0, bit)

def cell(x, y):
    return int(round((y - Y0) / G)) * NX + int(round((x - X0) / G))

def cxy(c):
    c %= N
    return X0 + (c % NX) * G, Y0 + (c // NX) * G

DIRS = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
        (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]

def astar(sources, targets, fT, fV, fN):
    tx = [((t % N) % NX, (t % N) // NX) for t in targets]
    tset = set(targets)
    def h(c):
        c %= N
        i, j = c % NX, c // NX
        return min(max(abs(i - a), abs(j - b)) + 0.4142 * min(abs(i - a), abs(j - b)) for a, b in tx)
    g, par, pdir, hp, closed = {}, {}, {}, [], set()
    for s in sources:
        g[s] = 0.0; par[s] = None; pdir[s] = -1
        heapq.heappush(hp, (h(s), 0.0, s))
    while hp:
        f, gc, c = heapq.heappop(hp)
        if c in closed:
            continue
        closed.add(c)
        if c in tset:
            path = []
            while c is not None:
                path.append(c); c = par[c]
            return path[::-1]
        l, cc = divmod(c, N)
        i, j = cc % NX, cc // NX
        ft = fT[l]
        fn = fN[l]
        lm = BCOST if l == 0 else 1.0
        d0 = pdir[c]
        for k, (dx, dy, w) in enumerate(DIRS):
            ni, nj = i + dx, j + dy
            if ni < 0 or nj < 0 or ni >= NX or nj >= NY:
                continue
            nc = nj * NX + ni
            if not ft[nc]:
                continue
            if dx and dy and not (ft[j * NX + ni] and ft[nj * NX + i]):
                continue
            n = l * N + nc
            if n in closed:
                continue
            ng = gc + w * lm + (0.5 if d0 >= 0 and d0 != k else 0) + (0 if fn[nc] else 1.6 * w)
            if ng < g.get(n, 1e18):
                g[n] = ng; par[n] = c; pdir[n] = k
                heapq.heappush(hp, (ng + h(n), ng, n))
        if fV[0][cc] and fV[1][cc]:
            n = (1 - l) * N + cc
            if n not in closed:
                ng = gc + VIACOST
                if ng < g.get(n, 1e18):
                    g[n] = ng; par[n] = c; pdir[n] = -1
                    heapq.heappush(hp, (ng + h(n), ng, n))
    return None

def route_all(order):
    M = {k: [np.zeros((NY, NX), np.int64) for _ in range(2)] for k in 'TWVN'}
    for pd in pads:
        mark_pad(M, pd, NB[pd['net']] if pd['net'] else NONET)
    tracks, vias, fails = [], [], []
    for net in order:
        bit = NB[net]
        m = ~(np.int64(1) << bit)
        key = 'W' if net in WIDE else 'T'
        wnet = WIDE.get(net, TW)
        fT = [(((M[key][l] & m) == 0) & staticT).ravel().tobytes() for l in range(2)]
        fV = [(((M['V'][l] & m) == 0) & staticV).ravel().tobytes() for l in range(2)]
        fN = [((M['N'][l] & m) == 0).ravel().tobytes() for l in range(2)]
        if SINGLE:
            fT[1] = bytes(N); fV = [bytes(N), bytes(N)]
        terms = sorted([pd for pd in pads if pd['net'] == net], key=lambda p: (p['x'], p['y']))
        pri = TORDER.get(net)
        if pri:
            terms.sort(key=lambda p: pri.index(p['ref']) if p['ref'] in pri else len(pri))
        c0 = cell(terms[0]['x'], terms[0]['y'])
        tree = {l * N + c0 for l in terms[0]['lys']}
        left = {}
        seq = []
        for t in terms[1:]:
            c = cell(t['x'], t['y'])
            keys = []
            for l in t['lys']:
                left[l * N + c] = t
                keys.append(l * N + c)
            seq.append(keys)
        newsegs, newvias = [], []
        while left:
            if pri:
                tk = next(k for k in seq if any(x in left for x in k))
                tk = [x for x in tk if x in left]
            else:
                tk = list(left.keys())
            path = astar(list(tree), tk, fT, fV, fN)
            if path is None:
                fails.append(net); break
            run = [path[0]]
            for a, b in zip(path, path[1:]):
                if a // N != b // N:
                    if len(run) > 1:
                        newsegs.append((a // N, run))
                    newvias.append(cxy(a))
                    run = [b]
                else:
                    run.append(b)
            if len(run) > 1:
                newsegs.append((run[0] // N, run))
            tree.update(path)
            end = path[-1] % N
            tref = left[path[-1]]
            tree.update({l * N + end for l in tref['lys']})
            for l in (0, 1):
                left.pop(l * N + end, None)
        for l, run in newsegs:
            p = [cxy(c) for c in run]
            simp = [p[0]]
            for k in range(1, len(p) - 1):
                a, b, c = simp[-1], p[k], p[k + 1]
                if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-9:
                    simp.append(b)
            simp.append(p[-1])
            for a, b in zip(simp, simp[1:]):
                tracks.append((net, l, a, b, wnet))
                mark_seg(M, l, a, b, bit, wnet)
        for v in newvias:
            vias.append((net, v))
            mark_via(M, v, bit)
    L = sum(math.dist(a, b) * (3 if l == 0 else 1) for _, l, a, b, _w in tracks)
    return tracks, vias, fails, L

base = ["CS1", "CS2", "TFT_DC", "TFT_RST", "MOSI", "SCK", "+3V3", "GND", "I2C_SCL", "I2C_SDA",
        "BAT1_RAW", "BAT2_RAW", "VS1", "VS2", "ADC0", "ADC1"]
base = list(dict.fromkeys(base))
base = [n for n in base if n in NB] + [n for n in netnames if n not in base]
best = None
rng = random.Random(3)
for start in range(TRIES):
    order = base[:] if start == 0 else rng.sample(base, len(base))
    for it in range(4):
        tr, vi, fl, L = route_all(order)
        score = (len(fl), L + 40 * len(vi))
        print(start, it, "fails", fl, "vias", len(vi), "len", round(L), flush=True)
        if best is None or score < best[0]:
            best = (score, tr, vi, order)
        if not fl:
            break
        order = fl + [n for n in order if n not in fl]

score, tracks, vias, order = best
json.dump(dict(score=score, order=order, tracks=tracks, vias=vias), open(OUT, "w"))
print("best", score)
