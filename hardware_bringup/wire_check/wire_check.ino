// Wire checker for the first_player breadboard. Same pin map as first_player.ino.
// Every few seconds it measures each XIAO pin, scans I2C, asks the LCD for its ID,
// then slowly draws test colours. Read the report at 115200 baud.
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
#include <SPI.h>
#include <Wire.h>
#include <driver/gpio.h>
#include <esp_rom_gpio.h>
#include <soc/gpio_sig_map.h>

#include <algorithm>
#include <iterator>

struct Pin { const char *name; uint8_t gpio; const char *goesTo; };
const Pin pins[] = {
  {"D0", D0, "LCD 4 (D/C)"},  {"D1", D1, "LCD 5 (CS)"},    {"D2", D2, "spare clock for LCD 3"},
  {"D3", D3, "LCD 2 + DAC RST + touch 2"}, {"D4", D4, "DAC SDA + touch 4"}, {"D5", D5, "DAC SCL + touch 5"},
  {"D6", D6, "DAC WSEL"},     {"D7", D7, "DAC BCK"},       {"D8", D8, "LCD 3 (clock)"},
  {"D9", D9, "DAC DIN"},      {"D10", D10, "LCD 6 (data)"}};

class SlowScreen : public Adafruit_ST7789 {
 public:
  using Adafruit_ST7789::Adafruit_ST7789;
  void begin(uint32_t) override { Adafruit_ST7789::begin(2000000); }
};
SlowScreen tft(&SPI, D1, D0, -1);

void release() { for (const Pin &p : pins) pinMode(p.gpio, INPUT); }

int settle(uint8_t gpio, uint8_t mode) {
  pinMode(gpio, mode);
  delay(2);
  int high = 0;
  for (int i = 0; i < 20; ++i) high += digitalRead(gpio), delayMicroseconds(50);
  return high;
}

// CPU cycles for the weak internal pull-up to charge the pin: a wire or chip adds capacitance.
uint32_t riseCycles(uint8_t gpio) {
  uint32_t total = 0;
  for (int i = 0; i < 64; ++i) {
    pinMode(gpio, OUTPUT_OPEN_DRAIN | PULLUP);
    digitalWrite(gpio, LOW);
    delayMicroseconds(20);
    noInterrupts();
    const uint32_t start = ESP.getCycleCount();
    digitalWrite(gpio, HIGH);
    while (!digitalRead(gpio) && ESP.getCycleCount() - start < 24000) {}
    total += ESP.getCycleCount() - start;
    interrupts();
  }
  pinMode(gpio, INPUT);
  return total / 64;
}

void checkPins() {
  release();
  for (const Pin &p : pins) {
    const int up = settle(p.gpio, INPUT_PULLUP), down = settle(p.gpio, INPUT_PULLDOWN);
    pinMode(p.gpio, INPUT);
    const char *state = up <= 2 && down <= 2 ? "HELD LOW (short to ground?)"
                        : up >= 18 && down >= 18 ? "pulled high from outside"
                        : up >= 18 && down <= 2 ? "free" : "UNSTABLE";
    Serial.printf("PIN %-3s -> %-26s %-28s up=%d down=%d rise=%u\n", p.name, p.goesTo, state, up, down,
                  up >= 18 ? riseCycles(p.gpio) : 0);
  }
  // Pull one pin low (open drain) and see whether another pin follows it.
  for (const Pin &a : pins) {
    if (settle(a.gpio, INPUT_PULLUP) < 18) continue;
    pinMode(a.gpio, OUTPUT_OPEN_DRAIN);
    digitalWrite(a.gpio, LOW);
    for (const Pin &b : pins) {
      if (b.gpio <= a.gpio) continue;
      if (settle(b.gpio, INPUT_PULLUP) <= 2) {
        digitalWrite(a.gpio, HIGH);
        if (settle(b.gpio, INPUT_PULLUP) >= 18) Serial.printf("JOINED %s and %s\n", a.name, b.name);
        digitalWrite(a.gpio, LOW);
      }
      pinMode(b.gpio, INPUT);
    }
    pinMode(a.gpio, INPUT);
  }
}

// With one LCD signal held low, how far does each other one drop against its weak pull-up?
// About 0 V is a real short. Roughly 0.4-2 V is current leaking through a chip, as when its ground is missing.
// About 3 V is normal.
void showCoupling() {
  const Pin lcd[] = {pins[0], pins[1], pins[3], pins[8], pins[10]};
  for (int low = -1; low < 5; ++low) {
    release();
    Serial.printf("MV %-9s", low < 0 ? "none low" : (String(lcd[low].name) + " low").c_str());
    for (int i = 0; i < 5; ++i) {
      if (i == low) { Serial.printf(" %s=--  ", lcd[i].name); continue; }
      if (low >= 0) { pinMode(lcd[low].gpio, OUTPUT_OPEN_DRAIN); digitalWrite(lcd[low].gpio, LOW); }
      analogReadMilliVolts(lcd[i].gpio);
      gpio_pullup_en(static_cast<gpio_num_t>(lcd[i].gpio));
      delay(5);
      uint32_t mv = 0;
      for (int n = 0; n < 16; ++n) mv += analogReadMilliVolts(lcd[i].gpio);
      Serial.printf(" %s=%u", lcd[i].name, mv / 16);
      pinMode(lcd[i].gpio, INPUT);
    }
    Serial.println();
  }
  release();
}

