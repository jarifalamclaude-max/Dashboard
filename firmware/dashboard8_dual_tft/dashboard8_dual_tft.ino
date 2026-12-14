/* ==========================================================================
 *  dashboard8_dual_tft  -  BRACU Duburi AUV dashboard
 *  ESP32 DevKit V1 + 2x ST7789 2.0" (240x320, portrait) + BMP280 + ADS1115
 *
 *  TFT1 : HULL   - pressure, change since start, air temp, 2 min trend
 *  TFT2 : POWER  - SBC battery (ADS A0) and THRUSTERS battery (ADS A1)
 *  Start: Duburi logo splash, dui screen e eki shomoy (~3.5 s)
 *
 *  Pins (Dashboard v2 PCB):
 *    SPI (dui TFT e common) : SCK 18, MOSI 23, DC 4, RST 16
 *    TFT1 CS 5  |  TFT2 CS 17  |  BLK -> 3V3 (board e)
 *    I2C (BMP280 + ADS1115) : SDA 21, SCL 22
 *
 *  Libraries (Library Manager):
 *    LovyanGFX (lovyan03), Adafruit BMP280, Adafruit ADS1X15
 *  Board: "ESP32 Dev Module".  Serial monitor 115200.
 *  Serial commands:  r = pressure baseline abar nao   m = battery MIN reset
 *
 *  BMP280 er filter tomar dashboard7 er motoi:
 *  forced mode -> 15 sample trimmed mean (3+3 bad) -> EMA -> deadband.
 * ========================================================================== */

#define LGFX_USE_V1
#include <Arduino.h>
#include <Wire.h>
#include <LovyanGFX.hpp>
#include <Adafruit_BMP280.h>
#include <Adafruit_ADS1X15.h>
#include "duburi_logo.h"

// ---------------------------------------------------------------------------
//  Switch / setting
// ---------------------------------------------------------------------------
#define ENABLE_BARO   1        // 0 = BMP280 bondho (sudhu battery)
#define VBAT_DEBUG    0        // 1 = protibar A0/A1 er mV serial e

// Display
constexpr int      PIN_SCK  = 18;
constexpr int      PIN_MOSI = 23;
constexpr int      PIN_DC   = 4;
constexpr int      PIN_RST  = 16;
constexpr int      PIN_CS1  = 5;     // TFT1 = HULL
constexpr int      PIN_CS2  = 17;    // TFT2 = POWER
constexpr uint32_t TFT_SPI_HZ = 40000000;  // screen e daag/garbage ashle 27000000 koro
constexpr bool     TFT_INVERT    = true;   // rong ulta (negative) dekhale false koro
constexpr bool     TFT_RGB_ORDER = false;  // lal-neel ulta hole true koro
constexpr uint8_t  TFT1_ROT = 0;           // portrait. Ulta lagle 2 dao
constexpr uint8_t  TFT2_ROT = 0;

// I2C
constexpr int      PIN_SDA = 21;
constexpr int      PIN_SCL = 22;

// Splash
constexpr uint32_t SPLASH_MS     = 3500;   // kompokkhe eto khon logo
constexpr uint32_t SPLASH_MAX_MS = 9000;   // calibration er jonno sorbochcho

// ---------------------------------------------------------------------------
//  Colours (0xRRGGBB, uint32_t rakhte hobe: int dile LovyanGFX RGB565 dhore)
// ---------------------------------------------------------------------------
constexpr uint32_t C_BG     = 0x06121Fu;
constexpr uint32_t C_CARD   = 0x0E2236u;
constexpr uint32_t C_EDGE   = 0x1D3B57u;
constexpr uint32_t C_TRACK  = 0x183550u;
constexpr uint32_t C_TEXT   = 0xE6F1FBu;
constexpr uint32_t C_MUTED  = 0x7F9BB5u;
constexpr uint32_t C_DIM    = 0x3A5670u;
constexpr uint32_t C_CYAN   = 0x22D3EEu;
constexpr uint32_t C_TEAL   = 0x14B8A6u;
constexpr uint32_t C_GREEN  = 0x22C55Eu;
constexpr uint32_t C_AMBER  = 0xF59E0Bu;
constexpr uint32_t C_RED    = 0xEF4444u;
constexpr uint32_t C_WHITE  = 0xFFFFFFu;
constexpr uint32_t C_SPL_TOP = 0x0A2A43u;
constexpr uint32_t C_SPL_BOT = 0x031220u;

// Arduino IDE function er prototype upore boshay, tai struct gulo ekdom upore
struct Chip { const char* text; uint32_t bg; uint32_t fg; };
struct Battery {
  const char* name;
  uint8_t     ch;           // ADS channel
  uint8_t     cellsCfg;     // 0 = nije bujhe nibe (connect howar shomoy)
  float       gain;         // Vbat = Vads * ratio * gain + offset
  float       offset;
  float       v;            // filtered volt
  float       vMin;
  uint8_t     cells;
  bool        present;
};

