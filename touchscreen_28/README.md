# 2.8-inch touchscreen player · one-cell fit sample

**82 × 92 × 13.4 mm** outside. The front carries the YT280S030-DCT in landscape. A single 50 × 33 × 9 mm cell sits beside the intact headphone DAC below the glass. The microSD board and XIAO Plus mount on the inside of the lid, over the display. Using the space below the glass for the thickest parts keeps the player thin. The second cell can stay separate as a spare.

[Open the offline 3D viewer](preview.html) · [Closed assembly STEP](assembly.step) · [Open tray with straight flexes STEP](flat_flex_trial.step) · [Tray STL](tray.stl) · [Lid STL](lid.stl)

## Try the fit

1. Print the tray first, at 100% in mm, front face down as exported. Both parts suit a nominal 0.4 mm nozzle and 0.2 mm layers. Inspect the slice before printing. The port notches open upward. The lid STL is supplied rear-face down.
2. Lay the unpowered screen in from the rear, both flexes extending straight through the open side. Check the window clears the touch zone, all glass corners sit freely and the face supports only the inactive perimeter. The drawing allows ±0.20 mm general tolerance. Leave bonding until this trial passes.
3. Use a cardboard or plastic dummy measuring 50 × 33 × 9 mm in the cell bay. Try the DAC on its three rests and two locating pins. Check headphone plug travel. Position the USB-C mouth and microSD socket at their oversized trial openings. Check USB plug seating and card insertion **and removal** using your actual plug and card.
4. Trial the rear boards with thin removable insulation and tape at suitable bare PCB areas. The model allows 0.4 mm at each lid mounting interface. Measure the assembled height including underside solder, wire exits and any components on the mounting side. Leave the lid off during bench wiring. The side wall on the lid closes the straight-tail exit.
5. With power removed, lay out the final sockets, flexes, antenna if used, insulated wires and battery lead. Keep each bend on a flexible section, away from the stiffener, bonded glass edge and touch-controller island. Use the supplier's bend limit and allow room to open each latch. Close the empty case first. Only trial the populated lid once the tails clear its return wall freely and nothing bears on the glass or pouch. The lid has clearance-fit guides and uses external tape during fitting.
6. Record the actual soldered board heights, connector centres, folded tail routes, battery protection/lead exit and plug clearances before tightening port profiles or adding permanent retention. Select and locate any power switch at that stage.

## Dimensions and evidence

| Item | CAD definition in mm | Evidence or remaining measurement |
|---|---|---|
| LCD | 69.2 × 50.0 × 4.08 maximum body, 0.20 tape allocation, separate 0.80 rear pin clearance | User's 0.16.35 and 0.16.46 desktop images dated 2026-11-27, YT280S030-DCT v0.0. Check installed adhesive and actual pin height. |
| Opening | 59.8 × 45.4, through 1.2 front skin | Offset from the **touch zone** (58.6 × 44.2), with 0.60 nominal clearance per edge. The 57.6 × 43.2 active image sits 2.6 mm from the native top. |
| LCD / touch tails | 52.30 / 34.95 straight reach from the module edge, 18 / 6 contacts, 0.50 pitch, reinforced tips 0.30 ±0.03 | The separate flat-tail model uses approximate shoulder profiles, tip shapes and layer heights. No final bend, ZIF body or latch sweep is established. |
| Battery | 50 × 33 × 9 as reported, 0.4 mounting allowance, 1.6 nominal overhead to the rear skin | Verify the finished pack including wrap, protection and leads. A 1.5 mm unobstructed reserve is checked in CAD. Required expansion space comes from the actual pack supplier. |
| Adafruit #6309 | Original unscaled board/connector STEP inside a published 33.7 × 25.4 × 7.1 allocation | DAC faces the bottom edge. The model retains the manufacturer's three mounting-hole positions and original headphone jack. [Adafruit board](https://www.adafruit.com/product/6309) · [CAD attribution and license](../revision_04/vendor/README.md) |
| Adafruit #4682 | Headerless 25.4 × 22.8 × 3.5 envelope | Confirm purchased board, card overhang and solder. [Adafruit dimensions](https://www.adafruit.com/product/4682) |
| XIAO ESP32-S3 Plus | 23 × 18 × 5 provisional assembled envelope | Seeed specifies a 21 × 17.8 PCB. Envelope includes estimated USB overhang and component height. Check the Plus itself including its underside connector and solder. [Seeed dimensions and drawings](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/) |

A second identical cell stacked over the first adds at least 9 mm locally before insulation and clearance. Putting it alongside uses another 1,650 mm² of plan area before routing. This revision prioritizes thickness and retains both purchased breakout boards. A folded flex, large breadboard adapters or a plug backing into the pouch can change the required envelope.

## Screen adapters

In the user's 0.21.32 photo, the small PCB is marked **FPC-6P 0.5MM**, with six signal pads at J2 and two anchor pads. The larger board has **twenty** numbered positions at 0.5 mm, including contacts 19 and 20. Two unpopulated header holes and the dark ink marking do not establish an 18-position socket footprint. The loose wide socket appears to have 18 signal legs. The screen's exposed contacts and their orientation in each loose socket are outside the photo.

- **Touch.** Dry-place the small socket on J2 with the screen, USB and battery disconnected. Under magnification, all six legs must centre individually on their copper lands, both metal ears must land on their anchor pads, and the latch must open freely. Check the insertion side, exposed face and reinforced-tip thickness against the socket drawing. If these match, a repair shop or maker space can solder this one socket for you. Ask them to continuity-test every contact to the labelled header and check adjacent pins for bridges with the ribbon removed. Leave the opposite-side connector unused.
- **LCD.** Use a passive **18-position, 0.50 mm assembled breakout** with individual connections to larger pads. The first-to-last contact-centre span is **8.50 mm** for 18 positions, **9.50 mm** for 20, and **2.50 mm** for the six-position touch tail. Verify socket contact face, pin 1, and acceptance of the drawing's 0.30 ±0.03 mm tip. A breakout with a mounted socket still needs header pins or insulated wires in the larger holes for reliable breadboard use. [Crystalfontz 18-position breakout](https://www.crystalfontz.com/product/cfabbcs050z18ga0-18-position-zif-breakout-board) · [6-position option](https://www.crystalfontz.com/product/cfabbcs050z06ga0-6-position-zif-breakout-board)

## USB-powered bring-up

The project recorded a successful XIAO Plus USB upload, blink and serial test. The existing 15-contact watch-panel experiments used different glass and different pins. For this screen use the 18/6 drawing, including its distinct LCD and touch pin 1 positions. [XIAO test record](../hardware_bringup/README.md) · [YT280 connection tables](../touchscreen_02/DIY_WIRING_GUIDE.md)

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

## Rebuild

Run `python touchscreen_28/build.py` with CadQuery 2.6.1 and trimesh 5.2.2. The build tests solid interference, the rear display locator allowance, the straight tail exit, the cell's 1.5 mm overhead reserve and the validity, orientation and connected watertight surface of each print mesh. Port access, lid handling and flex routing still require the physical trial. For the standalone HTML, run `python touchscreen_28/make_preview.py /path/to/node_modules/three` with three.js 0.166.1. Board envelopes in the viewer correspond to those in the CAD assembly.