// The touch sensor measures capacitance: a pin with a wire attached reads higher than bare D2.
// D6 and D7 have no touch sensor, and the touch chip on D3-D5 stalls the measurement. Fresh values need time, so wait between passes and take the median.
bool canMeasure(uint8_t gpio) { return gpio <= 14 && gpio != D3 && gpio != D4 && gpio != D5; }

void showCapacitance() {
  constexpr int kPasses = 9;
  uint32_t seen[std::size(pins)][kPasses];
  for (const Pin &p : pins) if (canMeasure(p.gpio)) touchRead(p.gpio);
  delay(200);
  for (int pass = 0; pass < kPasses; ++pass) {
    for (size_t i = 0; i < std::size(pins); ++i) seen[i][pass] = canMeasure(pins[i].gpio) ? touchRead(pins[i].gpio) : 0;
    delay(60);
  }
  Serial.print("CAP median(min-max)");
  for (size_t i = 0; i < std::size(pins); ++i) {
    if (!canMeasure(pins[i].gpio)) continue;
    std::sort(seen[i], seen[i] + kPasses);
    Serial.printf(" %s=%u(%u-%u)", pins[i].name, seen[i][kPasses / 2], seen[i][0], seen[i][kPasses - 1]);
  }
  Serial.println();
}

void resetParts() {
  pinMode(D3, OUTPUT);
  digitalWrite(D3, LOW);
  delay(50);
  digitalWrite(D3, HIGH);
  delay(200);
}

void scan(int sda, int scl, const char *label) {
  Wire.begin(sda, scl, 50000);
  Wire.setTimeOut(20);
  Serial.printf("I2C %s:", label);
  int found = 0;
  for (uint8_t a = 8; a < 0x78; ++a) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) Serial.printf(" 0x%02X", a), ++found;
  }
  Serial.println(found ? "" : " nothing answered");
  Wire.end();
}

// Some panels answer on their data pin. Silence proves nothing; a real ID proves the LCD wires.
uint32_t readLcd(uint8_t command, uint8_t pull) {
  auto clock = [] { digitalWrite(D8, HIGH); delayMicroseconds(3); digitalWrite(D8, LOW); delayMicroseconds(3); };
  for (uint8_t g : {D0, D1, D8, D10}) pinMode(g, OUTPUT);
  digitalWrite(D8, LOW); digitalWrite(D0, LOW); digitalWrite(D1, LOW);
  for (int i = 7; i >= 0; --i) { digitalWrite(D10, command >> i & 1); clock(); }
  digitalWrite(D0, HIGH);
  pinMode(D10, pull);
  delayMicroseconds(10);
  uint32_t value = 0;
  for (int i = 0; i < 25; ++i) {
    digitalWrite(D8, HIGH); delayMicroseconds(3);
    value = value << 1 | digitalRead(D10);
    digitalWrite(D8, LOW); delayMicroseconds(3);
  }
  digitalWrite(D1, HIGH);
  return value;
}

void setup() { Serial.begin(115200); delay(1500); }

void loop() {
  static uint32_t cycle = 0;
  Serial.printf("\n=== WIRE_CHECK %u ===\n", ++cycle);
  checkPins();
  for (int i = 0; i < 2; ++i) showCoupling();
  release();
  showCapacitance();
  resetParts();
  scan(D4, D5, "normal");
  scan(D5, D4, "with SDA/SCL swapped");
  for (uint8_t c : {0x04, 0x0A}) {
    const uint32_t up = readLcd(c, INPUT_PULLUP), down = readLcd(c, INPUT_PULLDOWN);
    Serial.printf("LCD read 0x%02X: up=%07X down=%07X\n", c, up, down);
  }
  release();
  resetParts();
  SPI.begin(D8, -1, D10, -1);
  pinMode(D2, OUTPUT);  // Same clock as D8, as in first_player.
  esp_rom_gpio_connect_out_signal(D2, FSPICLK_OUT_IDX, false, false);
  tft.init(240, 320);
  tft.setRotation(2);
  tft.invertDisplay(false);  // As in first_player.
  const uint16_t colours[] = {ST77XX_RED, ST77XX_GREEN, ST77XX_BLUE, ST77XX_BLACK};
  for (uint16_t c : colours) { tft.fillScreen(c); delay(300); }
  tft.setTextSize(3);
  tft.setCursor(20, 120);
  tft.printf("SCREEN OK\n\n  test %u", cycle);
  Serial.println("Drew red, green, blue, then text SCREEN OK");
  Serial.flush();
  delay(3000);
  SPI.end();
}
