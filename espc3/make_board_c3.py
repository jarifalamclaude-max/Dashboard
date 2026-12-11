"""ESP32-C3 SuperMini dashboard, single copper layer (B.Cu), no jumpers.
Header pins sit on a 0.254 mm grid so one 0.25 mm trace fits between two pins."""
import pcbnew, sys, math
from pcbnew import VECTOR2I, FromMM
OUT = sys.argv[1]
LIB = "/usr/share/kicad/footprints/"
OX, OY = 100.0, 40.0
def P(x, y): return VECTOR2I(FromMM(OX + x), FromMM(OY + y))
b = pcbnew.NewBoard(OUT)
b.SetCopperLayerCount(2)
ds = b.GetDesignSettings()
nc = ds.m_NetSettings.m_DefaultNetClass
nc.SetTrackWidth(FromMM(0.25)); nc.SetClearance(FromMM(0.2))
ds.m_TrackMinWidth = FromMM(0.2); ds.m_MinClearance = FromMM(0.2)
nets = {}
def net(n):
    if n not in nets:
        x = pcbnew.NETINFO_ITEM(b, n); b.Add(x); nets[n] = x
    return nets[n]
def place(lib, name, ref, val, x, y, rot, pn, show=True):
    fp = pcbnew.FootprintLoad(LIB + lib + ".pretty", name)
    fp.SetReference(ref); fp.SetValue(val); fp.SetPosition(P(x, y)); fp.SetOrientationDegrees(rot)
    b.Add(fp)
    for pad in fp.Pads():
        n = pn.get(pad.GetNumber())
        if n: pad.SetNet(net(n))
    fp.Value().SetVisible(False); fp.Reference().SetVisible(show)
    return fp
G = 0.254
S8 = ("Connector_PinSocket_2.54mm", "PinSocket_1x08_P2.54mm_Vertical")
S6 = ("Connector_PinSocket_2.54mm", "PinSocket_1x06_P2.54mm_Vertical")
H10 = ("Connector_PinHeader_2.54mm", "PinHeader_1x10_P2.54mm_Vertical")
RV = ("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal")
CD = ("Capacitor_THT", "C_Disc_D3.0mm_W1.6mm_P2.50mm")
CB = ("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P2.50mm")
XT = ("Connector_AMASS", "AMASS_XT30PW-M_1x02_P2.50mm_Horizontal")

# TFT1: header at left, pin 1 on top
place(*S8, "J3", "TFT1 ST7789", 18 * G, 93 * G, 0,
      {"1": "GND", "2": "+3V3", "3": "SCK", "4": "MOSI", "5": "TFT_RST", "6": "TFT_DC", "7": "CS1"})
# TFT2: module turned 180 deg, header at its right end, pin 1 at the bottom
place(*S8, "J4", "TFT2 ST7789 (rotated)", 242 * G, 482 * G, 180,
      {"1": "GND", "2": "+3V3", "3": "SCK", "4": "MOSI", "5": "TFT_RST", "6": "TFT_DC", "7": "CS2"})
# ESP32-C3 SuperMini, USB-C toward +x (board edge). Row spacing 0.6 in.
place(*S8, "J1", "C3 row: 5V G 3V3 4 3 2 1 0", 293 * G, 260 * G, -90,
      {"2": "GND", "3": "+3V3", "4": "SCK", "5": "MOSI", "6": "TFT_RST", "7": "TFT_DC", "8": "CS1"})
place(*S8, "J2", "C3 row: 5 6 7 8 9 10 20 21", 293 * G, 320 * G, -90,
      {"6": "CS2", "7": "I2C_SCL", "8": "I2C_SDA"})
# BMP280 (VCC GND SCL SDA CSB SDO) and ADS1115 (VDD GND SCL SDA ADDR ALRT A0 A1 A2 A3), pins run -x
place(*S6, "J5", "BMP280", 146 * G, 284 * G, -90, {"1": "+3V3", "2": "GND", "3": "I2C_SCL", "4": "I2C_SDA"})
place(*H10, "U1", "ADS1115 module", 146 * G, 308 * G, -90,
      {"1": "+3V3", "2": "GND", "3": "I2C_SCL", "4": "I2C_SDA", "5": "GND", "7": "ADC0", "8": "ADC1"})
