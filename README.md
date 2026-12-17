<p align="center"><img src="docs/duburi_logo.png" alt="BRACU Duburi" width="420"></p>

# BRACU Duburi – Dashboard PCB

ESP32 board that monitors two 4S packs through an ADS1115, reads hull pressure from a BMP280 and shows everything on two 2.0" ST7789 TFTs.

![v2 top and bottom](docs/v2_fixed_top_bottom.png)

## Folders

| Folder | What is inside |
|---|---|
| `kicad/Duburi_Dashboard_v2_1_KiCad.zip` | Same v2.1 KiCad project as one zip: download, unzip, open the `.kicad_pro` |
| `hardware/duburi_dashboard_v2_1/` | Current KiCad 7 project, v2.1 (2 layers, 78.4 × 147 mm). Battery 2 goes to ADS1115 A2 |
| `hardware/duburi_dashboard_v1/` | First 2-layer version, kept for comparison |
| `jlcpcb/` | Files to upload to JLCPCB: Gerber zip, BOM and CPL for SMT parts, full hand-solder BOM |
| `docs/` | Team logo, v1 review with marked faults, v2 render, 3D viewer (`docs/3d/index.html`) |
| `scripts/` | Python (KiCad pcbnew API) scripts that place, route, pour and check the board |

## Ordering at JLCPCB

1. Upload `jlcpcb/Duburi_Dashboard_v2_1_JLCPCB_gerbers.zip`.
2. Settings: 2 layers, FR-4, 1.6 mm, 1 oz copper, any color, HASL (lead-free fine). Minimum track and gap are 0.4 mm and minimum hole is 0.4 mm, so the cheapest process works.
3. Board is larger than 100 × 100 mm, so it does not get the lowest promo price.
4. Optional SMT assembly (top side only): upload `BOM_JLCPCB.csv` and `CPL_JLCPCB.csv`. Only R7, R8, C3–C6 are SMD; all are JLCPCB Basic parts. Everything else is through-hole and hand-soldered (`BOM_full_hand_solder.csv`).
5. Check part placement in JLCPCB's preview before paying.

## v2.1

Same board as v2 with battery 2 moved from ADS1115 A1 to A2 to match `dashboard9_A2`. R5/R6 are 10k.

## v2 changes from v1

See `docs/v1_review_marked.png` for the 10 marked faults.

- Bottom layer is an unbroken GND plane; signals moved to the top layer.
- Clearance raised to 0.4 mm, proximity-aware routing, no stacked top/bottom traces.
- Track widths: 3V3 0.8 mm, battery raw 0.6 mm, signals 0.4 mm.
- 33 Ω series resistors on SCK (R7) and MOSI (R8) near the ESP32.
- 10 µF + 100 nF at each TFT socket.
- Test points: GND, 3V3, VS1, VS2.
- GND stitching vias; analog filter kept away from SPI.
- BRACU Duburi logo on the silkscreen: large on the bottom, small on the front bottom-left tab.
- Divider and filter resistors lie flat (1/4 W, 10.16 mm pitch) so they clear the TFT and ESP32 above.

Controlled impedance is not needed: 40 MHz SPI over ≤ 150 mm is electrically short. The solid reference plane and series termination are what matter.

## Pins (firmware unchanged)

SPI shared by both TFTs: SCK 18, MOSI 23, RST 16, DC 4, CS1 5, CS2 17.
I2C: SDA 21, SCL 22. ADS1115 A0 = BAT1 (SBC), A2 = BAT2 (THRUSTERS), ADDR to GND (0x48). Firmware: `firmware/dashboard9_A2/`.

## Before ordering, check

- XT30 polarity: round pad is +, square pad is − and not connected (ground comes only through the Pi USB).
- XT30 position: both on the ESP32 USB edge, BAT1 above the ESP32 and BAT2 below it.
- ESP32 header row spacing is 25.4 mm on your DevKit.
- TFT pin order: GND, VCC, SCL, SDA, RES, DC, CS, BLK.
- R5/R6: 10k (limits fault current into the ADS1115).
- Recalibrate `V_GAIN` after assembly.

## Pixhawk version
A 138 x 131.5 mm board with a cutout for a Pixhawk 2.4.8 in the middle, TFTs on both sides, ESP32/ADS1115/BMP280 along the bottom. Files: `hardware/duburi_dashboard_pixhawk/`, `jlcpcb_pixhawk/`, `kicad/Dashboard_Pixhawk_KiCad.zip`.
