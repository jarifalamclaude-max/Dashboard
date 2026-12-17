"""Board geometry for the Pixhawk version of the Duburi Dashboard (board coords in mm, origin top-left, y down)."""
import numpy as np, math
from matplotlib.path import Path
W, H = 138.0, 131.5
OUTLINE = [(0, 0), (W, 0), (W, H), (0, H)]
# Pixhawk 2.4.8 (82.2 x 51.8 mm) + 2 mm all round, long side along y, centred left-right
CUTOUT = [(41.1, 6.0), (96.9, 6.0), (96.9, 92.2), (41.1, 92.2)]
HOLES = [(6.0, 6.0), (132.0, 6.0), (55.0, 127.0), (83.0, 127.0)]
HOLE_R = 4.5
G = 0.25
X0, Y0 = -1.0, -1.0
NX, NY = int((W + 2) / G), int((H + 2) / G)
SEGS = [(OUTLINE[i], OUTLINE[(i + 1) % 4]) for i in range(4)] + [(CUTOUT[i], CUTOUT[(i + 1) % 4]) for i in range(4)]
_outer, _cut = Path(OUTLINE), Path(CUTOUT)

def inside_mask(GX, GY):
    pts = np.stack([GX.ravel(), GY.ravel()], 1)
    return (_outer.contains_points(pts) & ~_cut.contains_points(pts)).reshape(GX.shape)

def _segd(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    t = np.clip(((px - ax) * dx + (py - ay) * dy) / L2, 0, 1) if L2 > 0 else 0
    return np.hypot(px - (ax + t * dx), py - (ay + t * dy))

def edge_dist_grid(GX, GY):
    d = np.full(GX.shape, 1e9)
    for a, c in SEGS: d = np.minimum(d, _segd(GX, GY, *a, *c))
    return d

def point_inside(p):
    return _outer.contains_point(p) and not _cut.contains_point(p)

def edge_dist(p):
    return min(float(_segd(p[0], p[1], *a, *c)) for a, c in SEGS)

# no signal tracks across the thin strip above the Pixhawk (keeps TFT2's SPI on the short path below the cutout)
KEEPOUT = [(38.5, 0.0, 99.5, 6.0)]
def keepout_mask(GX, GY):
    m = np.zeros(GX.shape, bool)
    for x1, y1, x2, y2 in KEEPOUT: m |= (GX >= x1) & (GX <= x2) & (GY >= y1) & (GY <= y2)
    return m
