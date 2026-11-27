# 2.8-inch player hardware and bench notes

The one-cell portrait enclosure measures **58.55 × 117 × 12.9 mm at its widest point**. [Open the 3D viewer](https://tunasafa.github.io/mp3-player-enclosure/touchscreen_28/slim/preview.html) · [CAD and print files](slim/README.md) · [Life-size fit sheet](slim/fit_sheet.pdf)

## PCB and connections

[KiCad layout](slim/pcb/carrier.kicad_pcb) · [Electrical contacts, destinations and XY positions](slim/pcb/connections.csv) · [1:1 artwork](slim/fit_sheet.pdf)

| Ref | Implementation |
|---|---|
| U1 | Seeed XIAO ESP32-S3 **Plus**, surface mounted. Main rails, underside GPIOs, BAT+ and ground follow Seeed's Plus symbol and reference base. USB VBUS stays on the XIAO. The battery feeds the XIAO battery input. The carrier distributes regulated 3V3. |
| J1 | Candidate Hirose FH12-18S-0.5SH(55), 18P bottom contact. LCD 1/8 GND, 2 reset, 3 SPI clock, 4 D/C, 5 select, 6 MOSI, 7 unused SDO, 9 VDD, 10 LED anode, 11–14 separate current-limited cathodes, 15–18 NC. **LCD flex 1 (GND) meets J1 land 18. LCD flex 18 (NC) meets J1 land 1.** |
| J2 | Candidate Hirose FH12-6S-0.5SH(55), 6P bottom contact. In socket land order 1–6 the nets are 3V3, I²C SCL, I²C SDA, touch INT, touch RST and GND. J1 and J2 accept 0.30 mm nominal cable. The photographed loose bench sockets have unidentified footprints. |
| U2 | Adafruit #4682 SPI microSD breakout, component side up. The 2.54 mm row matches the Adafruit board. The six used pads are 3V3, GND, CLK, MISO, MOSI and SD CS. CLK and MOSI are shared with the LCD and the chip selects are independent. |
| J3 | Eight soldered leads connect to the DAC. Pin order is VIN (3V3), GND, SCL, SDA, DIN, WSEL, BCK, RST. The reset wire goes to DAC JP1.5 on the opposite row. The other seven go to DAC JP3.1–7. Original 3.5 mm jack remains the headphone output. Configure the DAC PLL from BCLK. |
| J4 | Two insulated pigtail wires in marked through holes, pad 1 BAT+, pad 2 GND. Preserve the battery's keyed plug. The factory manual identifies the battery plug as PH2.0-2P. Confirm the mating pigtail body, pin order and polarity on the physical sample. One pack only. |
| R1–R6 | 0805. R1–R4 are four independent 47 Ω backlight resistors for initial fixed brightness. Measure each branch and total draw in the bench test. R5 is a 10 kΩ LCD CS pull-up. R6 is a 10 kΩ DAC reset pull-down. |
| C1–C3 | 0805 ceramic bypass capacitors. C1 and C3 are 100 nF at the display and touch interfaces. C2 is 4.7 µF on 3V3. Use the DAC board's existing I²C pulls in the assembled player. |

Firmware GPIO assignments are preserved from the integrated connection table, including D18/GPIO12 for SD select. The standalone SD test temporarily uses D1. The Plus antenna/U.FL lead, if wireless operation is wanted, still needs a measured antenna placement. The player uses the XIAO charger and a compatible protected 1S pack. An external power switch has no selected part or cutout in this fit sample.

The portrait board has four copper layers at 0.8 mm nominal thickness, with 0.20 mm signal tracks and 0.30 mm supply/ground tracks. The board file embeds its footprints. The audit reads the exported KiCad copper back and checks each pad assignment, the connected copper on every assigned net, different-net separation, the outline and the locator holes. Run native KiCad DRC and review the fabrication rules, continuity from each socket to its destination, battery polarity and bench electrical results before ordering. With USB and the battery disconnected, meter-check J1 lands 18 and 11 and J2 land 6 to GND. J1 lands 9 and 10 and J2 land 1 should reach the regulated 3V3 rail. These checks refer to the carrier socket numbers. The physical fit trial can proceed now.

**Source geometry.** Seeed's published SMD footprint supplies the Plus lands. Its reference base and symbol identify BAT and the extra GPIOs. Adafruit's Eagle board supplies SD pad pitch, numbering and extraction axis. The microSD uses Adafruit’s unscaled #4682 STEP. The DAC uses the project's unscaled manufacturer STEP and its board file for the wire endpoints. [Seeed Plus footprint](https://github.com/Seeed-Studio/OPL_Kicad_Library/blob/master/Seeed%20Studio%20XIAO%20Series%20Library/XIAO-ESP32-S3-Plus-SMD.kicad_mod) · [Seeed reference base and pinouts](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/) · [Adafruit SD PCB](https://github.com/adafruit/Adafruit-MicroSD-SPI-or-SDIO-card-breakout-PCB) · [DAC CAD attribution](../revision_04/vendor/README.md)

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

Open [sd_only.ino](../hardware_bringup/sd_only/sd_only.ino) with the XIAO ESP32S3 Plus board selected and USB CDC enabled. Upload over USB and open the 115200 serial monitor. Look for your filename followed by `SD directory test complete.` The sketch only lists the root directory. Before adding the screen, move SD CS to its planned separate select (D18 in the integrated wiring table) and update firmware, since the LCD uses D1. [Adafruit SD pinout](https://learn.adafruit.com/adafruit-microsd-spi-sdio/pinouts)

**Then test headphone audio alone** from the XIAO over USB. Use the DAC board's 3.3 V headphone wiring, I²C setup and I²S clocks/data. Start with a quiet known tone. Once SD and audio pass alone, play a short known file from SD to the DAC with the screen disconnected. [DAC guide and Arduino examples](https://learn.adafruit.com/adafruit-tlv320dac3100-i2s-dac?view=all)

**When the adapters are ready**, map the ZIF contacts to the header with power off. Test the 18-pin SPI LCD with a red/green/blue fill and separately current-limit the four backlight cathode branches. Then test the six-pin I²C touch interface with reset/INT and four corner taps. The user drawing names ST7789T3. Family documentation names GT911 for touch and shows an earlier LCD driver revision. Confirm the shipped controller and initialization if the test disagrees. Integrate one working subsystem at a time, with separate SD and LCD chip selects. Introduce one battery only after checking its label, protection, charger suitability and connector polarity. [Panel family pinout and backlight limits](https://28392816.s21i.faiusr.com/61/ABUIABA9GAAgyb-ltgYogMf5owY.pdf)
