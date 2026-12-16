import pcbnew, sys
from pcbnew import VECTOR2I, FromMM

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/pcbgen/duburi_batmon_v2/duburi_batmon_v2.kicad_pcb"
LIB = "/usr/share/kicad/footprints/"
OX, OY = 100.0, 40.0
ROW = 25.4

def P(x, y):
    return VECTOR2I(FromMM(OX + x), FromMM(OY + y))

board = pcbnew.NewBoard(OUT)
board.SetCopperLayerCount(2)
ds = board.GetDesignSettings()
nc = ds.m_NetSettings.m_DefaultNetClass
nc.SetTrackWidth(FromMM(0.4))
nc.SetClearance(FromMM(0.3))
nc.SetViaDiameter(FromMM(0.8))
nc.SetViaDrill(FromMM(0.4))
ds.m_TrackMinWidth = FromMM(0.3)
ds.m_MinClearance = FromMM(0.3)

nets = {}
def net(name):
    if name is None:
        return None
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]

def place(lib, name, ref, value, x, y, rot, padnets, silk_ref=True):
    fp = pcbnew.FootprintLoad(LIB + lib + ".pretty", name)
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetPosition(P(x, y))
    fp.SetOrientationDegrees(rot)
    board.Add(fp)
    for pad in fp.Pads():
        n = padnets.get(pad.GetNumber())
        if n:
            pad.SetNet(net(n))
    fp.Value().SetVisible(False)
    return fp

esp_y_top = 73.0 - ROW / 2
esp_y_bot = 73.0 + ROW / 2
top_row = ["MOSI_E", "I2C_SCL", None, None, "I2C_SDA", None, "SCK_E", "CS1", "CS2",
           "TFT_RST", "TFT_DC", None, None, "GND", "+3V3"]
bot_row = [None] * 13 + ["GND", None]
ESPX = 37.1
place("Connector_PinSocket_2.54mm", "PinSocket_1x15_P2.54mm_Vertical", "J1", "ESP32 row A (D23..3V3)",
      ESPX, esp_y_top, 90, {str(i + 1): n for i, n in enumerate(top_row)})
place("Connector_PinSocket_2.54mm", "PinSocket_1x15_P2.54mm_Vertical", "J2", "ESP32 row B (EN..VIN)",
      ESPX, esp_y_bot, 90, {str(i + 1): n for i, n in enumerate(bot_row)})

tft = lambda k: {"1": "GND", "2": "+3V3", "3": "SCK", "4": "MOSI", "5": "TFT_RST",
                  "6": "TFT_DC", "7": "CS" + k, "8": "+3V3"}
place("Connector_PinSocket_2.54mm", "PinSocket_1x08_P2.54mm_Vertical", "J3", "TFT1 ST7789", 4.5, 23.6, 0, tft("1"))
place("Connector_PinSocket_2.54mm", "PinSocket_1x08_P2.54mm_Vertical", "J4", "TFT2 ST7789", 4.5, 104.6, 0, tft("2"))

place("Connector_PinSocket_2.54mm", "PinSocket_1x06_P2.54mm_Vertical", "J5", "BMP280", 25.0, 62.0, 0,
      {"1": "+3V3", "2": "GND", "3": "I2C_SCL", "4": "I2C_SDA", "5": "+3V3", "6": "GND"})

place("Connector_PinHeader_2.54mm", "PinHeader_1x10_P2.54mm_Vertical", "U1", "ADS1115 module", 40.0, 66.0, 90,
      {"1": "+3V3", "2": "GND", "3": "I2C_SCL", "4": "I2C_SDA", "5": "GND", "7": "ADC0", "9": "ADC1"})   # ADC1 -> A2

RV = ("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal")
CD = ("Capacitor_THT", "C_Disc_D3.0mm_W1.6mm_P2.50mm")
place(*RV, "R5", "10k", 66.5, 63.5, -90, {"1": "VS1", "2": "ADC0"})
place(*RV, "R2", "9.77k", 69.6, 63.5, -90, {"1": "VS1", "2": "GND"})
place(*CD, "C1", "1uF X7R", 68.05, 76.6, -90, {"1": "VS1", "2": "GND"})
place(*RV, "R6", "10k", 72.7, 63.5, -90, {"1": "VS2", "2": "ADC1"})
place(*RV, "R4", "9.77k", 75.8, 63.5, -90, {"1": "VS2", "2": "GND"})
place(*CD, "C2", "1uF X7R", 74.25, 76.6, -90, {"1": "VS2", "2": "GND"})
XT = ("Connector_AMASS", "AMASS_XT30PW-M_1x02_P2.50mm_Horizontal")
place(*XT, "J6", "BAT1 XT30", 65.3, 52.8, -90, {"2": "BAT1_RAW"})   # right (USB) edge, just above the ESP32
place(*XT, "J7", "BAT2 XT30", 65.3, 98.2, -90, {"2": "BAT2_RAW"})   # right (USB) edge, just below the ESP32
place(*RV, "R1", "97.7k", 49.5, 47.8, 0, {"1": "VS1", "2": "BAT1_RAW"})   # next to J6
place(*RV, "R3", "97.7k", 49.5, 93.2, 0, {"1": "VS2", "2": "BAT2_RAW"})   # next to J7


