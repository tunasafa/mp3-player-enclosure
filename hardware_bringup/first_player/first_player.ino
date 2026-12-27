// First breadboard MP3 player: XIAO ESP32-S3 Plus + YT280S030-DCT screen + Adafruit #6309 DAC.
// Music is stored in the XIAO's own flash, so no microSD board is needed yet.
// Only D0-D10 are used, because those are the only pins that reach a breadboard.
//
//   XIAO   LCD adapter (18P)   Touch adapter (6P)   DAC
//   3V3    9, 10               6                    VIN
//   GND    1, 8                1                    GND
//   D0     4  (D/C)
//   D1     5  (CS)
//   D3     2  (RESET)          2 (RST)              RST
//   D4                         4 (SDA)              SDA
//   D5                         5 (SCL)              SCL
//   D6                                              WSEL
//   D7                                              BCK
//   D8     3  (SPI clock)
//   D9                                              DIN
//   D10    6  (SPI data)
//
// LCD 11, 12, 13, 14: each through its own 47 ohm resistor to GND.
// Unconnected: LCD 7 and 15-18, touch 3, XIAO 5V/VUSB.
// D2 repeats D8, so the LCD 3 (clock) wire can move to D2 if the D8 joint is bad.
// The DAC and touch are optional: the player runs without them.
//
// BOOT button: short press = play/pause, long press = next song (works without touch).

#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
#include <Adafruit_TLV320DAC3100.h>
#include <AudioFileSourceLittleFS.h>
#include <AudioGeneratorMP3.h>
#include <AudioOutputI2S.h>
#include <Fonts/FreeSans9pt7b.h>
#include <Fonts/FreeSansBold12pt7b.h>
#include <LittleFS.h>
#include <SPI.h>
#include <Wire.h>
#include <esp_rom_gpio.h>
#include <soc/gpio_sig_map.h>

#include <algorithm>
#include <atomic>
#include <cmath>
#include <vector>

constexpr uint8_t kLcdDc = D0, kLcdCs = D1, kReset = D3;
constexpr uint8_t kSda = D4, kScl = D5;
constexpr uint8_t kI2sWs = D6, kI2sBclk = D7, kI2sData = D9;
constexpr uint8_t kLcdClk = D8, kLcdData = D10, kLcdClkSpare = D2;
constexpr uint8_t kBootButton = 0;

// Change these if the touch dot does not appear under your finger.
constexpr bool kTouchSwapXY = false, kTouchFlipX = false, kTouchFlipY = false;

constexpr int kWidth = 240, kHeight = 320;
constexpr float kVolumeMin = -54, kVolumeMax = -6, kVolumeStep = 4;

// Keeps the I2S clocks running between songs; the DAC derives its clock from BCK.
class SteadyI2S : public AudioOutputI2S {
 public:
  bool begin() override { return i2sOn || AudioOutputI2S::begin(); }
  bool stop() override { return true; }
};

// The library starts at 32 MHz; use a gentler clock for loose jumper wires.
class BenchScreen : public Adafruit_ST7789 {
 public:
  using Adafruit_ST7789::Adafruit_ST7789;
  void begin(uint32_t) override { Adafruit_ST7789::begin(16000000); }
};

BenchScreen tft(&SPI, kLcdCs, kLcdDc, -1);
Adafruit_TLV320DAC3100 codec;
SteadyI2S i2s;

std::vector<String> songs;
std::atomic<int> wantedSong{0};
std::atomic<uint32_t> songRequest{0};  // Increment to (re)start wantedSong.
std::atomic<bool> playing{false};
std::atomic<int> progress{0};  // 0-1000
bool dacOk = false;
uint8_t touchAddress = 0;
uint16_t touchMaxX = kWidth, touchMaxY = kHeight;
float volumeDb = -30;

// ---------------------------------------------------------------- audio task

