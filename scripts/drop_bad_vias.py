"""Remove GND stitching vias that sit too close to any pad hole (no GND track ends on them)."""
import pcbnew, sys, math
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
pads = [(mm(p.GetPosition().x), mm(p.GetPosition().y), max(mm(p.GetBoundingBox().GetWidth()), mm(p.GetBoundingBox().GetHeight())) / 2)
        for f in b.GetFootprints() for p in f.Pads()]
ends = set()
for t in b.GetTracks():
    if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "GND":
        for q in (t.GetStart(), t.GetEnd()): ends.add((round(mm(q.x), 2), round(mm(q.y), 2)))
victims = []
for t in b.GetTracks():
    if t.GetClass() != "PCB_VIA" or t.GetNetname() != "GND": continue
    x, y = mm(t.GetPosition().x), mm(t.GetPosition().y)
    if (round(x, 2), round(y, 2)) in ends: continue
    try:
        from pixcfg import KEEPOUT
    except Exception:
        KEEPOUT = []
    in_keepout = any(x1 - 0.5 <= x - 100 <= x2 + 0.5 and y1 - 0.5 <= y - 40 <= y2 + 0.5 for x1, y1, x2, y2 in KEEPOUT)
    if in_keepout or any(math.hypot(x - px, y - py) < r + 0.4 + 0.5 for px, py, r in pads):
        victims.append(t)
print("GND stitching vias removed:", [(round(mm(t.GetPosition().x) - 100, 1), round(mm(t.GetPosition().y) - 40, 1)) for t in victims])
for t in victims: b.Remove(t)
pcbnew.SaveBoard(sys.argv[1], b)