// ===========================================================================
//  Display: ekta LovyanGFX device, dui ta CS nije control kori.
//  sel = 1 -> TFT1, 2 -> TFT2, 3 -> dutoi (splash eki shathe dui screen e)
// ===========================================================================
constexpr uint8_t SEL_TFT1 = 1, SEL_TFT2 = 2, SEL_BOTH = 3;

class Panel_DualST7789 : public lgfx::Panel_ST7789 {
public:
  uint8_t sel = SEL_BOTH;
protected:
  void init_cs(void) override {
    pinMode(PIN_CS1, OUTPUT); digitalWrite(PIN_CS1, HIGH);
    pinMode(PIN_CS2, OUTPUT); digitalWrite(PIN_CS2, HIGH);
  }
  void cs_control(bool level) override {
    if (level) { lgfx::gpio_hi(PIN_CS1); lgfx::gpio_hi(PIN_CS2); return; }
    if (sel & SEL_TFT1) lgfx::gpio_lo(PIN_CS1);
    if (sel & SEL_TFT2) lgfx::gpio_lo(PIN_CS2);
  }
};

class LGFX : public lgfx::LGFX_Device {
  Panel_DualST7789 _panel;
  lgfx::Bus_SPI    _bus;
public:
  LGFX(void) {
    {
      auto c = _bus.config();
      c.spi_host    = SPI3_HOST;          // ESP32 VSPI
      c.spi_mode    = 0;
      c.freq_write  = TFT_SPI_HZ;
      c.freq_read   = 16000000;
      c.spi_3wire   = false;
      c.use_lock    = true;
      c.dma_channel = SPI_DMA_CH_AUTO;
      c.pin_sclk    = PIN_SCK;
      c.pin_mosi    = PIN_MOSI;
      c.pin_miso    = -1;
      c.pin_dc      = PIN_DC;
      _bus.config(c);
      _panel.setBus(&_bus);
    }
    {
      auto c = _panel.config();
      c.pin_cs          = -1;             // CS nije control kori (upore)
      c.pin_rst         = PIN_RST;        // dui screen er RST eki pin
      c.pin_busy        = -1;
      c.panel_width     = 240;
      c.panel_height    = 320;
      c.offset_x        = 0;
      c.offset_y        = 0;
      c.offset_rotation = 0;
      c.readable        = false;
      c.invert          = TFT_INVERT;
      c.rgb_order       = TFT_RGB_ORDER;
      c.dlen_16bit      = false;
      c.bus_shared      = false;
      _panel.config(c);
    }
    setPanel(&_panel);
  }
  Panel_DualST7789& dual() { return _panel; }
};

LGFX         tft;
LGFX_Sprite  spr(&tft);        // card gulo ei sprite e eke ekbare pathai (flicker nai)

void selectScreen(uint8_t s) {
  tft.waitDisplay();
  tft.dual().sel = s;
  // setRotation oi screen e MADCTL pathay ar address cache clear kore
  tft.setRotation(s == SEL_TFT2 ? TFT2_ROT : TFT1_ROT);
}

bool sprBegin(int w, int h) {
  if (spr.getBuffer() && spr.width() == w && spr.height() == h) return true;
  spr.deleteSprite();
  spr.setColorDepth(16);
  if (spr.createSprite(w, h)) return true;
  spr.setColorDepth(8);                       // memory kom thakle 8-bit
  return spr.createSprite(w, h) != nullptr;
}

// ---------- drawing helpers (sprite e) ----------
void txt(const char* s, int x, int y, const lgfx::IFont* f, uint32_t col, textdatum_t d) {
  spr.setFont(f);
  spr.setTextColor(col);
  spr.setTextDatum(d);
  spr.drawString(s, x, y);
}

void cardBg(uint32_t accent) {
  int w = spr.width(), h = spr.height();
  spr.fillScreen(C_BG);
  spr.fillSmoothRoundRect(0, 0, w, h, 10, C_EDGE);
  spr.fillSmoothRoundRect(1, 1, w - 2, h - 2, 9, C_CARD);
  spr.fillSmoothRoundRect(0, 10, 4, h - 20, 2, accent);
}

// pill: dan diker x (right) dile nijer width nije hisab kore
int pill(const char* s, int right, int cy, uint32_t bg, uint32_t fg) {
  spr.setFont(&fonts::Font2);
  int w = spr.textWidth(s) + 16, h = 20;
  int x = right - w;
  spr.fillSmoothRoundRect(x, cy - h / 2, w, h, h / 2, bg);
  txt(s, x + w / 2, cy + 1, &fonts::Font2, fg, textdatum_t::middle_center);
  return x;
}

void degreeC(int xRight, int cy, uint32_t col, const lgfx::IFont* f) {
  // "C" ar tar age chhoto gol (font e ° nai)
  spr.setFont(f);
  int cw = spr.textWidth("C");
  txt("C", xRight, cy, f, col, textdatum_t::middle_right);
  spr.drawCircle(xRight - cw - 5, cy - 7, 3, col);
}