// With no songs loaded, play a quiet three-note chime so the DAC can still be tested.
void chimeSample(int16_t out[2]) {
  static uint32_t n = 0;
  static const float notes[] = {523.25f, 659.25f, 783.99f, 0};
  constexpr uint32_t length = 22050;
  const float hz = notes[(n / length) % 4];
  const float t = (n % length) / 44100.0f;
  const float s = hz ? sinf(2 * PI * hz * t) * expf(-5 * t) * std::min(1.0f, t * 200) : 0;
  out[0] = out[1] = static_cast<int16_t>(s * 12000);
  ++n;
}

void audioTask(void *) {
  AudioGeneratorMP3 mp3;
  AudioFileSourceLittleFS file;
  uint32_t handled = 0;
  int16_t sample[2] = {0, 0};
  bool pending = false;

  for (;;) {
    const uint32_t request = songRequest.load();
    if (request != handled) {
      handled = request;
      if (mp3.isRunning()) mp3.stop();
      progress = 0;
      const String path = "/" + songs[wantedSong];
      if (!file.open(path.c_str()) || !mp3.begin(&file, &i2s)) {
        Serial.printf("Could not play %s\n", path.c_str());
      }
    }
    if (playing && mp3.isRunning()) {
      if (!mp3.loop() || !mp3.isRunning()) {
        if (mp3.isRunning()) mp3.stop();
        wantedSong = (wantedSong + 1) % songs.size();
        ++songRequest;
        // A folder of unreadable files must not spin this core.
        vTaskDelay(pdMS_TO_TICKS(50));
      } else if (file.getSize()) {
        progress = static_cast<int>(1000ULL * file.getPos() / file.getSize());
      }
    } else {
      // Paused or no song: feed silence (or the chime) so the last buffer does not buzz.
      for (;;) {
        if (!pending) {
          if (songs.empty() && playing) chimeSample(sample);
          else sample[0] = sample[1] = 0;
        }
        pending = !i2s.ConsumeSample(sample);
        if (pending) break;
      }
    }
    vTaskDelay(1);
  }
}

// ---------------------------------------------------------------- DAC

bool setVolume(float db) {
  volumeDb = constrain(db, kVolumeMin, kVolumeMax);
  return dacOk && codec.setChannelVolume(false, volumeDb) && codec.setChannelVolume(true, volumeDb);
}

// Headphone path only. PLL = BCK (32 x fs) x 2 x 32, valid for 44.1 and 48 kHz songs.
bool startDac() {
  if (!codec.begin(TLV320DAC3100_I2CADDR_DEFAULT, &Wire)) return false;
  delay(10);
  return codec.setCodecInterface(TLV320DAC3100_FORMAT_I2S, TLV320DAC3100_DATA_LEN_16) &&
         codec.setCodecClockInput(TLV320DAC3100_CODEC_CLKIN_PLL) &&
         codec.setPLLClockInput(TLV320DAC3100_PLL_CLKIN_BCLK) &&
         codec.setPLLValues(1, 2, 32, 0) && codec.setNDAC(true, 8) && codec.setMDAC(true, 2) &&
         codec.setDOSR(128) && codec.powerPLL(true) &&
         codec.setDACDataPath(true, true, TLV320_DAC_PATH_NORMAL, TLV320_DAC_PATH_NORMAL,
                              TLV320_VOLUME_STEP_1SAMPLE) &&
         codec.configureAnalogInputs(TLV320_DAC_ROUTE_MIXER, TLV320_DAC_ROUTE_MIXER, false, false,
                                     false, false) &&
         codec.setChannelVolume(false, volumeDb) && codec.setChannelVolume(true, volumeDb) &&
         codec.setDACVolumeControl(false, false, TLV320_VOL_INDEPENDENT) &&
         codec.enableSpeaker(false) &&
         codec.configureHeadphoneDriver(true, true, TLV320_HP_COMMON_1_35V, false) &&
         codec.configureHPL_PGA(0, true) && codec.configureHPR_PGA(0, true) &&
         codec.setHPLVolume(true, 6) && codec.setHPRVolume(true, 6);
}

// ---------------------------------------------------------------- GT911 touch, polled

