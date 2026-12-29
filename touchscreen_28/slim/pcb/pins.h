// XIAO ESP32-S3 Plus pins on the finished carrier. Generated from circuit.py.
#pragma once

constexpr int PIN_LCD_DC = 1;
constexpr int PIN_LCD_CS = 2;
constexpr int PIN_BUTTONS = 3;
constexpr int PIN_PERIPH_RST = 4;
constexpr int PIN_I2C_SDA = 5;
constexpr int PIN_I2C_SCL = 6;
constexpr int PIN_USB_SENSE = 43;
constexpr int PIN_CHG_STAT = 44;
constexpr int PIN_SD_CLK = 7;
constexpr int PIN_SD_D0 = 8;
constexpr int PIN_SD_CMD = 9;
constexpr int PIN_I2S_DATA = 38;
constexpr int PIN_I2S_BCLK = 39;
constexpr int PIN_I2S_WS = 40;
constexpr int PIN_BL_PWM = 41;
constexpr int PIN_PERIPH_EN = 42;
constexpr int PIN_BAT_SENSE = 10;
constexpr int PIN_LCD_MOSI = 11;
constexpr int PIN_LCD_CLK = 12;
constexpr int PIN_TOUCH_INT = 13;

// PERIPH_EN high powers the display, touch, card and DAC. Wait 10 ms, then release PERIPH_RST.
// BUTTONS (mV): released 3300, volume down 2270, volume up 1055, play 0.
// BAT_SENSE reads half the battery voltage. USB_SENSE is high on USB power.
// CHG_STAT needs INPUT_PULLUP and is low while charging. The card uses SD_MMC in 1-bit mode.
