import pcbnew, math, sys, json, itertools
PCB = sys.argv[1]
OX, OY = 100.0, 40.0
mm = pcbnew.ToMM
b = pcbnew.LoadBoard(PCB)
L = {pcbnew.F_Cu: "F", pcbnew.B_Cu: "B"}
tr = []
for t in b.GetTracks():
    if t.GetClass() == "PCB_TRACK":
        tr.append(dict(net=t.GetNetname(), l=L[t.GetLayer()], a=(mm(t.GetStart().x) - OX, mm(t.GetStart().y) - OY),
                       c=(mm(t.GetEnd().x) - OX, mm(t.GetEnd().y) - OY), w=mm(t.GetWidth())))
vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
pads = []
for fp in b.GetFootprints():
    for p in fp.Pads():
        bb = p.GetBoundingBox()
        pads.append(dict(net=p.GetNetname(), x=mm(p.GetPosition().x) - OX, y=mm(p.GetPosition().y) - OY,
                         r=max(mm(bb.GetWidth()), mm(bb.GetHeight())) / 2, ref=fp.GetReference()))

def sd(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]
    L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))

def segseg(s1, s2):
    return min(sd(s1["a"], s2["a"], s2["c"]), sd(s1["c"], s2["a"], s2["c"]), sd(s2["a"], s1["a"], s1["c"]), sd(s2["c"], s1["a"], s1["c"]))

def samples(s, step=0.25):
    n = max(1, int(math.dist(s["a"], s["c"]) / step))
    return [(s["a"][0] + (s["c"][0] - s["a"][0]) * k / n, s["a"][1] + (s["c"][1] - s["a"][1]) * k / n) for k in range(n + 1)]

close_tt, spots = [], []
for s1, s2 in itertools.combinations(tr, 2):
    if s1["net"] == s2["net"] or s1["l"] != s2["l"]:
        continue
    g = segseg(s1, s2) - s1["w"] / 2 - s2["w"] / 2
    if g < 0.45:
        close_tt.append(g)
        spots.append(((s1["a"][0] + s1["c"][0]) / 2, (s1["a"][1] + s1["c"][1]) / 2))
close_tp = 0
for s in tr:
    for p in pads:
        if p["net"] != s["net"]:
            g = min(math.dist(q, (p["x"], p["y"])) for q in samples(s, 0.5)) - p["r"] - s["w"] / 2
            if g < 0.45:
                close_tp += 1
ANALOG = {"VS1", "VS2", "ADC0", "ADC1"}
FAST = {"SCK", "MOSI", "SCK1", "SCK2", "MOSI1", "MOSI2"}
coup = 0.0
coup_pts = []
for s in tr:
    if s["net"] in ANALOG:
        for q in samples(s):
            if any(o["net"] in FAST and o["l"] == s["l"] and sd(q, o["a"], o["c"]) < 2.0 for o in tr):
                coup += 0.25
                coup_pts.append(q)
def netlen(n):
    return sum(math.dist(s["a"], s["c"]) for s in tr if s["net"] == n)
acute = 0
from collections import defaultdict
ends = defaultdict(list)
for s in tr:
    ends[(s["net"], s["l"], round(s["a"][0], 3), round(s["a"][1], 3))].append((s["c"]))
    ends[(s["net"], s["l"], round(s["c"][0], 3), round(s["c"][1], 3))].append((s["a"]))
acute_pts = []
for k, others in ends.items():
    if len(others) == 2:
        p = (k[2], k[3])
        v1 = (others[0][0] - p[0], others[0][1] - p[1]); v2 = (others[1][0] - p[0], others[1][1] - p[1])
        n1, n2 = math.hypot(*v1), math.hypot(*v2)
        if n1 and n2:
            ang = math.degrees(math.acos(max(-1, min(1, (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)))))
            if ang < 90.5:
                acute += 1; acute_pts.append(p)
lenF = sum(math.dist(s["a"], s["c"]) for s in tr if s["l"] == "F")
lenB = sum(math.dist(s["a"], s["c"]) for s in tr if s["l"] == "B")
board_area = 0
ol = [(0, 0), (20, 0), (27, 7), (57.3, 7), (78.4, 28.2), (78.4, 118.8), (57.3, 140), (27, 140), (20, 147), (0, 147)]
for i in range(len(ol)):
    x1, y1 = ol[i]; x2, y2 = ol[(i + 1) % len(ol)]
    board_area += x1 * y2 - x2 * y1
board_area = abs(board_area) / 2
fill = {}
for z in b.Zones():
    if z.GetIsRuleArea():
        continue
    for ly in (pcbnew.F_Cu, pcbnew.B_Cu):
        if z.IsOnLayer(ly):
            fill[L[ly]] = round(z.GetFilledPolysList(ly).Area() / 1e12 / board_area * 100, 1)
widths = sorted({round(s["w"], 2) for s in tr})
res = dict(tracks=len(tr), vias=len(vias), close_track_pairs=len(close_tt), min_gap=round(min(close_tt), 3) if close_tt else None,
           close_track_pad=close_tp, analog_near_spi_mm=round(coup, 1), sck_len=round(netlen("SCK") or netlen("SCK1"), 1),
           mosi_len=round(netlen("MOSI") or netlen("MOSI1"), 1), acute_corners=acute, len_F=round(lenF), len_B=round(lenB),
           gnd_fill_pct=fill, widths=widths)
print(json.dumps(res, indent=1))
json.dump(dict(res=res, spots=spots, coup=coup_pts, acute=acute_pts), open(sys.argv[2], "w"))