bool touchRead(uint16_t reg, uint8_t *data, uint8_t count) {
  Wire.beginTransmission(touchAddress);
  Wire.write(reg >> 8);
  Wire.write(reg & 0xFF);
  if (Wire.endTransmission() != 0 || Wire.requestFrom(touchAddress, count) != count) return false;
  for (uint8_t i = 0; i < count; ++i) data[i] = Wire.read();
  return true;
}

bool startTouch() {
  // INT is not wired, so the chip may choose either of its two addresses at reset.
  for (uint8_t address : {0x5D, 0x14}) {
    touchAddress = address;
    uint8_t id[4] = {}, size[4] = {};
    if (!touchRead(0x8140, id, 4)) continue;
    Serial.printf("Touch chip at 0x%02X reports ID \"%.4s\"\n", address, reinterpret_cast<char *>(id));
    if (touchRead(0x8048, size, 4)) {
      const uint16_t x = size[0] | size[1] << 8, y = size[2] | size[3] << 8;
      if (x && y) touchMaxX = x, touchMaxY = y;
    }
    Serial.printf("Touch range %u x %u\n", touchMaxX, touchMaxY);
    return true;
  }
  touchAddress = 0;
  return false;
}

// Returns true for each reading while a finger is down; isNew marks the first one.
bool readTouch(int &x, int &y, bool &isNew) {
  static bool down = false;
  uint8_t status = 0, p[4];
  if (!touchAddress || !touchRead(0x814E, &status, 1) || !(status & 0x80)) return false;
  const bool touched = (status & 0x0F) > 0 && (status & 0x0F) <= 5 && touchRead(0x8150, p, 4);
  Wire.beginTransmission(touchAddress);
  Wire.write(0x81);
  Wire.write(0x4E);
  Wire.write(0);
  Wire.endTransmission();
  isNew = touched && !down;
  down = touched;
  if (!touched) return false;
  const int rawX = p[0] | p[1] << 8, rawY = p[2] | p[3] << 8;
  x = rawX * kWidth / touchMaxX;
  y = rawY * kHeight / touchMaxY;
  if (kTouchSwapXY) {
    x = rawY * kWidth / touchMaxY;
    y = rawX * kHeight / touchMaxX;
  }
  if (kTouchFlipX) x = kWidth - 1 - x;
  if (kTouchFlipY) y = kHeight - 1 - y;
  if (isNew) Serial.printf("Touch raw %d,%d -> screen %d,%d\n", rawX, rawY, x, y);
  return true;
}

// ---------------------------------------------------------------- screen

constexpr uint16_t rgb(uint8_t r, uint8_t g, uint8_t b) {
  return (r & 0xF8) << 8 | (g & 0xFC) << 3 | b >> 3;
}
constexpr uint16_t kBack = rgb(16, 18, 24), kPanel = rgb(44, 48, 60), kText = rgb(240, 240, 240);
constexpr uint16_t kDim = rgb(150, 155, 170), kAccent = rgb(255, 120, 70);
constexpr uint16_t kGood = rgb(90, 210, 120);

struct Button {
  int x, y, w, h;
  bool hit(int px, int py) const { return px >= x && px < x + w && py >= y && py < y + h; }
  void draw(uint16_t colour) const { tft.fillRoundRect(x, y, w, h, 10, colour); }
};
constexpr Button kPrev{8, 160, 68, 72}, kPlay{84, 160, 72, 72}, kNext{164, 160, 68, 72};
constexpr Button kQuiet{8, 242, 108, 44}, kLoud{124, 242, 108, 44};

void drawPlay() {
  kPlay.draw(kAccent);
  const int cx = kPlay.x + kPlay.w / 2, cy = kPlay.y + kPlay.h / 2;
  if (playing) {
    tft.fillRect(cx - 14, cy - 16, 10, 32, kBack);
    tft.fillRect(cx + 4, cy - 16, 10, 32, kBack);
  } else {
    tft.fillTriangle(cx - 11, cy - 17, cx - 11, cy + 17, cx + 17, cy, kBack);
  }
}