// ===========================================================================
//  BMP280  (tomar dashboard7 er filter, kintu atke thake na)
// ===========================================================================
constexpr float    HPA_TO_INHG = 0.0295300f;
constexpr uint8_t  N           = 15;        // moving window
constexpr uint8_t  TRIM        = 3;         // boro/choto 3 ta bad
constexpr uint16_t SAMPLE_MS   = 200;       // 5 sample/sec
constexpr uint16_t SHOW_MS     = 1000;      // display update
constexpr float    DEADBAND    = 0.003f;    // inHg (~0.1 hPa)
constexpr float    ALPHA       = 0.30f;     // EMA (choto = beshi smooth)

// Leak check: temperature er karone pressure bare (gas law). Sheta bad diye
// je baki thake (temp-comp change), sheta bere gele hull e pani/leak shondeho.
constexpr float    LEAK_WARN_HPA  = 2.0f;   // "CHECK"
constexpr float    LEAK_ALARM_HPA = 5.0f;   // "LEAK?"

constexpr uint8_t  WARMUP_N   = 10;
constexpr uint8_t  CAL_N      = 30;
constexpr uint16_t BARO_RETRY_MS = 3000;
constexpr uint8_t  MAX_BAD    = 10;
constexpr uint8_t  HIST_N     = 120;        // 2 minute trend (1 point/s)

enum BaroState : uint8_t { B_OFF, B_NONE, B_WARMUP, B_CAL, B_RUN };

Adafruit_BMP280 bmp;
BaroState bState = B_NONE;
uint8_t   bmpAddr = 0x76;
uint32_t  bTimer = 0, lastSample = 0, lastBaroRetry = 0;
uint8_t   bCount = 0, bTries = 0, badSamples = 0;
float     calBuf[CAL_N];
float     win[N];
uint8_t   wIdx = 0;
float     baseline = 0, pEma = 0, tEma = 0, tBase = 0, tLast = 0;
float     dRawInHg = 0, dCompHpa = 0;
float     hist[HIST_N];
uint8_t   histCount = 0, histHead = 0;
bool      baroFresh = false;               // notun value ache -> TFT1 redraw

bool sample(float &hPa, float &tC) {
  // Sensor sara na dile takeForcedMeasurement() chirokal wait kore. Age check.
  Wire.beginTransmission(bmpAddr);
  if (Wire.endTransmission() != 0) return false;
  if (!bmp.takeForcedMeasurement()) return false;
  tC  = bmp.readTemperature();
  hPa = bmp.readPressure() * 0.01f;
  return !isnan(hPa) && !isnan(tC) && hPa >= 300.0f && hPa <= 1100.0f;
}

float trimmedMean(const float *src, uint8_t n, uint8_t trim) {
  float a[30];
  memcpy(a, src, n * sizeof(float));
  for (uint8_t i = 1; i < n; i++) {
    float k = a[i]; int8_t j = i - 1;
    while (j >= 0 && a[j] > k) { a[j + 1] = a[j]; j--; }
    a[j + 1] = k;
  }
  float s = 0;
  for (uint8_t i = trim; i < n - trim; i++) s += a[i];
  return s / (n - 2 * trim);
}

void baroStart() {
  if (!ENABLE_BARO) { bState = B_OFF; return; }
  if (bmp.begin(0x76))      bmpAddr = 0x76;
  else if (bmp.begin(0x77)) bmpAddr = 0x77;
  else {
    bState = B_NONE; lastBaroRetry = millis();
    Serial.println(F("BMP280 pawa jayni (SDA 21, SCL 22) - 3 s por por abar khujbo"));
    return;
  }
  // FORCED mode: self-heating kom. Filter software e
  bmp.setSampling(Adafruit_BMP280::MODE_FORCED,
                  Adafruit_BMP280::SAMPLING_X2,
                  Adafruit_BMP280::SAMPLING_X16,
                  Adafruit_BMP280::FILTER_OFF,
                  Adafruit_BMP280::STANDBY_MS_1);
  bState = B_WARMUP; bCount = 0; bTimer = millis();
  Serial.print(F("BMP280 @0x")); Serial.println(bmpAddr, HEX);
}

void recalibrate() {
  if (bState == B_RUN) { bState = B_WARMUP; bCount = 0; bTimer = millis(); }
}

// 0..1 calibration kototuku holo (splash er progress bar er jonno)
float baroProgress() {
  switch (bState) {
    case B_WARMUP: return 0.25f * bCount / WARMUP_N;
    case B_CAL:    return 0.25f + 0.75f * bCount / CAL_N;
    default:       return 1.0f;               // RUN, NONE, OFF: ar wait nai
  }
}

