import pcbnew, json, base64, io, math, cairosvg
from PIL import Image, ImageDraw

OX, OY = 100.0, 40.0
W, H = 78.4, 147.0
S = 10
mm = pcbnew.ToMM
b = pcbnew.LoadBoard('/home/claude/pcbgen/duburi_dashboard_v2/duburi_dashboard_v2.kicad_pcb')
OUTLINE = [(0, 0), (20, 0), (27, 7), (57.3, 7), (78.4, 28.2), (78.4, 118.8),
           (57.3, 140), (27, 140), (20, 147), (0, 147)]

def px(x, y):
    return (x * S, y * S)

def silk_mask(path):
    png = cairosvg.svg2png(url=path, output_width=int(297.0022 * S), output_height=int(210.0072 * S))
    im = Image.open(io.BytesIO(png)).convert('RGBA')
    im = im.crop((int(OX * S), int(OY * S), int((OX + W) * S), int((OY + H) * S)))
    return im.split()[3]

pads, holes = [], []
for fp in b.GetFootprints():
    for p in fp.Pads():
        x, y = mm(p.GetPosition().x) - OX, mm(p.GetPosition().y) - OY
        bb = p.GetBoundingBox()
        d = mm(p.GetDrillSizeX())
        if d > 0:
            holes.append([round(x, 3), round(y, 3), round(d / 2, 3)])
        if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
            pads.append(dict(x=x, y=y, w=mm(bb.GetWidth()), h=mm(bb.GetHeight()),
                             rnd=p.GetShape() in (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL), d=d))
vias = [(mm(t.GetPosition().x) - OX, mm(t.GetPosition().y) - OY) for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
for vx, vy in vias:
    holes.append([round(vx, 3), round(vy, 3), 0.2])

def texture(layer, silk_svg):
    mask_c, cu_c, pad_c, silk_c = (17, 99, 56), (34, 138, 74), (214, 172, 82), (240, 240, 236)
    im = Image.new('RGB', (int(W * S), int(H * S)), mask_c)
    dr = ImageDraw.Draw(im)
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(layer):
            continue
        ps = z.GetFilledPolysList(layer)
        for i in range(ps.OutlineCount()):
            ol = ps.Outline(i)
            pts = [px(mm(ol.CPoint(k).x) - OX, mm(ol.CPoint(k).y) - OY) for k in range(ol.PointCount())]
            if len(pts) > 2:
                dr.polygon(pts, fill=cu_c)
            for h in range(ps.HoleCount(i)):
                hl = ps.Hole(i, h)
                hp = [px(mm(hl.CPoint(k).x) - OX, mm(hl.CPoint(k).y) - OY) for k in range(hl.PointCount())]
                if len(hp) > 2:
                    dr.polygon(hp, fill=mask_c)
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_TRACK' and t.GetLayer() == layer:
            a = (mm(t.GetStart().x) - OX, mm(t.GetStart().y) - OY)
            c = (mm(t.GetEnd().x) - OX, mm(t.GetEnd().y) - OY)
            w = mm(t.GetWidth()) * S
            dr.line([px(*a), px(*c)], fill=cu_c, width=int(round(w)))
            for q in (a, c):
                X, Y = px(*q)
                dr.ellipse([X - w / 2, Y - w / 2, X + w / 2, Y + w / 2], fill=cu_c)
    for vx, vy in vias:
        X, Y = px(vx, vy)
        dr.ellipse([X - 4, Y - 4, X + 4, Y + 4], fill=cu_c)
    silk = silk_mask(silk_svg)
    im.paste(Image.new('RGB', im.size, silk_c), (0, 0), silk)
    for p in pads:
        X, Y = px(p['x'], p['y'])
        hw, hh = p['w'] * S / 2, p['h'] * S / 2
        box = [X - hw, Y - hh, X + hw, Y + hh]
        if p['rnd']:
            dr.rounded_rectangle(box, radius=min(hw, hh), fill=pad_c)
        else:
            dr.rectangle(box, fill=pad_c)
    for x, y, r in holes:
        X, Y = px(x, y)
        R = r * S
        dr.ellipse([X - R, Y - R, X + R, Y + R], fill=(20, 22, 24))
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=86)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()

top = texture(pcbnew.F_Cu, '/tmp/silk_F.svg')
bot = texture(pcbnew.B_Cu, '/tmp/silk_B.svg')

comps = []
for fp in b.GetFootprints():
    ps = [(mm(p.GetPosition().x) - OX, mm(p.GetPosition().y) - OY) for p in fp.Pads() if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH]
    if not ps:
        continue
    comps.append(dict(ref=fp.GetReference(), val=fp.GetValue(), fpid=str(fp.GetFPID().GetLibItemName()),
                      pads=[[round(x, 3), round(y, 3)] for x, y in ps]))

scene = dict(outline=OUTLINE, holes=holes, comps=comps, top=top, bot=bot)
json.dump(scene, open('/home/claude/pcbgen/out/scene.json', 'w'))
print(len(holes), 'holes', len(comps), 'comps', len(top) // 1024, 'KB top', len(bot) // 1024, 'KB bot')