void drawControls() {
  drawPlay();
  kPrev.draw(kPanel);
  kNext.draw(kPanel);
  int cx = kPrev.x + kPrev.w / 2, cy = kPrev.y + kPrev.h / 2;
  tft.fillTriangle(cx + 10, cy - 12, cx + 10, cy + 12, cx - 10, cy, kText);
  tft.fillRect(cx - 14, cy - 12, 4, 25, kText);
  cx = kNext.x + kNext.w / 2;
  tft.fillTriangle(cx - 10, cy - 12, cx - 10, cy + 12, cx + 10, cy, kText);
  tft.fillRect(cx + 10, cy - 12, 4, 25, kText);
  for (const Button &b : {kQuiet, kLoud}) {
    b.draw(kPanel);
    tft.fillRect(b.x + b.w / 2 - 10, b.y + b.h / 2 - 2, 20, 4, kText);
  }
  tft.fillRect(kLoud.x + kLoud.w / 2 - 2, kLoud.y + kLoud.h / 2 - 10, 4, 20, kText);
}

void drawTitle() {
  tft.fillRect(0, 40, kWidth, 90, kBack);
  tft.setTextWrap(false);
  tft.setFont(&FreeSans9pt7b);
  tft.setTextColor(kDim);
  tft.setCursor(12, 56);
  if (songs.empty()) tft.print("No songs loaded");
  else tft.printf("Song %d of %u", wantedSong + 1, static_cast<unsigned>(songs.size()));
  String title = songs.empty() ? String("Test chime") : songs[wantedSong];
  if (title.endsWith(".mp3") || title.endsWith(".MP3")) title.remove(title.length() - 4);
  tft.setFont(&FreeSansBold12pt7b);
  tft.setTextColor(kText);
  for (int line = 0; line < 2 && title.length(); ++line) {
    int16_t x, y;
    uint16_t w, h;
    unsigned n = title.length();
    for (; n > 1; --n) {
      tft.getTextBounds(title.substring(0, n), 0, 0, &x, &y, &w, &h);
      if (w <= kWidth - 28) break;
    }
    if (n < title.length()) {
      const int space = title.lastIndexOf(' ', n);
      if (space > 0) n = space;
    }
    tft.setCursor(12, 86 + line * 28);
    tft.print(title.substring(0, n));
    title = title.substring(n);
    title.trim();
  }
}

void drawProgress() {
  const int w = (kWidth - 24) * progress / 1000;
  tft.fillRect(12, 140, w, 6, kAccent);
  tft.fillRect(12 + w, 140, kWidth - 24 - w, 6, kPanel);
}

void drawStatus() {
  tft.fillRect(0, 10, kWidth, 14, kBack);
  tft.setFont();
  tft.setTextSize(1);
  tft.setCursor(12, 14);
  tft.setTextColor(dacOk ? kGood : kDim);
  tft.print(dacOk ? "SOUND OK    " : "SOUND: LATER    ");
  tft.setTextColor(touchAddress ? kGood : kDim);
  tft.print(touchAddress ? "TOUCH OK - draw below" : "TOUCH: NOT YET");
}

void drawVolume() {
  tft.fillRect(0, 298, kWidth, 16, kBack);
  tft.setFont();
  tft.setTextSize(1);
  tft.setTextColor(kDim);
  tft.setCursor(92, 302);
  tft.printf("Volume %d%%", static_cast<int>(100 * (volumeDb - kVolumeMin) / (kVolumeMax - kVolumeMin)));
}

// ---------------------------------------------------------------- player

void changeSong(int step) {
  if (songs.empty()) return;
  const int count = songs.size();
  wantedSong = (wantedSong + step + count) % count;
  ++songRequest;
  playing = true;
}

void loadSongs() {
  if (!LittleFS.begin(false)) {
    Serial.println("No music image in flash yet.");
    return;
  }
  File root = LittleFS.open("/");
  for (File f = root.openNextFile(); f; f = root.openNextFile()) {
    String name = f.name(), lower = name;
    lower.toLowerCase();
    if (!f.isDirectory() && lower.endsWith(".mp3") && !name.startsWith(".")) songs.push_back(name);
  }
  std::sort(songs.begin(), songs.end(), [](const String &a, const String &b) { return a.compareTo(b) < 0; });
}