void baroTick(uint32_t now) {
  switch (bState) {
    case B_OFF: return;

    case B_NONE:
      if (now - lastBaroRetry >= BARO_RETRY_MS) { lastBaroRetry = now; baroStart(); }
      return;

    case B_WARMUP: {                          // prothom 10 ta fele dei
      if (now - bTimer < 100) return;
      bTimer = now;
      float p, t; sample(p, t);
      if (++bCount >= WARMUP_N) { bState = B_CAL; bCount = 0; bTries = 0; }
      return;
    }

    case B_CAL: {                             // 30 ta valid sample -> baseline
      if (now - bTimer < 100) return;
      bTimer = now;
      float p, t;
      if (sample(p, t)) { calBuf[bCount++] = p; tLast = t; }
      if (bCount >= CAL_N) {
        baseline = trimmedMean(calBuf, CAL_N, 6);
        memcpy(win, calBuf + (CAL_N - N), N * sizeof(float));
        wIdx = 0; pEma = baseline; tEma = tLast; tBase = tEma;
        dRawInHg = 0; dCompHpa = 0; histCount = 0; histHead = 0; badSamples = 0;
        lastSample = now;
        bState = B_RUN; baroFresh = true;
        Serial.print(F("Baseline: ")); Serial.print(baseline * HPA_TO_INHG, 3);
        Serial.print(F(" inHg  @ ")); Serial.print(tBase, 1); Serial.println(F(" C"));
      } else if (++bTries >= 100) {
        Serial.println(F("BMP280 read fail - abar cheshta hobe"));
        bState = B_NONE; lastBaroRetry = now;
      }
      return;
    }

    case B_RUN: {
      if (now - lastSample < SAMPLE_MS) return;
      lastSample = now;
      float p, t;
      if (sample(p, t)) {
        badSamples = 0;
        win[wIdx] = p; wIdx = (wIdx + 1) % N;
        tEma += ALPHA * (t - tEma);
      } else if (++badSamples >= MAX_BAD) {
        Serial.println(F("BMP280 harie geche - abar khojchi"));
        bState = B_NONE; lastBaroRetry = now; baroFresh = true;
      }
      return;
    }
  }
}

// proti second e ekbar: EMA, change, trend
void baroUpdate() {
  if (bState != B_RUN) return;
  pEma += ALPHA * (trimmedMean(win, N, TRIM) - pEma);

  dRawInHg = (pEma - baseline) * HPA_TO_INHG;
  if (fabs(dRawInHg) < DEADBAND) dRawInHg = 0;

  // gas law: P/T shoman thakar kotha (hull er bhetor air er volume fixed)
  float pExpect = baseline * (tEma + 273.15f) / (tBase + 273.15f);
  dCompHpa = pEma - pExpect;

  hist[histHead] = dCompHpa;
  histHead = (histHead + 1) % HIST_N;
  if (histCount < HIST_N) histCount++;
  baroFresh = true;
}

// ===========================================================================
//  Battery: ADS1115  (A0 = SBC, A1 = THRUSTERS)
// ===========================================================================
Adafruit_ADS1115 ads;

constexpr uint8_t  ADS_ADDR   = 0x48;       // ADDR -> GND
constexpr float    ADS_LSB_V  = 0.000125f;  // GAIN_ONE (+-4.096V): gain bodlale etao
constexpr float    R1_OHM     = 97700.0f;   // top    (multimeter e mapa)
constexpr float    R2_OHM     = 9770.0f;    // bottom (multimeter e mapa)
const float        V_RATIO    = (R1_OHM + R2_OHM) / R2_OHM;

constexpr uint8_t  V_N        = 12;         // burst
constexpr uint8_t  V_TRIM     = 3;
constexpr float    V_ALPHA    = 0.40f;
constexpr uint16_t V_SHOW_MS  = 1000;

constexpr float    V_PRESENT  = 2.0f;       // er niche = battery lagano nai
constexpr float    CELL_LOW   = 3.50f;      // V/cell
constexpr float    CELL_CRIT  = 3.30f;
constexpr float    CELL_HIGH  = 4.25f;      // er upore: cell count bhul?


// cellsCfg: tomar pack koto S. 0 dile auto (khub khali battery te bhul hote pare)
Battery batt[2] = {
  { "SBC",       0, 4, 1.000f, 0.0f, NAN, NAN, 0, false },
  { "THRUSTERS", 1, 4, 1.000f, 0.0f, NAN, NAN, 0, false },
};

bool     adsOk = false;
uint32_t vLast = 0;
uint8_t  vNext = 0;
bool     battFresh = false;

float vBurst(uint8_t ch) {
  int16_t a[V_N];
  for (uint8_t i = 0; i < V_N; i++) a[i] = ads.readADC_SingleEnded(ch);
  for (uint8_t i = 1; i < V_N; i++) {
    int16_t k = a[i]; int8_t j = i - 1;
    while (j >= 0 && a[j] > k) { a[j + 1] = a[j]; j--; }
    a[j + 1] = k;
  }
  int32_t s = 0;
  for (uint8_t i = V_TRIM; i < V_N - V_TRIM; i++) s += a[i];
  return ((float)s / (V_N - 2 * V_TRIM)) * ADS_LSB_V;   // pin e volt
}

bool adsStart() {
  if (!ads.begin(ADS_ADDR)) return false;
  ads.setGain(GAIN_ONE);
  ads.setDataRate(RATE_ADS1115_250SPS);
  return true;
}

