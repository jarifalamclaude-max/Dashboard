# dashboard8_dual_tft (ESP32 DevKit V1)

![preview](preview.png)

Two 2.0" ST7789 TFTs in portrait on the Dashboard v2 PCB.

- **TFT1 HULL:** BMP280 pressure (inHg + hPa), change since start, temperature-compensated change (leak check), air temp, 2 minute trend.
- **TFT2 POWER:** SBC battery (ADS1115 A0) and THRUSTERS battery (A1): voltage, V/cell, % gauge, MIN since boot, GOOD / LOW / CRITICAL.
- **Start:** Duburi logo splash on both screens at the same time (~3.5 s) while the pressure baseline is taken.

Pins: SPI SCK 18, MOSI 23, DC 4, RST 16, CS1 5, CS2 17. I2C SDA 21, SCL 22.

Libraries: LovyanGFX, Adafruit BMP280, Adafruit ADS1X15. Board: ESP32 Dev Module.

Serial (115200): `r` = new pressure baseline, `m` = reset battery MIN.

Settings at the top of the sketch: `TFT_INVERT`, `TFT_RGB_ORDER`, `TFT1_ROT` / `TFT2_ROT` (0 or 2), `TFT_SPI_HZ`, battery cell count (`batt[]`), `R1_OHM` / `R2_OHM`, leak thresholds.
