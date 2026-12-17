"""Cut the two left tabs off the board outline (Edge.Cuts + GND zones) and drop GND stitching vias
that fall outside / too close to the new edges. Routing is untouched.
usage: python3 trim_outline.py in.kicad_pcb out.kicad_pcb"""
import pcbnew, sys
from pcbnew import VECTOR2I, FromMM
OX, OY = 100.0, 40.0
NEW = [(0, 7), (57.3, 7), (78.4, 28.2), (78.4, 118.8), (57.3, 140), (0, 140)]
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
edge = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
w = edge[0].GetWidth()
for d in edge: b.Remove(d)
for i in range(len(NEW)):
    a, c = NEW[i], NEW[(i + 1) % len(NEW)]
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(w)
    s.SetStart(VECTOR2I(FromMM(a[0] + OX), FromMM(a[1] + OY))); s.SetEnd(VECTOR2I(FromMM(c[0] + OX), FromMM(c[1] + OY))); b.Add(s)
nz = 0
for z in b.Zones():
    if z.GetNetname() == "GND":
        ol = z.Outline(); ol.RemoveAllContours(); ol.NewOutline()
        for x, y in NEW: ol.Append(FromMM(x + OX), FromMM(y + OY))
        nz += 1
gone = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"
        and not (7.0 + 0.6 + mm(t.GetWidth()) / 2 <= mm(t.GetPosition().y) - OY <= 140.0 - 0.6 - mm(t.GetWidth()) / 2)]
print("edge lines:", len(edge), "->", len(NEW), "| GND zones reshaped:", nz, "| GND vias removed:",
      [(round(mm(t.GetPosition().x) - OX, 1), round(mm(t.GetPosition().y) - OY, 1)) for t in gone])
for t in gone: b.Remove(t)
pcbnew.SaveBoard(sys.argv[2], b)
