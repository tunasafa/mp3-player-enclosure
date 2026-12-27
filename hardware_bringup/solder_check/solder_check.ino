// Looks for solder bridges on a bare XIAO ESP32-S3 Plus: nothing else may be connected.
// Every pin gets only a weak pull or an open-drain low, so a bridge cannot cause damage.
struct Pin { const char *name; uint8_t gpio; };
const Pin pins[] = {{"D0", D0},   {"D1", D1},   {"D2", D2},   {"D3", D3},   {"D4", D4},   {"D5", D5},   {"D6", D6},
                    {"D7", D7},   {"D8", D8},   {"D9", D9},   {"D10", D10}, {"D11", D11}, {"D12", D12}, {"D13", D13},
                    {"D14", D14}, {"D15", D15}, {"D16", D16}, {"D17", D17}, {"D18", D18}, {"D19", D19}};
constexpr int kCount = sizeof(pins) / sizeof(pins[0]);

bool isHigh(uint8_t gpio, uint8_t mode) {
  pinMode(gpio, mode);
  delay(2);
  return digitalRead(gpio);
}

void setup() { Serial.begin(115200); }

void loop() {
  bool usable[kCount];
  int problems = 0;
  Serial.println("\n=== SOLDER_CHECK ===");
  for (int i = 0; i < kCount; ++i) {
    const bool up = isHigh(pins[i].gpio, INPUT_PULLUP), down = isHigh(pins[i].gpio, INPUT_PULLDOWN);
    pinMode(pins[i].gpio, INPUT);
    usable[i] = up && !down;
    if (!usable[i]) Serial.printf("STUCK %s %s\n", pins[i].name, up ? "high (3V3?)" : "low (GND?)"), ++problems;
  }
  for (int a = 0; a < kCount; ++a) {
    if (!usable[a]) continue;
    pinMode(pins[a].gpio, OUTPUT_OPEN_DRAIN);
    digitalWrite(pins[a].gpio, LOW);
    for (int b = a + 1; b < kCount; ++b) {
      if (usable[b] && !isHigh(pins[b].gpio, INPUT_PULLUP)) {
        Serial.printf("BRIDGE %s and %s\n", pins[a].name, pins[b].name), ++problems;
      }
      pinMode(pins[b].gpio, INPUT);
    }
    pinMode(pins[a].gpio, INPUT);
  }
  Serial.printf("SOLDER_CHECK done: %d problem(s)\n", problems);
  delay(2000);
}
