"""Duburi Dashboard, Pixhawk version: 138 x 131.5 mm, 2 layers, THT parts.
Pixhawk 2.4.8 sits in a 55.8 x 86.2 mm cutout in the middle. TFT1 / TFT2 stand on the
left / right of it, ESP32 DevKit bottom-left (USB on the left edge), ADS1115 bottom-centre,
BMP280 bottom-right. BAT2 XT30 on the left edge, BAT1 XT30 on the right edge, mirrored.
Same netlist as Dashboard v2.2 THT. usage: python3 make_board_pixhawk.py out.kicad_pcb"""
import pcbnew, sys, math
from pcbnew import VECTOR2I, FromMM
from pixcfg import OUTLINE, CUTOUT, HOLES, HOLE_R, W, H

OUT = sys.argv[1]
LIB = "/usr/share/kicad/footprints/"
OX, OY = 100.0, 40.0
P = lambda x, y: VECTOR2I(FromMM(OX + x), FromMM(OY + y))

board = pcbnew.NewBoard(OUT)
board.SetCopperLayerCount(2)
ds = board.GetDesignSettings()
nc = ds.m_NetSettings.m_DefaultNetClass
nc.SetTrackWidth(FromMM(0.4)); nc.SetClearance(FromMM(0.3))
nc.SetViaDiameter(FromMM(0.8)); nc.SetViaDrill(FromMM(0.4))
ds.m_TrackMinWidth = FromMM(0.3); ds.m_MinClearance = FromMM(0.3)

nets = {}
def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name); board.Add(n); nets[name] = n
    return nets[name]

def place(lib, name, ref, value, x, y, rot, padnets):
    fp = pcbnew.FootprintLoad(LIB + lib + ".pretty", name)
    fp.SetReference(ref); fp.SetValue(value)
    fp.SetPosition(P(x, y)); fp.SetOrientationDegrees(rot)
    board.Add(fp)
    for pad in fp.Pads():
        n = padnets.get(pad.GetNumber())
        if n: pad.SetNet(net(n))
    fp.Value().SetVisible(False)
    return fp

SOCK = "Connector_PinSocket_2.54mm"
# ---- ESP32 DOIT DevKit V1 (30 pin), turned 180 deg: USB on the left edge, row A (D23..3V3) at the bottom
ROW_B_Y, ROW_A_Y, PIN1_X = 102.5, 127.9, 41.3          # pin 1 at the antenna (right) end, pin 15 at the USB end
row_a = ["MOSI_E", "I2C_SCL", None, None, "I2C_SDA", None, "SCK_E", "CS1", "CS2",
         "TFT_RST", "TFT_DC", None, None, "GND", "+3V3"]          # D23 D22 TX0 RX0 D21 D19 D18 D5 TX2 RX2 D4 D2 D15 GND 3V3
row_b = [None] * 13 + ["GND", None]                              # EN VP VN D34 D35 D32 D33 D25 D26 D27 D14 D12 D13 GND VIN
place(SOCK, "PinSocket_1x15_P2.54mm_Vertical", "J1", "ESP32 row A (D23..3V3)", PIN1_X, ROW_A_Y, -90, {str(i + 1): n for i, n in enumerate(row_a)})
place(SOCK, "PinSocket_1x15_P2.54mm_Vertical", "J2", "ESP32 row B (EN..VIN)", PIN1_X, ROW_B_Y, -90, {str(i + 1): n for i, n in enumerate(row_b)})

# ---- TFTs standing (36 x 63 mm), 8-pin header along the bottom short edge
tft = lambda k: {"1": "GND", "2": "+3V3", "3": "SCK", "4": "MOSI", "5": "TFT_RST", "6": "TFT_DC", "7": "CS" + k, "8": "+3V3"}
TFT1 = (2.5, 3.0, 38.5, 66.0); TFT2 = (99.5, 3.0, 135.5, 66.0)
for ref, (x1, y1, x2, y2), k in (("J3", TFT1, "1"), ("J4", TFT2, "2")):
    place(SOCK, "PinSocket_1x08_P2.54mm_Vertical", ref, f"TFT{k} ST7789", (x1 + x2) / 2 - 3.5 * 2.54, y2 - 3.0, 90, tft(k))