void readBattery(Battery &b) {
  float vAds = vBurst(b.ch);
  float vb = vAds * V_RATIO * b.gain + b.offset;
#if VBAT_DEBUG
  Serial.printf("  A%u = %.3f mV\n", b.ch, vAds * 1000.0f);
#endif
  bool nowPresent = vb > V_PRESENT;
  if (nowPresent && !b.present) {             // notun connect: fresh start
    b.v = vb; b.vMin = vb;
    b.cells = b.cellsCfg ? b.cellsCfg : (uint8_t)constrain((int)ceilf(vb / 4.25f), 1, 8);
  } else {
    b.v = isnan(b.v) ? vb : b.v + V_ALPHA * (vb - b.v);
  }
  b.present = nowPresent;
  if (b.present && (isnan(b.vMin) || b.v < b.vMin)) b.vMin = b.v;
}

void battTick(uint32_t now) {
  // dui battery 500 ms por por: proti battery proti 1 s e
  if (now - vLast < V_SHOW_MS / 2) return;
  vLast = now;
  if (!adsOk) {
    if (vNext == 0) {
      adsOk = adsStart();
      if (adsOk) Serial.println(F("ADS1115 peyechi"));
      else Serial.println(F("ADS1115 0x48 e sara nai (VDD 3V3, SDA 21, SCL 22, ADDR GND)"));
    }
    vNext ^= 1;
    battFresh = true;
    return;
  }
  // ADS sara na dile readADC chirokal wait kore. Age dekhi ache kina.
  Wire.beginTransmission(ADS_ADDR);
  if (Wire.endTransmission() != 0) {
    adsOk = false; vNext = 0; battFresh = true;
    Serial.println(F("ADS1115 harie geche - abar khojchi"));
    return;
  }
  readBattery(batt[vNext]);
  vNext ^= 1;
  battFresh = true;
}

// LiPo per-cell (rest) -> %. Load e volt nambe, tai % tokhon kom dekhabe.
float lipoPct(float vc) {
  static const float V[] = {3.27f,3.61f,3.69f,3.71f,3.73f,3.75f,3.77f,3.79f,3.80f,3.82f,
                            3.84f,3.85f,3.87f,3.91f,3.95f,3.98f,4.02f,4.08f,4.11f,4.15f,4.20f};
  if (vc <= V[0]) return 0;
  if (vc >= V[20]) return 100;
  for (uint8_t i = 1; i <= 20; i++) {
    if (vc <= V[i]) return (i - 1) * 5 + 5 * (vc - V[i - 1]) / (V[i] - V[i - 1]);
  }
  return 100;
}

// ===========================================================================
//  UI  -  TFT1 HULL
// ===========================================================================

Chip hullStatus() {
  switch (bState) {
    case B_OFF:    return {"DISABLED",   C_DIM,   C_TEXT};
    case B_NONE:   return {"NO SENSOR",  C_AMBER, C_BG};
    case B_WARMUP:
    case B_CAL:    return {"CALIBRATING",C_CYAN,  C_BG};
    default: break;
  }
  if (dCompHpa >= LEAK_ALARM_HPA) return {"LEAK?", C_RED,   C_WHITE};
  if (dCompHpa >= LEAK_WARN_HPA)  return {"CHECK", C_AMBER, C_BG};
  return {"SEALED", C_GREEN, C_BG};
}

void drawHeader(const char* title, const char* sub, Chip c) {
  if (!sprBegin(240, 30)) return;
  spr.fillScreen(C_BG);
  txt(title, 10, 16, &fonts::FreeSansBold12pt7b, C_TEXT, textdatum_t::middle_left);
  spr.setFont(&fonts::FreeSansBold12pt7b);
  int tw = spr.textWidth(title);
  int px = pill(c.text, 234, 15, c.bg, c.fg);
  spr.setFont(&fonts::Font2);
  if (18 + tw + spr.textWidth(sub) < px - 6)            // jayga thakle tobei
    txt(sub, 18 + tw, 17, &fonts::Font2, C_MUTED, textdatum_t::middle_left);
  spr.drawFastHLine(8, 29, 224, C_EDGE);
  spr.pushSprite(0, 0);
}

