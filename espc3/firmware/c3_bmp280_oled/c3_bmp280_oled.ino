/*
  BRACU Duburi – hull pressure monitor
  ESP32-C3 SuperMini + BMP280 + 0.96" SSD1306 OLED (128x64, I2C)

  Wiring (all on the 3V3 side of the SuperMini):
    3V3   -> BMP280 VCC, OLED VCC
    GND   -> BMP280 GND, OLED GND
    GPIO4 -> SCL (BMP280 + OLED)
    GPIO3 -> SDA (BMP280 + OLED)
    BMP280 CSB, SDO: leave open (module resistors give I2C at 0x76)
  Boot / strapping pins GPIO2, GPIO8, GPIO9 are not used.

  Arduino IDE: board "ESP32C3 Dev Module", "USB CDC On Boot: Enabled"
  Libraries: Adafruit BMP280, Adafruit SSD1306, Adafruit GFX

  Filtering, three stages:
    1. BMP280 on-chip: pressure x16 oversampling + IIR filter x16
    2. Median of 5: throws away single-sample spikes
    3. Exponential moving average: smooths what is left

  Serial (to Pi / ROS), 5 Hz, one line per sample:
    BMP,<pressure_hPa>,<temp_C>,<dP_hPa>,<status>
  Send 'z' over serial to take a new pressure baseline (dP = 0).
*/

#include <Wire.h>
#include <Adafruit_BMP280.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

// ---------- pins and settings ----------
constexpr int      PIN_SDA   = 3;
constexpr int      PIN_SCL   = 4;
constexpr uint32_t I2C_HZ    = 400000;

constexpr uint8_t  OLED_ADDR = 0x3C;   // some modules use 0x3D
constexpr int      OLED_W = 128, OLED_H = 64;

constexpr uint32_t SAMPLE_MS  = 50;    // read sensor at 20 Hz
constexpr uint32_t DISPLAY_MS = 250;   // redraw OLED at 4 Hz
constexpr uint32_t SERIAL_MS  = 200;   // send to Pi at 5 Hz
constexpr uint32_t RETRY_MS   = 1000;  // retry sensor every 1 s when lost

constexpr float    EMA_ALPHA      = 0.15f;  // 0..1, smaller = smoother but slower
constexpr int      BASELINE_N     = 40;     // samples averaged for the baseline (2 s)
constexpr float    LEAK_WARN_HPA  = 5.0f;   // dP rise that shows "CHECK"
constexpr int      MAX_BAD_READS  = 5;      // bad readings in a row before re-init

// ---------- filters ----------
struct Median5 {
  float buf[5];
  uint8_t n = 0, i = 0;
  void reset() { n = 0; i = 0; }
  float push(float v) {
    buf[i] = v; i = (i + 1) % 5; if (n < 5) n++;
    float t[5];
    for (uint8_t k = 0; k < n; k++) t[k] = buf[k];
    for (uint8_t a = 1; a < n; a++) {             // insertion sort, 5 items
      float key = t[a]; int b = a - 1;
      while (b >= 0 && t[b] > key) { t[b + 1] = t[b]; b--; }
      t[b + 1] = key;
    }
    return t[n / 2];
  }
};

struct Ema {
  float y = NAN, a;
  explicit Ema(float alpha) : a(alpha) {}
  void reset() { y = NAN; }
  float push(float x) { y = isnan(y) ? x : y + a * (x - y); return y; }
};

// ---------- objects and state ----------
Adafruit_BMP280  bmp(&Wire);
Adafruit_SSD1306 oled(OLED_W, OLED_H, &Wire, -1);

Median5 medP, medT;
Ema     emaP(EMA_ALPHA), emaT(EMA_ALPHA);

bool  sensorOk = false, oledOk = false;
uint8_t bmpAddr = 0;
int   badReads = 0;

float pressHpa = NAN, tempC = NAN;
float baseHpa = NAN, baseSum = 0;
int   baseCount = 0;

uint32_t tSample = 0, tDisplay = 0, tSerial = 0, tRetry = 0;