CD = ("Capacitor_THT", "C_Disc_D3.0mm_W1.6mm_P2.50mm")
RV = ("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal")
RS = ("Resistor_THT", "R_Axial_DIN0204_L3.6mm_D1.6mm_P5.08mm_Horizontal")
XT = ("Connector_AMASS", "AMASS_XT30PW-M_1x02_P2.50mm_Horizontal")

# TFT decoupling right above each header's 3V3 pin (under the module)
for (c10, c100), (x1, y1, x2, y2) in ((("C3", "C4"), TFT1), (("C5", "C6"), TFT2)):
    xp2 = (x1 + x2) / 2 - 3.5 * 2.54 + 2.54
    place(*CD, c10, "10uF", xp2, y2 - 6.4, 0, {"1": "+3V3", "2": "GND"})
    place(*CD, c100, "100nF", xp2, y2 - 9.4, 0, {"1": "+3V3", "2": "GND"})

# ---- battery inputs, mirrored: BAT2 on the left (ESP32 side), BAT1 on the right
place(*XT, "J7", "BAT2 XT30", 13.1, 77.5, 90, {"2": "BAT2_RAW"})          # BAT pad (13.1, 82.5)
place(*XT, "J6", "BAT1 XT30", W - 13.1, 82.5, -90, {"2": "BAT1_RAW"})     # BAT pad (124.9, 77.5)
# BAT2 divider (left)
place(*RV, "R3", "100k", 28.76, 82.5, 180, {"1": "VS2", "2": "BAT2_RAW"})
place(*RV, "R4", "10k", 28.76, 78.5, 180, {"1": "VS2", "2": "GND"})
place(*RV, "R6", "10k", 18.6, 86.5, 0, {"1": "VS2", "2": "ADC1"})
place(*CD, "C2", "1uF X7R", 32.0, 82.0, 90, {"1": "VS2", "2": "GND"})
# BAT1 divider (right), mirror image
place(*RV, "R1", "100k", W - 28.76, 77.5, 0, {"1": "VS1", "2": "BAT1_RAW"})
place(*RV, "R2", "10k", W - 28.76, 81.5, 0, {"1": "VS1", "2": "GND"})
place(*RV, "R5", "10k", W - 18.6, 85.5, 180, {"1": "VS1", "2": "ADC0"})
place(*CD, "C1", "1uF X7R", W - 32.0, 78.5, 90, {"1": "VS1", "2": "GND"})

# ---- ADS1115 module (soldered low) bottom-centre, BMP280 bottom-right
U1X = W / 2 - 4.5 * 2.54
place("Connector_PinHeader_2.54mm", "PinHeader_1x10_P2.54mm_Vertical", "U1", "ADS1115 module", U1X, 103.5, 90,
      {"1": "+3V3", "2": "GND", "3": "I2C_SCL", "4": "I2C_SDA", "5": "GND", "7": "ADC0", "9": "ADC1"})   # A0 = BAT1, A2 = BAT2
place(SOCK, "PinSocket_1x06_P2.54mm_Vertical", "J5", "BMP280", 113.0, 103.0, 0,
      {"1": "+3V3", "2": "GND", "3": "I2C_SCL", "4": "I2C_SDA", "5": "+3V3", "6": "GND"})

# ---- 33R series resistors on SCK/MOSI, between the ESP32 rows (flat, under the module)
place(*RS, "R8", "33R", PIN1_X, ROW_A_Y - 3.5, 90, {"1": "MOSI_E", "2": "MOSI"})
place(*RS, "R7", "33R", PIN1_X - 6 * 2.54, ROW_A_Y - 3.5, 90, {"1": "SCK_E", "2": "SCK"})