void drawHull(bool blink) {
  Chip st = hullStatus();
  drawHeader("HULL", "BMP280", st);
  bool live = (bState == B_RUN);
  char b1[40], b2[32];

  // ---- card A: pressure ----
  if (sprBegin(232, 104)) {
    cardBg(live ? C_CYAN : C_DIM);
    txt("PRESSURE", 14, 14, &fonts::Font2, C_MUTED, textdatum_t::middle_left);
    if (live) dtostrf(pEma * HPA_TO_INHG, 5, 2, b1); else strcpy(b1, "--.--");
    txt(b1, 170, 52, &fonts::Font7, live ? C_TEXT : C_DIM, textdatum_t::middle_right);
    txt("inHg", 178, 66, &fonts::FreeSansBold9pt7b, C_MUTED, textdatum_t::middle_left);
    if (live) { dtostrf(pEma, 7, 2, b2); strcat(b2, " hPa"); } else strcpy(b2, "waiting for sensor");
    txt(b2, 14, 90, &fonts::Font2, C_MUTED, textdatum_t::middle_left);
    if (live) {
      snprintf(b1, sizeof(b1), "base %.2f", baseline * HPA_TO_INHG);
      txt(b1, 218, 90, &fonts::Font2, C_DIM, textdatum_t::middle_right);
    }
    spr.pushSprite(4, 34);
  }

  // ---- card B: change ----
  if (sprBegin(232, 70)) {
    uint32_t sc = (st.bg == C_RED || st.bg == C_AMBER) ? st.bg : C_TEAL;
    if (st.bg == C_RED && !blink) sc = C_EDGE;              // alarm hole blink
    cardBg(live ? sc : C_DIM);
    txt("CHANGE SINCE START", 14, 14, &fonts::Font2, C_MUTED, textdatum_t::middle_left);
    if (live) {
      char sign = dRawInHg < 0 ? '-' : '+';
      dtostrf(fabs(dRawInHg), 5, 3, b2);
      snprintf(b1, sizeof(b1), "%c%s", sign, b2);
    } else strcpy(b1, "--");
    txt(b1, 176, 38, &fonts::FreeSansBold18pt7b, live ? C_TEXT : C_DIM, textdatum_t::middle_right);
    txt("inHg", 182, 42, &fonts::FreeSansBold9pt7b, C_MUTED, textdatum_t::middle_left);
    if (live) {
      float dc = dCompHpa * HPA_TO_INHG;
      snprintf(b1, sizeof(b1), "temp-comp %c%.3f inHg", dc < 0 ? '-' : '+', fabs(dc));
      txt(b1, 14, 58, &fonts::Font2, (st.bg == C_GREEN) ? C_MUTED : st.bg, textdatum_t::middle_left);
    }
    spr.pushSprite(4, 142);
  }

  // ---- card C: temperature + trend ----
  if (sprBegin(232, 100)) {
    cardBg(live ? C_TEAL : C_DIM);
    txt("AIR TEMP", 14, 14, &fonts::Font2, C_MUTED, textdatum_t::middle_left);
    if (live) {
      degreeC(218, 15, C_TEXT, &fonts::FreeSansBold12pt7b);
      spr.setFont(&fonts::FreeSansBold12pt7b);
      int cw = spr.textWidth("C") + 12;
      dtostrf(tEma, 4, 1, b1);
      txt(b1, 218 - cw, 15, &fonts::FreeSansBold12pt7b, C_TEXT, textdatum_t::middle_right);
    }
    // graph box
    const int gx = 14, gy = 32, gw = 204, gh = 60, mid = gy + gh / 2;
    spr.drawRoundRect(gx - 2, gy - 2, gw + 4, gh + 4, 4, C_EDGE);
    for (int x = gx; x < gx + gw; x += 6) spr.drawPixel(x, mid, C_DIM);   // zero line
    if (live && histCount > 1) {
      float span = 0.34f;                       // kompokkhe +-0.34 hPa (~0.01 inHg)
      for (uint8_t i = 0; i < histCount; i++) {
        float v = fabs(hist[(histHead + HIST_N - histCount + i) % HIST_N]);
        if (v * 1.2f > span) span = v * 1.2f;
      }
      int px = 0, py = 0;
      for (uint8_t i = 0; i < histCount; i++) {
        float v = hist[(histHead + HIST_N - histCount + i) % HIST_N];
        int x = gx + gw - 1 - (histCount - 1 - i) * gw / HIST_N;
        int y = mid - (int)(v / span * (gh / 2 - 2));
        y = constrain(y, gy, gy + gh - 1);
        spr.drawFastVLine(x, min(y, mid), abs(y - mid) + 1, C_TRACK);     // area
        if (i) spr.drawLine(px, py, x, y, C_CYAN);
        px = x; py = y;
      }
      spr.fillSmoothCircle(px, py, 2, C_CYAN);
      snprintf(b1, sizeof(b1), "+-%.3f", span * HPA_TO_INHG);
      txt(b1, gx + 3, gy + 2, &fonts::Font0, C_DIM, textdatum_t::top_left);
    } else {
      txt(bState == B_NONE ? "no data" : "collecting...", gx + gw / 2, mid, &fonts::Font2, C_DIM, textdatum_t::middle_center);
    }
    txt("2 MIN TREND", gx + gw - 3, gy + gh - 2, &fonts::Font0, C_DIM, textdatum_t::bottom_right);
    spr.pushSprite(4, 216);
  }
}

// ===========================================================================
//  UI  -  TFT2 POWER
// ===========================================================================
Chip battChip(const Battery &b, float &perCell) {
  perCell = (b.present && b.cells) ? b.v / b.cells : 0;
  if (!adsOk)              return {"ADC ERROR", C_AMBER, C_BG};
  if (!b.present)          return {"NO BATTERY", C_DIM,  C_TEXT};
  if (perCell > CELL_HIGH) return {"CHECK S",  C_AMBER, C_BG};
  if (perCell < CELL_CRIT) return {"CRITICAL", C_RED,   C_WHITE};
  if (perCell < CELL_LOW)  return {"LOW",      C_AMBER, C_BG};
  return {"GOOD", C_GREEN, C_BG};
}