// ---------- sensor ----------
bool startSensor() {
  const uint8_t addrs[] = {0x76, 0x77};
  const uint8_t ids[]   = {BMP280_CHIPID, 0x60};   // 0x60: BME280 sold as "BMP280"
  for (uint8_t a : addrs) {
    for (uint8_t id : ids) {
      if (bmp.begin(a, id)) {
        bmp.setSampling(Adafruit_BMP280::MODE_NORMAL,
                        Adafruit_BMP280::SAMPLING_X2,     // temperature
                        Adafruit_BMP280::SAMPLING_X16,    // pressure
                        Adafruit_BMP280::FILTER_X16,      // on-chip IIR
                        Adafruit_BMP280::STANDBY_MS_1);
        bmpAddr = a;
        medP.reset(); medT.reset(); emaP.reset(); emaT.reset();
        badReads = 0;
        return true;
      }
    }
  }
  return false;
}

void startBaseline() { baseHpa = NAN; baseSum = 0; baseCount = 0; }

void readSensor() {
  float p = bmp.readPressure() / 100.0f;   // Pa -> hPa
  float t = bmp.readTemperature();

  // a missing or broken sensor returns nonsense, not an error
  bool plausible = !isnan(p) && !isnan(t) && p > 300.0f && p < 1200.0f && t > -40.0f && t < 85.0f;
  if (!plausible) {
    if (++badReads >= MAX_BAD_READS) { sensorOk = false; tRetry = millis(); }
    return;
  }
  badReads = 0;

  pressHpa = emaP.push(medP.push(p));
  tempC    = emaT.push(medT.push(t));

  if (isnan(baseHpa)) {                     // build the baseline after the filters settle
    baseSum += pressHpa;
    if (++baseCount >= BASELINE_N) baseHpa = baseSum / baseCount;
  }
}

// ---------- output ----------
const char* statusText() {
  if (!sensorOk)        return "NO_SENSOR";
  if (isnan(baseHpa))   return "SETTLING";
  if (pressHpa - baseHpa > LEAK_WARN_HPA) return "CHECK";
  return "OK";
}

void drawOled() {
  if (!oledOk) return;
  oled.clearDisplay();
  oled.setTextColor(SSD1306_WHITE);

  oled.setTextSize(1);
  oled.setCursor(0, 0);
  oled.print("DUBURI HULL");
  oled.setCursor(86, 0);
  oled.print(statusText());

  if (!sensorOk) {
    oled.setTextSize(2);
    oled.setCursor(0, 24);
    oled.print("BMP280 ?");
    oled.setTextSize(1);
    oled.setCursor(0, 48);
    oled.print("check SDA3 SCL4");
  } else {
    oled.setTextSize(2);
    oled.setCursor(0, 14);
    oled.print(pressHpa, 1);
    oled.setTextSize(1);
    oled.print(" hPa");

    oled.setCursor(0, 38);
    oled.print("T  ");
    oled.print(tempC, 1);
    oled.print(" C");

    oled.setCursor(0, 52);
    oled.print("dP ");
    if (isnan(baseHpa)) oled.print("...");
    else { float dp = pressHpa - baseHpa; if (dp >= 0) oled.print('+'); oled.print(dp, 2); oled.print(" hPa"); }
  }
  oled.display();
}

void sendSerial() {
  Serial.print("BMP,");
  if (sensorOk) {
    Serial.print(pressHpa, 2); Serial.print(',');
    Serial.print(tempC, 2);    Serial.print(',');
    if (isnan(baseHpa)) Serial.print("nan"); else Serial.print(pressHpa - baseHpa, 3);
  } else {
    Serial.print("nan,nan,nan");
  }
  Serial.print(',');
  Serial.println(statusText());
}

// ---------- main ----------
void setup() {
  Serial.begin(115200);
  delay(300);

  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(I2C_HZ);

  oledOk = oled.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR);
  if (oledOk) { oled.clearDisplay(); oled.display(); }
  else Serial.println("# OLED not found at 0x3C");

  sensorOk = startSensor();
  if (sensorOk) { Serial.print("# BMP280 at 0x"); Serial.println(bmpAddr, HEX); }
  else Serial.println("# BMP280 not found, retrying");
  startBaseline();
}

void loop() {
  uint32_t now = millis();

  while (Serial.available()) {
    if (Serial.read() == 'z') { startBaseline(); Serial.println("# baseline reset"); }
  }

  if (!sensorOk && now - tRetry >= RETRY_MS) {
    tRetry = now;
    sensorOk = startSensor();
    if (sensorOk) startBaseline();
  }

  if (sensorOk && now - tSample >= SAMPLE_MS)  { tSample = now;  readSensor(); }
  if (now - tDisplay >= DISPLAY_MS)            { tDisplay = now; drawOled(); }
  if (now - tSerial  >= SERIAL_MS)             { tSerial = now;  sendSerial(); }
}
