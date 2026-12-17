"""Add the BRACU Duburi logo to the board silkscreen as filled polygons.
usage: python3 add_logo.py board.kicad_pcb logo.png"""
import sys, cv2, numpy as np, pcbnew
from PIL import Image
from pcbnew import VECTOR2I, FromMM

BOARD, LOGO = sys.argv[1], sys.argv[2]
OX, OY = 100.0, 40.0
b = pcbnew.LoadBoard(BOARD)

# remove an older logo, if present
for d in list(b.GetDrawings()):
    if d.GetClass() == "PCB_SHAPE" and d.GetShape() == pcbnew.SHAPE_T_POLY and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
        b.Remove(d)

im = np.array(Image.open(LOGO).convert("RGBA")).astype(int)
r, g, bl, a = im[..., 0], im[..., 1], im[..., 2], im[..., 3]
ink = ((a > 128) & (bl - r > 60)).astype(np.uint8) * 255      # blue parts become silk
ys, xs = np.where(ink > 0)
ink = ink[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
H0, W0 = ink.shape

def place(layer, x0, y0, width, mirror):
    s = width / W0                                   # mm per source pixel
    up = 2
    big = cv2.resize(ink, (W0 * up, H0 * up), interpolation=cv2.INTER_LINEAR)
    _, big = cv2.threshold(big, 127, 255, cv2.THRESH_BINARY)
    cs, hier = cv2.findContours(big, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    ps = pcbnew.SHAPE_POLY_SET()
    def pt(p):
        x = p[0] / up * s
        y = p[1] / up * s
        if mirror:
            x = width - x
        return int(FromMM(float(OX + x0 + x))), int(FromMM(float(OY + y0 + y)))
    eps = 0.04 / s * up                              # 0.04 mm simplification
    for i, c in enumerate(cs):
        if hier[0][i][3] != -1:
            continue
        c = cv2.approxPolyDP(c, eps, True)
        if len(c) < 3:
            continue
        o = ps.NewOutline()
        for p in c[:, 0]:
            ps.Append(*pt(p), o)
        j = hier[0][i][2]
        while j != -1:
            h = cv2.approxPolyDP(cs[j], eps, True)
            if len(h) >= 3:
                hi = ps.NewHole(o)
                for p in h[:, 0]:
                    ps.Append(*pt(p), o, hi)
            j = hier[0][j][0]
    ps.Simplify(pcbnew.SHAPE_POLY_SET.PM_FAST)
    ps.Fracture(pcbnew.SHAPE_POLY_SET.PM_FAST)
    n = 0
    for k in range(ps.OutlineCount()):
        one = pcbnew.SHAPE_POLY_SET()
        one.AddOutline(ps.Outline(k))
        sh = pcbnew.PCB_SHAPE(b)
        sh.SetShape(pcbnew.SHAPE_T_POLY)
        sh.SetPolyShape(one)
        sh.SetFilled(True)
        sh.SetWidth(0)
        sh.SetLayer(layer)
        b.Add(sh)
        n += 1
    return n, width * H0 / W0

# back: big logo in the free area under the ESP32 / above H2
POS = [float(v) for v in sys.argv[3:9]] if len(sys.argv) >= 9 else [18.7, 30.5, 41.0, 30.2, 7.9, 18.0]
nb, hb = place(pcbnew.B_SilkS, POS[0], POS[1], POS[2], True)
# front: small logo on the bottom-left tab, below TFT2
nf, hf = place(pcbnew.F_SilkS, POS[3], POS[4], POS[5], False)
pcbnew.SaveBoard(BOARD, b)
print("back polys", nb, "h", round(hb, 2), "front polys", nf, "h", round(hf, 2))