SMDR = ("Resistor_SMD", "R_0805_2012Metric")
SMDC = ("Capacitor_SMD", "C_0805_2012Metric")
place(*SMDR, "R7", "33R", ESPX + 6 * 2.54, 56.4, 90, {"1": "SCK_E", "2": "SCK"})
place(*SMDR, "R8", "33R", ESPX, 56.4, 90, {"1": "MOSI_E", "2": "MOSI"})
place(*SMDC, "C3", "10uF", 9.4, 24.87, 90, {"1": "+3V3", "2": "GND"})
place(*SMDC, "C4", "100nF", 12.0, 24.87, 90, {"1": "+3V3", "2": "GND"})
place(*SMDC, "C5", "10uF", 9.4, 105.87, 90, {"1": "+3V3", "2": "GND"})
place(*SMDC, "C6", "100nF", 12.0, 105.87, 90, {"1": "+3V3", "2": "GND"})
TP = ("TestPoint", "TestPoint_THTPad_D1.5mm_Drill0.7mm")
for ref, nn, x, y in (("TP1", "GND", 28.0, 91.3), ("TP2", "+3V3", 33.0, 91.3), ("TP3", "VS1", 66.5, 23.0), ("TP4", "VS2", 70.5, 25.8)):
    t = place(*TP, ref, nn, x, y, 0, {"1": nn})
    t.Reference().SetVisible(False)

for ref, (hx, hy) in {"H1": (45, 25), "H2": (45, 122)}.items():
    h = place("MountingHole", "MountingHole_3.2mm_M3", ref, "M3", hx, hy, 0, {})
    h.Reference().SetVisible(False)

outline = [(0, 0), (20, 0), (27, 7), (57.3, 7), (78.4, 28.2), (78.4, 118.8),
           (57.3, 140), (27, 140), (20, 147), (0, 147)]

def seg(layer, a, b, w=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a)); s.SetEnd(P(*b))
    s.SetLayer(layer); s.SetWidth(FromMM(w))
    board.Add(s)

for i in range(len(outline)):
    seg(pcbnew.Edge_Cuts, outline[i], outline[(i + 1) % len(outline)])

def rect(layer, x1, y1, x2, y2, w=0.15):
    for a, b in [((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))]:
        seg(layer, a, b, w)

rect(pcbnew.F_Fab, 1.5, 14.5, 64.5, 50.5)
rect(pcbnew.F_Fab, 1.5, 95.5, 64.5, 131.5)
rect(pcbnew.F_Fab, 27.6, 58.9, 79.4, 87.1)
rect(pcbnew.F_Fab, 37.4, 64.6, 65.4, 82.4)
rect(pcbnew.F_Fab, 13.5, 60.7, 26.3, 76.2)

def text(s, x, y, size=1.2, layer=pcbnew.F_SilkS, mirror=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size)))
    t.SetTextThickness(FromMM(size * 0.15))
    if mirror:
        t.SetMirrored(True)
    board.Add(t)

text("TFT 1  (8.5 mm socket)", 30, 46.5)
text("TFT 2  (8.5 mm socket)", 30, 127.5)
text("ESP32 DevKit V1   USB >", 53, 89.6, 1.0)
text("ADS1115 solder low", 51, 80.5, 1.0)
text("BAT1 XT30, - pin NC", 47, 50.6, 1.0)
text("BAT2 XT30, - pin NC", 47, 96.0, 1.0)
text("BMP280", 19.5, 78.5, 1.0)
text("BRACU Duburi Dashboard v2.1", 39, 136.5, 1.0, pcbnew.B_SilkS, True)
text("GND", 28.0, 93.6, 0.9)
text("3V3", 33.0, 93.6, 0.9)
text("VS1", 66.5, 20.9, 0.9)
text("VS2", 70.5, 23.7, 0.9)

def rule_area(layer, pts):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
    z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    z.SetLayer(layer)
    ol = z.Outline(); ol.NewOutline()
    for x, y in pts:
        ol.Append(FromMM(OX + x), FromMM(OY + y))
    board.Add(z)

import math
for hx, hy in [(45, 25), (45, 122)]:
    for ly in (pcbnew.F_Cu, pcbnew.B_Cu):
        rule_area(ly, [(hx + 4.5 * math.cos(a / 16 * 2 * math.pi), hy + 4.5 * math.sin(a / 16 * 2 * math.pi)) for a in range(16)])

pcbnew.SaveBoard(OUT, board)
print("saved", OUT, "nets:", sorted(nets))
