"""Apply a bmp_plan.py plan to the .kicad_pcb text: drop segments/vias by tstamp, move trimmed ends."""
import json, re, sys
src, plan, out = sys.argv[1:4]
p = json.load(open(plan)); drop = set(p["drop"]); edits = p["edits"]
lines, n_drop, n_edit = [], 0, 0
for ln in open(src):
    m = re.search(r'\(tstamp ([0-9a-f-]+)\)\)\s*$', ln)
    s = ln.lstrip()
    if m and (s.startswith("(segment") or s.startswith("(via")):
        u = m.group(1)
        if u in drop:
            n_drop += 1; continue
        if u in edits:
            x1, y1, x2, y2 = edits[u]
            ln = re.sub(r'\(start [^)]*\) \(end [^)]*\)', f'(start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f})', ln); n_edit += 1
    lines.append(ln)
open(out, "w").writelines(lines)
print("text: dropped", n_drop, "edited", n_edit)
assert n_drop == len(drop) and n_edit == len(edits), "plan/text mismatch"
