import pcbnew, json, sys, math
from pcbnew import VECTOR2I, FromMM
SRC, RJ, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
OX, OY = 100.0, 40.0
b = pcbnew.LoadBoard(SRC)
d = json.load(open(RJ))
P = lambda x, y: VECTOR2I(FromMM(OX + x), FromMM(OY + y))
mm = pcbnew.ToMM
LAY = {0: pcbnew.B_Cu, 1: pcbnew.F_Cu}
gnd = b.FindNet("GND")
for net, l, a, c, w in d["tracks"]:
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(FromMM(w)); t.SetLayer(LAY[l])
    t.SetNet(b.FindNet(net)); b.Add(t)
def add_via(p, net):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(P(*p)); v.SetWidth(FromMM(0.8)); v.SetDrill(FromMM(0.4))
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(net); b.Add(v)
for net, p in d["vias"]:
    add_via(p, b.FindNet(net))

OUTLINE = [(0, 0), (20, 0), (27, 7), (57.3, 7), (78.4, 28.2), (78.4, 118.8), (57.3, 140), (27, 140), (20, 147), (0, 147)]
HOLES = [(45, 25), (45, 122)]
from matplotlib.path import Path
poly = Path(OUTLINE)

def segd(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))

def copper_items():
    items = []
    for t in b.GetTracks():
        if t.GetNetname() == "GND":
            continue
        if t.GetClass() == "PCB_TRACK":
            items.append(("s", (mm(t.GetStart().x) - OX, mm(t.GetStart().y) - OY), (mm(t.GetEnd().x) - OX, mm(t.GetEnd().y) - OY), mm(t.GetWidth()) / 2))
        else:
            items.append(("c", (mm(t.GetPosition().x) - OX, mm(t.GetPosition().y) - OY), None, 0.4))
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() == "GND":
                continue
            bb = p.GetBoundingBox()
            items.append(("c", (mm(p.GetPosition().x) - OX, mm(p.GetPosition().y) - OY), None, max(mm(bb.GetWidth()), mm(bb.GetHeight())) / 2 * 1.42 if p.GetShape() == pcbnew.PAD_SHAPE_RECT else max(mm(bb.GetWidth()), mm(bb.GetHeight())) / 2))
    return items

def edge_dist(p):
    return min(segd(p, OUTLINE[i], OUTLINE[(i + 1) % len(OUTLINE)]) for i in range(len(OUTLINE)))

def clear_spot(p, items, need):
    if not poly.contains_point(p) or edge_dist(p) < 1.2:
        return False
    if min(math.dist(p, h) for h in HOLES) < 4.5 + 0.9:
        return False
    for k, a, c, r in items:
        dd = segd(p, a, c) if k == "s" else math.dist(p, a)
        if dd - r < need:
            return False
    return True

items = copper_items()
gnd_vias = []
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname() == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
            px, py = mm(p.GetPosition().x) - OX, mm(p.GetPosition().y) - OY
            best = None
            for r in (1.5, 1.8, 2.2, 2.6):
                for k in range(16):
                    a = k * math.pi / 8
                    q = (px + r * math.cos(a), py + r * math.sin(a))
                    if clear_spot(q, items, 0.4 + 0.4) and all(math.dist(q, g) > 1.6 for g in gnd_vias):
                        best = q; break
                if best:
                    break
            if best:
                add_via(best, gnd)
                gnd_vias.append(best)
                t = pcbnew.PCB_TRACK(b)
                t.SetStart(P(px, py)); t.SetEnd(P(*best)); t.SetWidth(FromMM(0.5)); t.SetLayer(pcbnew.F_Cu)
                t.SetNet(gnd); b.Add(t)
items = copper_items()
step = 8.0
y = 4.0
while y < 147:
    x = 4.0 + (4.0 if int(y / step) % 2 else 0)
    while x < 78:
        q = (x, y)
        if clear_spot(q, items, 0.4 + 0.4) and all(math.dist(q, g) > 3.0 for g in gnd_vias):
            add_via(q, gnd); gnd_vias.append(q)
        x += step
    y += step

for ly in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b)
    z.SetLayer(ly); z.SetNet(gnd)
    z.SetLocalClearance(FromMM(0.4)); z.SetMinThickness(FromMM(0.3))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(FromMM(0.4)); z.SetThermalReliefSpokeWidth(FromMM(0.5))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ol = z.Outline(); ol.NewOutline()
    for x, y in OUTLINE:
        ol.Append(FromMM(OX + x), FromMM(OY + y))
    b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(OUT, b)
print("tracks", len(d["tracks"]), "signal vias", len(d["vias"]), "gnd vias", len(gnd_vias))
