# 2.8-inch player hardware and bench notes

The one-cell portrait enclosure measures **58.55 × 117 × 12.9 mm at its widest point**. [Open the 3D viewer](https://tunasafa.github.io/mp3-player-enclosure/touchscreen_28/slim/preview.html) · [CAD and print files](slim/README.md) · [Life-size fit sheet](slim/fit_sheet.pdf)

## PCB and connections

**[Order, solder and test the carrier board](slim/pcb/README.md)** · [Schematic](slim/pcb/carrier.kicad_sch) · [KiCad board](slim/pcb/carrier.kicad_pcb) · [Every pad and its destination](slim/pcb/connections.csv)

| Ref | Implementation |
|---|---|
| U1 | Seeed XIAO ESP32-S3 **Plus**, soldered flat by its edge pads. Its two battery pads are reached through plated holes from the back of the carrier. All 20 GPIOs are assigned in [pins.h](slim/pcb/pins.h). |
| J1 | Hirose FH12-18S-0.5SH(55), 18P bottom contact. **LCD flex 1 (GND) meets J1 land 18. LCD flex 18 (NC) meets J1 land 1.** |
| J2 | Hirose FH12-6S-0.5SH(55), 6P bottom contact. In socket land order 1–6 the nets are 3V3P, I²C SCL, I²C SDA, touch INT, reset and GND. J1 and J2 accept 0.30 mm nominal cable. |
| U2 | Adafruit #4682 microSD breakout, component side up, on its own 1-bit SDMMC bus. The breakout holds CS/D3 high. |
| J3 | Eight wires to the DAC: VIN, GND, SCL, SDA, DIN, WS, BCK, RST. RST goes to DAC JP1.5 on the opposite row. The other seven go to DAC JP3.1–7. Configure the DAC PLL from BCLK. |
| J4 | JST S2B-PH-SM4-TB. Takes the battery's own PH 2.0 plug. Confirm polarity on the real battery before the first connection. One protected 1S pack only. |
| Q1, U3, U4, U5 | Reverse-battery protection, a 333 mA charger, and switched power for the 3.3 V parts and the DAC. |
| Q2, R8–R11 | Backlight dimming, with 22 Ω in each of the four LED branches. |
| SW1–SW3 | Volume up, volume down, and play. All three share GPIO3. |

The panel allows 15 mA per backlight branch. Measure the real current on the first board and limit the brightness in firmware if needed. Volume buttons and power switching need firmware support. The breadboard sketch uses a different pin map.

**Source geometry.** Seeed's published SMD footprint supplies the Plus lands. Adafruit's Eagle board supplies SD pad pitch, numbering and extraction axis. All other footprints come from the KiCad 9 library. The microSD uses Adafruit’s unscaled #4682 STEP. The DAC uses the project's unscaled manufacturer STEP and its board file for the wire endpoints. [Seeed Plus footprint](https://github.com/Seeed-Studio/OPL_Kicad_Library/blob/master/Seeed%20Studio%20XIAO%20Series%20Library/XIAO-ESP32-S3-Plus-SMD.kicad_mod) · [Seeed reference base and pinouts](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/) · [Adafruit SD PCB](https://github.com/adafruit/Adafruit-MicroSD-SPI-or-SDIO-card-breakout-PCB) · [DAC CAD attribution](../revision_04/vendor/README.md)

Hirose specifies horizontal entry, 0.5 mm pitch, 2 mm height and 0.30 mm nominal flex thickness. The land placement follows the FH12 family pattern, with the mouths facing case +X. [18-position socket](https://www.hirose.com/en/product/p/CL0586-0530-1-55) · [6-position socket](https://www.hirose.com/en/product/p/CL0586-0582-5-55) · [KiCad FFC land pattern](https://kicad.github.io/footprints/Connector_FFC-FPC.html)

## Breadboard-only screen adapters

In the user's 0.21.32 photo, the small PCB is marked **FPC-6P 0.5MM**, with six signal pads at J2 and two anchor pads. The larger board has **twenty** numbered positions at 0.5 mm, including contacts 19 and 20. Two unpopulated header holes and the dark ink marking do not establish an 18-position socket footprint. The loose wide socket appears to have 18 signal legs. The screen's exposed contacts and their orientation in each loose socket are outside the photo.

- **Touch.** Dry-place the small socket on J2 with the screen, USB and battery disconnected. Under magnification, all six legs must centre individually on their copper lands, both metal ears must land on their anchor pads, and the latch must open freely. Check the insertion side, exposed face and reinforced-tip thickness against the socket drawing. If these match, a repair shop or maker space can solder this one socket for you. Ask them to continuity-test every contact to the labelled header and check adjacent pins for bridges with the ribbon removed. Leave the opposite-side connector unused.
- **LCD.** Use a passive **18-position, 0.50 mm assembled breakout** with individual connections to larger pads. The first-to-last contact-centre span is **8.50 mm** for 18 positions, **9.50 mm** for 20, and **2.50 mm** for the six-position touch tail. Verify socket contact face, pin 1, and acceptance of the drawing's 0.30 ±0.03 mm tip. A breakout with a mounted socket still needs header pins or insulated wires in the larger holes for reliable breadboard use. [Crystalfontz 18-position breakout](https://www.crystalfontz.com/product/cfabbcs050z18ga0-18-position-zif-breakout-board) · [6-position option](https://www.crystalfontz.com/product/cfabbcs050z06ga0-6-position-zif-breakout-board)

## USB-powered bring-up

The project recorded a successful XIAO Plus USB upload, blink and serial test. The existing 15-contact watch-panel experiments used different glass and different pins. For this screen use the 18/6 drawing, and the contact numbering shown on each tail. [XIAO test record](../hardware_bringup/README.md) · [YT280 connection tables](../touchscreen_02/DIY_WIRING_GUIDE.md)

**Today, test the SD board by itself.** With USB unplugged and the battery, LCD and DAC disconnected, use secure soldered leads or a header adapter. This edge-pad test assumes the board marked #4682, 3V only. Insert a known-good FAT32 card containing a file with a recognizable name.

| #4682 pad | XIAO Plus edge pad |
|---|---|
| 3V / GND | 3V3 / GND |
| CLK | D8 |
| SI / CMD | D10 |
| SO / D0 | D9 |
| CS / D3 | D1 for **this standalone test only** |

Open [sd_only.ino](../hardware_bringup/sd_only/sd_only.ino) with the XIAO ESP32S3 Plus board selected and USB CDC enabled. Upload over USB and open the 115200 serial monitor. Look for your filename followed by `SD directory test complete.` The sketch only lists the root directory. Before adding the screen, give SD CS its own pin and update the firmware, since the LCD uses D1. On the carrier the card has a separate SDMMC bus and needs no CS pin. [Adafruit SD pinout](https://learn.adafruit.com/adafruit-microsd-spi-sdio/pinouts)

**Then test headphone audio alone** from the XIAO over USB. Use the DAC board's 3.3 V headphone wiring, I²C setup and I²S clocks/data. Start with a quiet known tone. Once SD and audio pass alone, play a short known file from SD to the DAC with the screen disconnected. [DAC guide and Arduino examples](https://learn.adafruit.com/adafruit-tlv320dac3100-i2s-dac?view=all)

**When the adapters are ready**, map the ZIF contacts to the header with power off. Test the 18-pin SPI LCD with a red/green/blue fill and separately current-limit the four backlight cathode branches. Then test the six-pin I²C touch interface with reset/INT and four corner taps. The user drawing names ST7789T3. Family documentation names GT911 for touch and shows an earlier LCD driver revision. Confirm the shipped controller and initialization if the test disagrees. Integrate one working subsystem at a time, with separate SD and LCD chip selects. Introduce one battery only after checking its label, protection, charger suitability and connector polarity. [Panel family pinout and backlight limits](https://28392816.s21i.faiusr.com/61/ABUIABA9GAAgyb-ltgYogMf5owY.pdf)
