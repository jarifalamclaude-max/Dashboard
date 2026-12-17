"""Put R/C reference labels on the part body (resistors) or just beside it (disc caps), small and readable."""
import pcbnew, sys, math
from pcbnew import VECTOR2I, FromMM
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
for fp in b.GetFootprints():
    r = fp.GetReference()
    if r[0] not in "RC" or not r[1:].isdigit(): continue
    ps = [p.GetPosition() for p in fp.Pads()]
    cx, cy = sum(p.x for p in ps) / 2, sum(p.y for p in ps) / 2
    horiz = abs(ps[0].x - ps[1].x) > abs(ps[0].y - ps[1].y)
    if r[0] == "C":   # disc cap: label beside the body, on the side farthest from other parts' pads
        others = [p.GetPosition() for f in b.GetFootprints() if f.GetReference() != r for p in f.Pads()]
        if horiz:
            x0 = min(p.x for p in ps); x1 = max(p.x for p in ps)
            cands = [(x0 - FromMM(2.2), cy), (x1 + FromMM(2.2), cy)]
        else:
            cands = [(cx - FromMM(1.9), cy), (cx + FromMM(1.9), cy)]
        cx, cy = max(cands, key=lambda c: min(math.hypot(c[0] - q.x, c[1] - q.y) for q in others))
    t = fp.Reference()
    t.SetPosition(VECTOR2I(int(cx), int(cy)))
    t.SetTextAngle(pcbnew.EDA_ANGLE(0 if horiz else 90, pcbnew.DEGREES_T))
    t.SetTextSize(VECTOR2I(FromMM(0.8), FromMM(0.8))); t.SetTextThickness(FromMM(0.12))
pcbnew.SaveBoard(sys.argv[1], b)
