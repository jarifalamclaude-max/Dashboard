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
