import pcbnew, sys
from pcbnew import VECTOR2I, FromMM
b = pcbnew.LoadBoard(sys.argv[1])
mv = {"C4": (7.62, 21.4), "C3": (10.67, 21.4), "C5": (55.88, 125.0), "C6": (58.42, 125.0), "R3": (56.72, 50.4),
      "R6": (56.2, 41.6), "R1": (56.72, 31.2), "R2": (44.0, 31.2), "R4": (44.0, 50.4)}
for fp in b.GetFootprints():
    r = fp.GetReference()
    if r in mv:
        t = fp.Reference(); t.SetPosition(VECTOR2I(FromMM(100 + mv[r][0]), FromMM(40 + mv[r][1])))
        t.SetTextAngle(pcbnew.EDA_ANGLE(0, pcbnew.DEGREES_T))
        t.SetTextSize(VECTOR2I(FromMM(0.8), FromMM(0.8))); t.SetTextThickness(FromMM(0.12))
pcbnew.SaveBoard(sys.argv[1], b)
pcbnew.WriteDRCReport(pcbnew.LoadBoard(sys.argv[1]), '/tmp/drc_c3.txt', pcbnew.EDA_UNITS_MILLIMETRES, True)
