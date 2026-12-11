import pcbnew, json, sys
from pcbnew import VECTOR2I, FromMM
SRC, RJ, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
OX, OY = 100.0, 40.0
b = pcbnew.LoadBoard(SRC); d = json.load(open(RJ))
P = lambda x, y: VECTOR2I(FromMM(OX + x), FromMM(OY + y))
for net, l, a, c, w in d["tracks"]:
    t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(FromMM(w))
    t.SetLayer(pcbnew.B_Cu); t.SetNet(b.FindNet(net)); b.Add(t)
assert not d["vias"]
OUTLINE = [(0, 0), (20, 0), (27, 7), (57.3, 7), (78.4, 28.2), (78.4, 118.8), (57.3, 140), (27, 140), (20, 147), (0, 147)]
z = pcbnew.ZONE(b); z.SetLayer(pcbnew.B_Cu); z.SetNet(b.FindNet("GND"))
z.SetLocalClearance(FromMM(0.3)); z.SetMinThickness(FromMM(0.3))
z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
z.SetThermalReliefGap(FromMM(0.3)); z.SetThermalReliefSpokeWidth(FromMM(0.4))
z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
ol = z.Outline(); ol.NewOutline()
for x, y in OUTLINE: ol.Append(FromMM(OX + x), FromMM(OY + y))
b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(OUT, b)
pcbnew.WriteDRCReport(pcbnew.LoadBoard(OUT), '/tmp/drc_c3.txt', pcbnew.EDA_UNITS_MILLIMETRES, True)
print("tracks", len(d["tracks"]))
