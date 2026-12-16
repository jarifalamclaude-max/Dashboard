import pcbnew,sys
from pcbnew import VECTOR2I,FromMM
b=pcbnew.LoadBoard(sys.argv[1])
mv={"R5":(66.5,68.58,90),"R2":(69.6,68.58,90),"R6":(72.7,68.58,90),"R4":(75.8,68.58,90),"R1":(54.58,47.8,0),"R3":(54.58,93.2,0),"C3":(8.6,29.0,0),"C4":(11.9,29.0,0),"C5":(8.6,110.0,0),"C6":(11.9,110.0,0),"R7":(54.3,55.06,90),"R8":(39.06,55.06,90)}
for fp in b.GetFootprints():
    r=fp.GetReference()
    if r in mv:
        x,y,a=mv[r]; t=fp.Reference()
        t.SetPosition(VECTOR2I(FromMM(100+x),FromMM(40+y))); t.SetTextAngle(pcbnew.EDA_ANGLE(a,pcbnew.DEGREES_T))
        t.SetTextSize(VECTOR2I(FromMM(0.8),FromMM(0.8))); t.SetTextThickness(FromMM(0.12))
pcbnew.SaveBoard(sys.argv[1],b)
b=pcbnew.LoadBoard(sys.argv[1])
pcbnew.WriteDRCReport(b,'/tmp/drc2.txt',pcbnew.EDA_UNITS_MILLIMETRES,True)