void drawBatteryCard(const Battery &b, int y, bool blink) {
  if (!sprBegin(232, 138)) return;
  float pc;
  Chip st = battChip(b, pc);
  bool live = adsOk && b.present;
  uint32_t accent = live ? st.bg : C_DIM;
  if (st.bg == C_RED && !blink) accent = C_EDGE;
  cardBg(accent);
  if (st.bg == C_RED && blink) spr.drawRoundRect(1, 1, 230, 136, 9, C_RED);

  char s1[32], s2[32];
  int px = pill(st.text, 222, 18, st.bg, st.fg);
  // naam boro font e; pill er shathe dhakka lagle choto font
  const lgfx::IFont* nf = &fonts::FreeSansBold12pt7b;
  spr.setFont(nf);
  if (14 + spr.textWidth(b.name) > px - 8) nf = &fonts::FreeSansBold9pt7b;
  txt(b.name, 14, 18, nf, C_TEXT, textdatum_t::middle_left);
  spr.setFont(nf);
  int nw = spr.textWidth(b.name);
  snprintf(s1, sizeof(s1), "A%u", b.ch);
  spr.setFont(&fonts::Font2);
  if (20 + nw + spr.textWidth(s1) < px - 6)
    txt(s1, 20 + nw, 19, &fonts::Font2, C_DIM, textdatum_t::middle_left);

  // big voltage
  if (live) dtostrf(b.v, 5, 2, s1); else strcpy(s1, "--.--");
  txt(s1, 196, 62, &fonts::Font7, live ? C_TEXT : C_DIM, textdatum_t::middle_right);
  txt("V", 202, 76, &fonts::FreeSansBold12pt7b, C_MUTED, textdatum_t::middle_left);

  // per cell + min
  if (live) {
    snprintf(s1, sizeof(s1), "%uS  %.2f V/cell", b.cells, pc);
    snprintf(s2, sizeof(s2), "MIN %.2f V", b.vMin);
  } else {
    strcpy(s1, adsOk ? "plug in XT30" : "check ADS1115");
    s2[0] = 0;
  }
  txt(s1, 14, 98, &fonts::Font2, C_MUTED, textdatum_t::middle_left);
  txt(s2, 218, 98, &fonts::Font2, C_MUTED, textdatum_t::middle_right);

  // gauge
  const int gx = 14, gy = 110, gw = 204, gh = 18;
  spr.fillSmoothRoundRect(gx, gy, gw, gh, gh / 2, C_TRACK);
  if (live) {
    float pct = lipoPct(pc);
    uint32_t col = pct > 50 ? C_GREEN : (pct > 20 ? C_AMBER : C_RED);
    int fw = (int)(gw * pct / 100.0f);
    if (fw >= gh) spr.fillSmoothRoundRect(gx, gy, fw, gh, gh / 2, col);
    else if (fw > 0) spr.fillSmoothCircle(gx + gh / 2, gy + gh / 2, gh / 2 - 1, col);
    for (int k = 1; k < 4; k++) spr.drawFastVLine(gx + gw * k / 4, gy + 3, gh - 6, C_BG);  // 25% dag
    snprintf(s1, sizeof(s1), "%d%%", (int)(pct + 0.5f));
    txt(s1, gx + gw / 2, gy + gh / 2 + 1, &fonts::Font2, pct > 50 ? C_BG : C_TEXT, textdatum_t::middle_center);
  }
  spr.pushSprite(4, y);
}

void drawPower(bool blink) {
  Chip hc = adsOk ? Chip{"ADS OK", C_GREEN, C_BG} : Chip{"ADC ERROR", C_AMBER, C_BG};
  drawHeader("POWER", "ADS1115", hc);
  drawBatteryCard(batt[0], 34, blink);
  drawBatteryCard(batt[1], 178, blink);
}

// ===========================================================================
//  Splash: Duburi logo, dui screen e eki shomoy
// ===========================================================================
uint32_t mix(uint32_t a, uint32_t b, float t) {
  int ar = (a >> 16) & 255, ag = (a >> 8) & 255, ab = a & 255;
  int br = (b >> 16) & 255, bg = (b >> 8) & 255, bb = b & 255;
  int r = ar + (int)(t * (br - ar));
  int g = ag + (int)(t * (bg - ag));
  int bl = ab + (int)(t * (bb - ab));
  return ((uint32_t)r << 16) | ((uint32_t)g << 8) | (uint32_t)bl;
}

struct Bubble { float x, y, r, v, ph; };