void setup() {
  Serial.begin(115200);
  pinMode(kBootButton, INPUT_PULLUP);

  // One shared reset for the LCD, touch and DAC.
  pinMode(kReset, OUTPUT);
  digitalWrite(kReset, LOW);
  delay(50);
  digitalWrite(kReset, HIGH);
  delay(200);

  SPI.begin(kLcdClk, -1, kLcdData, -1);
  tft.init(kWidth, kHeight);
  pinMode(kLcdClkSpare, OUTPUT);
  esp_rom_gpio_connect_out_signal(kLcdClkSpare, FSPICLK_OUT_IDX, false, false);
  tft.init(kWidth, kHeight);  // Again, now that a screen wired to the spare pin can hear it.
  tft.setRotation(2);
  tft.invertDisplay(false);  // The library assumes a panel with reversed colours; this one is not.
  for (uint16_t colour : {ST77XX_RED, ST77XX_GREEN, ST77XX_BLUE}) {
    tft.fillScreen(colour);
    delay(400);
  }
  tft.fillScreen(kBack);

  loadSongs();
  i2s.SetPinout(kI2sBclk, kI2sWs, kI2sData);
  i2s.SetBuffers(8, 2048);
  i2s.begin();
  xTaskCreatePinnedToCore(audioTask, "audio", 12288, nullptr, 5, nullptr, 0);

  Wire.begin(kSda, kScl, 50000);  // Gentle enough for the weak internal pull-ups without the DAC.
  dacOk = startDac();
  startTouch();

  drawStatus();
  drawTitle();
  drawProgress();
  drawControls();
  drawVolume();
}

void loop() {
  static int shownSong = 0, shownProgress = 0;
  static bool shownPlaying = false;
  static uint32_t pressedAt = 0, reportAt = 0, touchTryAt = 0;
  static bool longDone = false;

  int x, y;
  bool isNew;
  if (readTouch(x, y, isNew)) {
    if (y >= 30 && y < 130) {
      tft.fillCircle(x, y, 3, kAccent);  // Finger drawing; changing song clears it.
    } else if (!isNew) {
      // A held finger must not repeat a button.
    } else if (kPlay.hit(x, y)) {
      if (!playing && !songs.empty() && songRequest == 0) ++songRequest;
      playing = !playing;
    } else if (kPrev.hit(x, y)) {
      changeSong(-1);
    } else if (kNext.hit(x, y)) {
      changeSong(1);
    } else if (kQuiet.hit(x, y) || kLoud.hit(x, y)) {
      setVolume(volumeDb + (kLoud.hit(x, y) ? kVolumeStep : -kVolumeStep));
      drawVolume();
    }
  }

  if (!touchAddress && millis() - touchTryAt > 2000) {
    touchTryAt = millis();
    if (startTouch()) drawStatus();
  }

  const bool pressed = digitalRead(kBootButton) == LOW;
  if (pressed && !pressedAt) {
    pressedAt = millis();
    longDone = false;
  } else if (pressed && !longDone && millis() - pressedAt > 700) {
    longDone = true;
    changeSong(1);
  } else if (!pressed && pressedAt) {
    if (!longDone && millis() - pressedAt > 30) {
      if (!playing && !songs.empty() && songRequest == 0) ++songRequest;
      playing = !playing;
    }
    pressedAt = 0;
  }

  if (wantedSong != shownSong) {
    shownSong = wantedSong;
    drawTitle();
  }
  if (playing != shownPlaying) {
    shownPlaying = playing;
    drawPlay();
  }
  if (abs(progress - shownProgress) >= 5) {
    shownProgress = progress;
    drawProgress();
  }
  if (millis() - reportAt > 3000) {
    reportAt = millis();
    Serial.printf("FIRST_PLAYER dac=%s touch=%s songs=%u %s\n", dacOk ? "ok" : "MISSING",
                  touchAddress ? "ok" : "MISSING", static_cast<unsigned>(songs.size()),
                  playing ? "playing" : "paused");
  }
  delay(15);
}
