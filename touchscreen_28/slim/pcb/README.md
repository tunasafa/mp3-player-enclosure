# Carrier board, revision B

![The finished carrier board, computer rendering](board.png)

This board holds the XIAO ESP32-S3 Plus and the Adafruit #4682 microSD breakout, takes both screen ribbons and the battery plug, and connects the Adafruit #6309 DAC with eight short wires. The factory fits the 44 small parts. **No board has been made yet.** The picture is a rendering, and KiCad has no 3D model for the battery socket, so only its outline is shown.

## Before you order

1. Print [carrier_blank.stl](../carrier_blank.stl) with the case and check that both ribbons reach their sockets without a sharp fold.
2. Open the battery plug picture in your battery's listing, or look at the plug itself. Compare the red and black wires with **+** and **-** beside the BATTERY socket. Makers do not agree on this order.

## Order

Upload [carrier_gerbers.zip](fab/carrier_gerbers.zip) to a board maker such as JLCPCB and choose:

| Setting | Value |
|---|---|
| Layers | 4 |
| Thickness | **0.8 mm** |
| Surface finish | ENIG (gold) |
| Copper | 1 oz outside, 0.5 oz inside |
| Assembly | Top side |

For assembly, add [parts.csv](fab/parts.csv) as the parts list and [placement.csv](fab/placement.csv) as the placement file. **Check every chip, the diode D1 and the three connectors in the maker's preview.** Part libraries use different rotations. Pin 1 must match the small white triangle on the board, D1's band faces the left (towards the XIAO), and the three connectors open towards the grip.

Also buy one **XIAO ESP32-S3 Plus without header pins**. The one on the breadboard has pins and will not sit flat.

## Solder

Keep the battery and USB unplugged.

1. Lay the XIAO in its white outline, USB at the edge. Solder two opposite corner pads, check that it is straight, then solder the rest of the edge pads.
2. Turn the board over. Heat the two pads marked **+** and **-** and feed solder into the holes until it reaches the XIAO.
3. Fit the microSD breakout, card slot up, with short pins on the row marked 3V to DET. Trim the pins behind the board to 0.25 mm.
4. Join the eight wires to the DAC. Each name on the board goes to the same name on the DAC. **WS** goes to WSEL.

## First power

Use a multimeter before plugging in the ribbons, battery or USB.

| Check | Expected |
|---|---|
| Resistance from GND to each of VBUS, 3V3, VBAT, VAUD and 3V3P | No steady beep |
| Plug in USB only. Voltage from GND to VBUS | About 5 V |
| GND to 3V3 | About 3.3 V |
| GND to 3V3P and VAUD | 0 V until the firmware switches them on |

Unplug USB. Plug in the battery for the first time **without USB**. VBAT should read 3.3 to 4.2 V. If it reads zero, unplug the battery and check its wire order. Q1 blocks a reversed battery only while USB is unplugged.

## How it works

| Block | Design |
|---|---|
| Ground | One unbroken inner copper layer under the whole board, joined to the outer layers by 105 extra vias |
| Battery | J4 takes the battery's own PH 2.0 plug. Q1 blocks reversed polarity |
| Charging | U3 adds 333 mA to the XIAO's own charger, estimated at 100 mA. A 2000 mAh battery should take roughly 5.5 to 6 hours |
| Power saving | U4 and U5 switch off the screen, touch, card and DAC while the XIAO sleeps |
| Sound supply | The DAC board is fed from the battery side, so its own 3.3 V regulator can work properly |
| Display | Its own fast bus. Q2 dims the backlight. Four 22 Ω resistors share the current between its LEDs |
| microSD | Its own SDMMC bus, separate from the display |
| Buttons | Volume up, volume down and play share one pin. Play also wakes the player |
| Measurements | Battery level, USB present and charging status |

[Schematic](carrier.kicad_sch) · [Board](carrier.kicad_pcb) · [Every pad and where it goes](connections.csv) · [Firmware pin numbers](pins.h)

The breadboard program uses different pins. It needs [pins.h](pins.h), power switching and the SD_MMC library before it will run on this board.

## Checks

KiCad 9.0.9 reports no electrical errors in the schematic, no design-rule violations, no open connections and no differences between schematic and board. The case model checks that the board, plug, buttons and lid fit together. These checks cannot prove that the real board works. Charging, battery polarity, ribbon fit, sound and sleep current all need testing on the first one.
