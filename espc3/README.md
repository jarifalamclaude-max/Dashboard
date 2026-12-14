<p align="center"><img src="../docs/duburi_logo.png" alt="BRACU Duburi" width="380"></p>

# BRACU Duburi Dashboard – ESP32-C3, single layer

Same job as the main board (two battery voltages through an ADS1115, BMP280 pressure, two 2.0" ST7789 TFTs), redrawn around an **ESP32-C3 SuperMini** so it fits on **one copper layer with no jumpers**.

![top and bottom](c3_single_layer_top_bottom.png)

## Files

| File | What it is |
|---|---|
| `Duburi_Dashboard_C3_1layer_JLCPCB_gerbers.zip` | Upload this to JLCPCB |
| `Duburi_Dashboard_C3_1layer_KiCad.zip` | KiCad 7 project (unzip, open the `.kicad_pro`) |
| `duburi_dashboard_c3.kicad_pcb` / `.kicad_pro` | Same project, loose files |
| `BOM_C3_hand_solder.csv` | Parts list (all through-hole) |
| `firmware/c3_bmp280_oled/` | Arduino code: BMP280 (filtered) + SSD1306 OLED on I2C GPIO3 SDA / GPIO4 SCL, serial out for the Pi |
| `print/` | Make it at home: toner-transfer PDF (1:1, no mirror), placement guide, step-by-step guide |
| `make_board_c3.py`, `route4.py`, `apply4.py`, `fixsilk_c3.py` | Scripts that place, route and check the board |

## Ordering at JLCPCB

- Layers: **1**, FR-4, 1.6 mm, 1 oz, HASL. Copper is on the bottom; all parts go on the top.
- Track 0.25 mm, clearance 0.2 mm, so the standard process is fine.
- Board is 78.4 × 147 mm (same outline and M3 holes as the main board).
- No SMT assembly: every part is through-hole.

## Pins (firmware must use these)

| Signal | ESP32-C3 GPIO |
|---|---|
| TFT SCK (both) | 4 |
| TFT MOSI (both) | 3 |
| TFT RST (both) | 2 |
| TFT DC (both) | 1 |
| TFT1 CS | 0 |
| TFT2 CS | 10 |
| I2C SCL (BMP280 + ADS1115) | 20 |
| I2C SDA (BMP280 + ADS1115) | 21 |

```cpp
#define TFT_SCK   4
#define TFT_MOSI  3
#define TFT_RST   2
#define TFT_DC    1
#define TFT1_CS   0
#define TFT2_CS  10
#define I2C_SCL  20
#define I2C_SDA  21
// Wire.begin(I2C_SDA, I2C_SCL);
// TFT2 is mounted turned 180 degrees: use setRotation() 2 steps away from TFT1.
```

GPIO 20/21 are the UART0 pins. Use USB CDC for `Serial` (Arduino: "USB CDC On Boot: Enabled").
GPIO 21 toggles briefly at boot (ROM log); the I2C devices ignore it.

## Why it fits on one layer

- SuperMini pin order (GND, 3V3, 4, 3, 2, 1, 0) matches the TFT pin order (GND, VCC, SCK, MOSI, RST, DC, CS), so the SPI bus runs as a flat ribbon TFT1 → ESP → TFT2.
- TFT2 is turned 180° so its pin order matches the ribbon coming from the other side.
- TFT **BLK is not connected** (most ST7789 modules pull it up, backlight on). Check yours.
- ADS1115 ADDR is tied to GND (address 0x48). BMP280 SDO/CSB are left open (module resistors give I2C at 0x76).
- Battery dividers sit next to the XT30s; only the low-current ADC lines travel across the board.

## Check before ordering

- SuperMini row spacing is 15.24 mm and the pin order matches your board's silkscreen.
- XT30 polarity: round pad is +, square pad is − and not connected.
- TFT BLK pull-up on your module (backlight should light with BLK open).
- Recalibrate `V_GAIN` after assembly. No 33 Ω series resistors on this board; if the TFTs show noise, lower the GPIO drive strength or the SPI clock.
