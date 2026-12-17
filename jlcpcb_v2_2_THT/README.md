# Duburi Dashboard v2.2 THT (all through-hole)

Same circuit and size as v2.1, but **no SMD parts**. Everything is through-hole, so JLCPCB can assemble all of it (THT assembly) or you can hand-solder.

Changes from v2.1:
- C3–C6 (10uF, 100nF) are now leaded MLCC caps, P=2.54 mm (they fit under the TFT on 8.5 mm sockets).
- R7, R8 (33R) are now small 1/8W axial resistors, flat.
- R1/R3 = 100k and R2/R4 = 10k (ratio still 11, so firmware does not change).
- R5/R6 = 10k.

JLCPCB upload:
1. Gerber: `Duburi_Dashboard_v2_2_THT_JLCPCB_gerbers.zip`
2. PCB Assembly ON, Top side.
3. BOM: `BOM_JLCPCB.csv`, CPL: `CPL_JLCPCB.csv` (22 parts).
4. In the preview, check every part sits on its holes (THT parts can show rotated; fix with rotate/move).

Test points TP1–TP4 are just holes, no part.

## Battery connectors and BMP280 I2C (2026-12-17)
- Both XT30s are on the ESP32 USB edge (right side): BAT1 (J6) just above the ESP32, BAT2 (J7) just below it, the same distance from the USB port. Each 100k divider resistor sits next to its connector.
- The BMP280 SDA/SCL run on their own traces straight to the ESP32 pins (D21 SDA, D22 SCL). They meet the ADS1115 lines only inside the ESP32 pad.
- The back logo moved to the pad-free area under TFT1.
- Board outline: the two small tabs on the left (next to TFT1 and under the old logo) are cut off; the top and bottom edges are now straight (board 78.4 x 133 mm).
- Front logo moved to the middle of the top edge (visible above TFT1).
- Same changes on v2.1 (`jlcpcb/`).

Rebuild: `make_board_v2_2.py` -> `route3.py` -> `apply3.py` -> `fixsilk3.py` -> `add_logo.py` -> `bmp_plan.py` -> `bmp_apply_text.py` -> `route_bmp.py` -> `fix_starved.py` (all in `scripts/`).
