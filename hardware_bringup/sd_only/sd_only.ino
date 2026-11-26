// Standalone #4682 test. Disconnect LCD, DAC and battery. Use XIAO edge pads.
#include <SD.h>
#include <SPI.h>

constexpr uint8_t chipSelect = D1;  // Temporary. The integrated design uses D1 for LCD CS.
bool tested = false;

void setup() {
  Serial.begin(115200);
  SPI.begin(D8, D9, D10, chipSelect);  // SCK, MISO, MOSI, CS
}

void loop() {
  if (!Serial || tested) {
    delay(100);
    return;
  }
  tested = true;
  if (!SD.begin(chipSelect, SPI, 1000000)) {
    Serial.println("Mount failed. Check card, ground, 3V3, CLK, SI, SO and CS, then reset.");
    return;
  }
  File root = SD.open("/");
  if (!root || !root.isDirectory()) {
    Serial.println("Card mounted but root directory could not be opened.");
  } else {
    Serial.println("SD mounted. Root directory:");
    for (File entry = root.openNextFile(); entry; entry = root.openNextFile()) {
      Serial.printf("%s%s\n", entry.name(), entry.isDirectory() ? "/" : "");
      entry.close();
    }
    Serial.println("SD directory test complete.");
  }
  root.close();
  SD.end();
}