TP = ("TestPoint", "TestPoint_THTPad_D1.5mm_Drill0.7mm")
for ref, nn, x, y in (("TP1", "GND", 124.0, 107.0), ("TP2", "+3V3", 129.0, 107.0), ("TP3", "VS1", W - 32.0, 73.0), ("TP4", "VS2", 32.0, 73.0)):
    place(*TP, ref, nn, x, y, 0, {"1": nn}).Reference().SetVisible(False)

for i, (hx, hy) in enumerate(HOLES):
    place("MountingHole", "MountingHole_3.2mm_M3", f"H{i + 1}", "M3", hx, hy, 0, {}).Reference().SetVisible(False)

def seg(layer, a, b, w=0.1):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLayer(layer); s.SetWidth(FromMM(w)); board.Add(s)
for poly in (OUTLINE, CUTOUT):
    for i in range(len(poly)):
        seg(pcbnew.Edge_Cuts, poly[i], poly[(i + 1) % len(poly)])

def rect(layer, x1, y1, x2, y2, w=0.15):
    for a, b in [((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))]:
        seg(layer, a, b, w)
rect(pcbnew.F_Fab, *TFT1); rect(pcbnew.F_Fab, *TFT2)
rect(pcbnew.F_Fab, PIN1_X - 14 * 2.54 - 6.74, ROW_B_Y - 1.4, PIN1_X + 9.5, ROW_A_Y + 1.4)   # ESP32 DevKit
rect(pcbnew.F_Fab, U1X - 2.6, 102.1, U1X + 25.4, 119.9)                                      # ADS1115 module
rect(pcbnew.F_Fab, 101.5, 101.7, 114.3, 117.2)                                                # BMP280 module
rect(pcbnew.F_Fab, 43.1, 8.0, 94.9, 90.2)                                                    # Pixhawk 2.4.8 body

def text(s, x, y, size=1.0, layer=pcbnew.F_SilkS, mirror=False, angle=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); t.SetTextThickness(FromMM(size * 0.15))
    if angle: t.SetTextAngle(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
    if mirror: t.SetMirrored(True)
    board.Add(t)
text("PIXHAWK 2.4.8", W / 2, 3.0, 1.2)
text("TFT 1  (8.5 mm socket)", 20.5, 68.6)
text("TFT 2  (8.5 mm socket)", W - 20.5, 68.6)
text("< USB   ESP32 DevKit V1", 22.0, 114.0)
text("ADS1115 solder low", W / 2, 122.2)
text("BMP280", 107.9, 119.2)
text("BAT2 XT30, - pin NC", 13.0, 91.6)
text("BAT1 XT30, - pin NC", W - 13.0, 91.6)
text("GND", 124.0, 109.4, 0.9); text("3V3", 129.0, 109.4, 0.9)
text("VS2", 32.0, 70.8, 0.9); text("VS1", W - 32.0, 70.8, 0.9)
text("BRACU Duburi Dashboard - Pixhawk version", W / 2, 97.0, 1.0, pcbnew.B_SilkS, True)

def rule_area(layer, pts):
    z = pcbnew.ZONE(board); z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(True)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False); z.SetLayer(layer)
    ol = z.Outline(); ol.NewOutline()
    for x, y in pts: ol.Append(FromMM(OX + x), FromMM(OY + y))
    board.Add(z)
for hx, hy in HOLES:
    for ly in (pcbnew.F_Cu, pcbnew.B_Cu):
        rule_area(ly, [(hx + HOLE_R * math.cos(a / 16 * 2 * math.pi), hy + HOLE_R * math.sin(a / 16 * 2 * math.pi)) for a in range(16)])

for ly in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board); z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(False)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False); z.SetLayer(ly)
    ol = z.Outline(); ol.NewOutline()
    for x, y in ((38.5, 0.0), (99.5, 0.0), (99.5, 6.0), (38.5, 6.0)): ol.Append(FromMM(OX + x), FromMM(OY + y))
    board.Add(z)
pcbnew.SaveBoard(OUT, board)
print("saved", OUT, "nets:", len(nets), sorted(nets))