# decoupling at each TFT header
place(*CD, "C4", "100nF", 30 * G, 93 * G, -90, {"1": "GND", "2": "+3V3"})
place(*CB, "C3", "10uF", 42 * G, 93 * G, -90, {"1": "GND", "2": "+3V3"})
place(*CD, "C6", "100nF", 230 * G, 472 * G, -90, {"1": "+3V3", "2": "GND"})
place(*CB, "C5", "10uF", 218 * G, 472 * G, -90, {"1": "+3V3", "2": "GND"})
# battery inputs and dividers (stay next to the XT30s, only ADC0/ADC1 leave this corner)
place(*XT, "J6", "BAT1 XT30", 65.3, 38.2, -90, {"2": "BAT1_RAW"})
place(*XT, "J7", "BAT2 XT30", 65.3, 52.8, -90, {"2": "BAT2_RAW"})
x0 = 51.64
place(*RV, "R1", "97.7k", x0, 33.2, 0, {"1": "VS1", "2": "BAT1_RAW"})
place(*RV, "R2", "9.77k", x0 - 12.7, 33.2, 0, {"1": "GND", "2": "VS1"})
place(*CD, "C1", "1uF", x0, 36.0, -90, {"1": "VS1", "2": "GND"})
place(*RV, "R5", "10k", x0, 30.4, 90, {"1": "VS1", "2": "ADC0"})
place(*RV, "R3", "97.7k", x0, 47.8, 0, {"1": "VS2", "2": "BAT2_RAW"})
place(*RV, "R4", "9.77k", x0 - 12.7, 47.8, 0, {"1": "GND", "2": "VS2"})
place(*CD, "C2", "1uF", x0, 50.6, -90, {"1": "VS2", "2": "GND"})
place("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "R6", "10k", x0 + 0.7, 43.7, 0, {"1": "VS2", "2": "ADC1"})
for ref, (hx, hy) in {"H1": (45, 25), "H2": (45, 122)}.items():
    place("MountingHole", "MountingHole_3.2mm_M3", ref, "M3", hx, hy, 0, {}, False)

outline = [(0, 0), (20, 0), (27, 7), (57.3, 7), (78.4, 28.2), (78.4, 118.8), (57.3, 140), (27, 140), (20, 147), (0, 147)]
def seg(layer, a, c, w=0.1):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(P(*a)); s.SetEnd(P(*c))
    s.SetLayer(layer); s.SetWidth(FromMM(w)); b.Add(s)
for i in range(len(outline)):
    seg(pcbnew.Edge_Cuts, outline[i], outline[(i + 1) % len(outline)])
def rect(x1, y1, x2, y2):
    for a, c in [((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))]:
        seg(pcbnew.F_Fab, a, c, 0.15)
rect(1.5, 14.5, 64.5, 50.5)      # TFT1 module
rect(1.5, 95.5, 64.5, 131.5)     # TFT2 module
rect(54.3, 64.6, 76.8, 82.7)     # C3 SuperMini
rect(11.5, 78.9, 39.5, 95.0)     # ADS1115 body
rect(24.5, 57.5, 39.0, 71.5)     # BMP280 body
def text(s, x, y, size=1.0, layer=pcbnew.F_SilkS, mirror=False):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); t.SetTextThickness(FromMM(size * 0.15))
    if mirror: t.SetMirrored(True)
    b.Add(t)
text("TFT 1", 30, 46.5, 1.2)
text("TFT 2 (rotated 180)", 37, 135.5, 1.2)
text("ESP32-C3 SuperMini  USB >", 64, 86.0)
text("ADS1115 solder low", 25, 96.8)
text("BMP280", 31, 55.8)
text("BAT1", 58.5, 27.5)
text("BAT2", 58.5, 57.5)
text("BRACU Duburi Dashboard C3 1-layer", 39, 138.0, 1.0, pcbnew.B_SilkS, True)
pcbnew.SaveBoard(OUT, b)
print("saved", sorted(nets))
