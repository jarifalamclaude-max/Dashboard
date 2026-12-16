"""Fix 'starved_thermal' DRC errors: give each such pad a short stub track into open pour.
usage: python3 fix_starved.py board.kicad_pcb   (edits in place)"""
import pcbnew, sys, re, math, subprocess, json
from pcbnew import VECTOR2I, FromMM
B = sys.argv[1]
def drc(path):
    b = pcbnew.LoadBoard(path)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b)
    b = pcbnew.LoadBoard(path)
    pcbnew.WriteDRCReport(b, "/tmp/_fs.txt", pcbnew.EDA_UNITS_MILLIMETRES, True)
    txt = open("/tmp/_fs.txt").read()
    cnt = {}
    for m in re.finditer(r"^\[(\w+)\]", txt, re.M): cnt[m.group(1)] = cnt.get(m.group(1), 0) + 1
    starved = re.findall(r"\[starved_thermal\].*?\n.*?\n\s+@\([^)]*\): Zone \[GND\] on (\w)\.Cu\n\s+@\(([\d.]+) mm, ([\d.]+) mm\): PTH pad (\S+) \[GND\] of (\w+)", txt)
    return cnt, starved
if __name__ == "__main__" and len(sys.argv) == 2:
    cnt, starved = drc(B)
    print("before:", {k: v for k, v in cnt.items() if k not in ("lib_footprint_issues",)})
    for side, x, y, num, ref in starved:
        x, y = float(x), float(y); layer = pcbnew.F_Cu if side == "F" else pcbnew.B_Cu
        b = pcbnew.LoadBoard(B)
        other = []   # other-net copper on this layer, as (kind, geometry, half-width)
        for t in b.GetTracks():
            if t.GetNetname() == "GND": continue
            if t.GetClass() == "PCB_VIA":
                p = t.GetPosition(); other.append(("c", (pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)), pcbnew.ToMM(t.GetWidth()) / 2))
            elif t.GetLayer() == layer:
                a, c = t.GetStart(), t.GetEnd()
                other.append(("s", ((pcbnew.ToMM(a.x), pcbnew.ToMM(a.y)), (pcbnew.ToMM(c.x), pcbnew.ToMM(c.y))), pcbnew.ToMM(t.GetWidth()) / 2))
        for f in b.GetFootprints():
            for p in f.Pads():
                if p.GetNetname() == "GND": continue
                q = p.GetPosition(); bb = p.GetBoundingBox()
                other.append(("c", (pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)), max(pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())) / 2 * 1.42))
        def segd(p, a, c):
            dx, dy = c[0] - a[0], c[1] - a[1]; L2 = dx * dx + dy * dy
            t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
            return math.dist(p, (a[0] + t * dx, a[1] + t * dy))
        def segseg(a, c, d, e):
            return min(segd(a, d, e), segd(c, d, e), segd(d, a, c), segd(e, a, c))
        cands = []
        for k in range(8):
            ang = k * math.pi / 4
            for L in (1.6, 2.0, 2.6, 3.2, 4.0):
                end = (x + L * math.cos(ang), y + L * math.sin(ang))
                ok = True
                for kind, g, hw in other:
                    dmin = segd(g, (x, y), end) if kind == "c" else segseg((x, y), end, *g)
                    if dmin - hw - 0.25 < 0.45: ok = False; break
                if ok: cands.append((L, end)); break
        cands.sort()
        fixed = False
        for L, end in cands:
            b = pcbnew.LoadBoard(B); gnd = b.FindNet("GND")
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(VECTOR2I(FromMM(x), FromMM(y))); t.SetEnd(VECTOR2I(FromMM(end[0]), FromMM(end[1])))
            t.SetWidth(FromMM(0.5)); t.SetLayer(layer); t.SetNet(gnd); b.Add(t)
            pcbnew.SaveBoard("/tmp/_fs_try.kicad_pcb", b)
            c2, s2 = drc("/tmp/_fs_try.kicad_pcb")
            bad = sum(c2.get(k, 0) for k in ("clearance", "shorting_items", "track_dangling", "hole_clearance", "copper_edge_clearance"))
            if len(s2) < len(starved) and bad == 0:
                import shutil; shutil.copy("/tmp/_fs_try.kicad_pcb", B)
                print(f"fixed {ref} pad {num} ({side}.Cu): stub {L} mm toward ({end[0]-100:.2f}, {end[1]-40:.2f})")
                starved = s2; fixed = True; break
        if not fixed: print("could not fix", ref, num)
    cnt, starved = drc(B)
    print("after:", {k: v for k, v in cnt.items() if k not in ("lib_footprint_issues",)})
