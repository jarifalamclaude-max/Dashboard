# Duburi Dashboard, Pixhawk version (2 layers, all THT)

Board 138 x 131.5 mm with a 55.8 x 86.2 mm cutout in the middle for a **Pixhawk 2.4.8** (82.2 x 51.8 mm + 2 mm all round).

Layout:
- TFT1 left, TFT2 right of the Pixhawk, standing (header at the bottom of each module).
- ESP32 DevKit V1 bottom-left, USB on the left edge. ADS1115 bottom-centre, BMP280 bottom-right.
- BAT2 XT30 on the left edge (ESP32 side), BAT1 XT30 on the right edge, mirrored at the same height; each 100k/10k divider sits next to its connector.
- 4 x M3 holes. No tracks on the thin strip above the Pixhawk.

Same circuit as Dashboard v2.2 THT. BMP280 SDA/SCL run on their own traces straight to the ESP32 pins (D21, D22) and meet the ADS1115 lines only inside the ESP32 pad.

Firmware: same pins and divider ratio (11). The TFTs are turned 90 degrees compared with v2.x, so change `setRotation` by one step for each screen.

JLCPCB upload: `Dashboard_Pixhawk_Gerber.zip`; PCB Assembly, top side, `Dashboard_Pixhawk_BOM.csv` + `Dashboard_Pixhawk_CPL.csv` (22 parts). Check the THT parts sit on their holes in the preview.

Rebuild (scripts/): `make_board_pixhawk.py` -> `route3_pix.py` -> `apply3_pix.py` -> `drop_bad_vias.py` -> `fixsilk_auto.py` -> `add_logo_pix.py` -> `bmp_plan_pix.py` -> `bmp_apply_text.py` -> `route_bmp_pix.py` -> `fix_starved.py`. Board geometry is in `pixcfg.py`.