void runSplash() {
  selectScreen(SEL_BOTH);                      // dui CS eki shathe LOW
  for (int y = 0; y < 320; y++) tft.drawFastHLine(0, y, 240, mix(C_SPL_TOP, C_SPL_BOT, y / 319.0f));
  tft.fillSmoothRoundRect(12, 58, 216, 92, 12, C_WHITE);
  tft.setSwapBytes(true);                      // logo array normal RGB565
  tft.pushImage(20, 58 + (92 - DUBURI_LOGO_H) / 2, DUBURI_LOGO_W, DUBURI_LOGO_H, DUBURI_LOGO);
  tft.setSwapBytes(false);
  tft.setFont(&fonts::FreeSansBold9pt7b);
  tft.setTextColor(C_CYAN);
  tft.setTextDatum(textdatum_t::middle_center);
  tft.drawString("AUV  DASHBOARD", 120, 170);
  tft.setFont(&fonts::Font2);
  tft.setTextColor(C_MUTED);
  tft.drawString("hull  |  power", 120, 188);

  // nicher animation band (bubble + progress) ekta sprite e
  LGFX_Sprite band(&tft);
  band.setColorDepth(16);
  const int BY = 200, BH = 120;
  bool haveBand = band.createSprite(240, BH) != nullptr;

  Bubble bub[14];
  for (auto &b : bub) b = { (float)random(10, 230), (float)random(0, 80), (float)random(2, 7),
                            0.4f + random(0, 100) / 100.0f, random(0, 628) / 100.0f };

  uint32_t t0 = millis(), now;
  float shown = 0;
  while (true) {
    now = millis();
    baroTick(now);
    battTick(now);

    uint32_t el = now - t0;
    float tp = min(1.0f, el / (float)SPLASH_MS);
    float target = min(tp, baroProgress());
    shown += (target - shown) * 0.15f;
    bool done = (el >= SPLASH_MS && baroProgress() >= 1.0f) || el >= SPLASH_MAX_MS;

    if (haveBand) {
      for (int y = 0; y < BH; y++) band.drawFastHLine(0, y, 240, mix(C_SPL_TOP, C_SPL_BOT, (BY + y) / 319.0f));
      for (auto &b : bub) {
        b.y -= b.v; b.ph += 0.08f;
        if (b.y < -8) { b.y = 84; b.x = random(10, 230); b.r = random(2, 7); }
        float x = b.x + 4 * sinf(b.ph);
        band.drawCircle((int)x, (int)b.y, (int)b.r, C_CYAN);
        band.drawPixel((int)x - (int)b.r / 2, (int)b.y - (int)b.r / 2, C_WHITE);
      }
      const char* msg = done ? "Ready" :
                        (bState == B_WARMUP || bState == B_CAL) ? "Calibrating hull pressure" :
                        "Starting sensors";
      band.setFont(&fonts::Font2);
      band.setTextColor(C_TEXT);
      band.setTextDatum(textdatum_t::middle_center);
      band.drawString(msg, 120, 92);
      band.fillSmoothRoundRect(30, 104, 180, 8, 4, C_TRACK);
      int fw = (int)(180 * (done ? 1.0f : shown));
      if (fw >= 8) band.fillSmoothRoundRect(30, 104, fw, 8, 4, C_CYAN);
      band.pushSprite(0, BY);
    }
    if (done) break;
    delay(20);
  }
  delay(300);
  band.deleteSprite();
}

// ===========================================================================
//  Serial
// ===========================================================================
void printSerial() {
  if (bState == B_RUN) {
    Serial.print(F("HULL ")); Serial.print(pEma * HPA_TO_INHG, 3);
    Serial.print(F(" inHg | chg ")); Serial.print(dRawInHg, 3);
    Serial.print(F(" | comp ")); Serial.print(dCompHpa * HPA_TO_INHG, 3);
    Serial.print(F(" | ")); Serial.print(tEma, 1); Serial.print(F(" C"));
  } else {
    Serial.print(F("HULL --"));
  }
  for (auto &b : batt) {
    Serial.print(F(" || ")); Serial.print(b.name); Serial.print(' ');
    if (adsOk && b.present) {
      Serial.print(b.v, 2); Serial.print(F(" V ")); Serial.print(b.cells); Serial.print('S');
    } else Serial.print(F("--"));
  }
  Serial.println();
}

// ===========================================================================
//  main
// ===========================================================================
uint32_t tHull = 0, tPower = 0;
bool blink = false;

void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.println(F("\nDuburi dashboard8 (dual TFT)"));

  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(400000);

  tft.init();                                  // dui screen eki shathe init
  baroStart();
  adsOk = adsStart();
  Serial.println(adsOk ? F("ADS1115 @0x48") : F("ADS1115 pawa jayni - loop e abar cheshta"));

  runSplash();

  selectScreen(SEL_TFT1); tft.fillScreen(C_BG);
  selectScreen(SEL_TFT2); tft.fillScreen(C_BG);
  tHull = millis();
  tPower = tHull + SHOW_MS / 2;                // dui screen er update alada shomoy e
}

void loop() {
  uint32_t now = millis();

  while (Serial.available()) {
    char c = Serial.read();
    if (c == 'r') { recalibrate(); Serial.println(F("baseline abar nicchi...")); }
    if (c == 'm') { for (auto &b : batt) b.vMin = b.v; Serial.println(F("MIN reset")); }
  }

  baroTick(now);
  battTick(now);

  if ((int32_t)(now - tHull) >= 0) {
    tHull += SHOW_MS;
    blink = !blink;
    baroUpdate();
    selectScreen(SEL_TFT1);
    drawHull(blink);
    printSerial();
  }
  if ((int32_t)(now - tPower) >= 0) {
    tPower += SHOW_MS;
    selectScreen(SEL_TFT2);
    drawPower(blink);
  }
}
