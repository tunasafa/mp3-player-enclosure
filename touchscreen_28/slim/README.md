# 2.8-inch portrait player

**57 × 117 × 12.9 mm**, tapering to **11.3 mm** through the middle. The 50 mm display body and the 43.2 mm active pixel width are centred across the case. USB-C exits at the top. Headphones and microSD enter through one long edge. The removable back has four recessed screw seats.

[Interactive model](https://tunasafa.github.io/mp3-player-enclosure/touchscreen_28/slim/preview.html) · [Assembly STEP](assembly.step) · [Life-size comparison and fit sheet](fit_sheet.pdf) · [KiCad carrier](pcb/carrier.kicad_pcb)

[![Front, interior, rear and edge views of the assembled portrait player](overview.png)](https://tunasafa.github.io/mp3-player-enclosure/touchscreen_28/slim/preview.html)

| Outside dimensions | Previous model | Portrait model |
|---|---:|---:|
| Width | 82 mm | 57 mm |
| Length | 92 mm | 117 mm |
| Maximum thickness | 14.4 mm | 12.9 mm |
| Bounding footprint | 7,544 mm² | 6,669 mm² |
| Bounding-box volume | 108.63 cm³ | 86.03 cm³ |

The portrait layout is 25 mm narrower and 25 mm longer. It uses 11.6% less bounding footprint and 20.8% less bounding-box volume. The full-size overlay on the fit sheet shows this trade at hand-held scale.

## How the parts fit

- The YT280S030-DCT loads from the front. Its face sits 0.28 mm below the rim, with a 0.25 mm nominal assembly gap. Four ledges accept 0.15 mm perimeter tape under the panel backing. The CAD includes the four 0.95 mm locating posts from the drawing. Both 0.5 mm flexes fold onto the component side of the carrier, contacts toward the screen. The trial bend radii are 1.84 mm for the LCD and 3.09 mm for touch. In the closed KiCad socket models the two stiffeners interfere with the jaws. Verify actual engagement and latch closure before committing these locations to copper.
- The intact Adafruit #6309 DAC sits in a cutout in the carrier at the top of the player. The carrier substrate clears the DAC board edge by 0.50 mm. The DAC sits directly above the display, with 0.36 mm over the maximum rear-post plane. Its existing jack faces the side wall. An eight-wire loom joins the DAC to J3.
- The XIAO ESP32-S3 Plus and the Adafruit #4682 microSD board mount on the carrier. The SD board sits on 0.30 mm shims and short soldered pins. Trim the pin tails to a maximum 0.25 mm below the carrier. The roof tapers above the SD board and ribbons. The open-lid model reserves space for each connector latch.
- One cell lies across the lower grip. The factory 103450 manual specifies 50 × 34 × 10 mm. The model uses that size for the pouch. The sample was measured at about 50 × 33 × 9 mm. Across the full larger envelope, the nominal thickness is **0.60 mm front skin + 0.15 mm liner + 10.00 mm cell + 1.50 mm overhead + 0.65 mm rear skin**. The lead exits at the taped short edge and goes to a 16.5 × 7.5 × 6.5 mm space for the mated plug. Page 3 of the factory manual identifies a PH2.0-2P plug. The battery-side housing follows the JST PHR-2 drawing. Measure the mating pigtail, verify polarity and confirm the pack supplier’s expansion allowance before closure.

## Inspect the assembly

Open **Inside** to see the carrier in place. Select a component to read its source and its assembled width, length and height. **Isolate** hides the surrounding parts. **Exploded** separates the layers. The three port views centre on the actual housing cuts. **Measure** gives the distance between two picked mesh surfaces in the assembled position, including when parts are separated on screen. Clearance volumes are available under **Part visibility**.

The DAC and microSD solids come from the Adafruit STEP assemblies. The XIAO uses the Plus V1.0 board outline, drilled lands and component placements. Its USB-C connector, shield, switches and antenna socket reuse Seeed package geometry. The expansion connector is reconstructed from its package dimensions. The factory drawing supplies the panel outline, glass, active area, posts and flex lengths. The pouch and PH plug use factory dimensions and a connector drawing. The wiring paths, screw choice and folded ribbon shape still need a physical trial. [Component sources and registration](vendor/README.md)

The 0.30 mm reinforced tips enter a 0.15 mm gap in the rigid, closed-latch KiCad geometry. The remaining CAD overlaps are **3.42 mm³ at J1** and **1.26 mm³ at J2**. Both are confined to the insertion zone. The manufacturer specifies a 0.30 mm flex. The first PLA trial must establish the actual seated height, reach and latch movement before ordering the board.

## First print

1. Print the [front tray](tray.stl), [rear cover](lid.stl) and [carrier blank](carrier_blank.stl) at 100% in millimetres. They are oriented for printing. Inspect the sliced paths at the thin skins and glass ledges. The two raised ends of the rear cover sit on the bed, with a shallow span beneath the tapered middle that may need support.
2. Print the A4 sheet at actual size and measure its 50 mm bar. Feed the flex tips through the display opening, then lower the unpowered screen onto the four ledges. Check the ledges against the actual backing before applying tape. Place the blank on its two locators. Align the printed artwork with the holes and try both sockets at their installed height. The board top is 6.38 mm from the outer front, and the trial flex centre plane is 7.055 mm. The stiffeners should enter straight and the controller island should lie flat. [Fit sheet](fit_sheet.pdf)
3. Try the 50 × 34 × 10 mm dummy, battery plug pair, USB plug, card and headphones. For the first closure, use a dummy cell to check skin stiffness and clearance under hand pressure. The four screw positions are sized for a low-head M1.4 × 6 mm trial screw, with a 1.05 mm pilot, 1.6 mm clearance bore and 2.66 × 0.80 mm head recess. Check the actual head and screw grip in the print. The assembled height assumes the head fits the recess.
4. Before ordering the carrier, check flex reach and latch access on the real hardware, qualify the thin shells on the printer and verify connector polarity. The breadboard adapters remain bench tools. The existing USB-powered SD, DAC and display bring-up steps still apply. [Bench sequence](../README.md#usb-powered-bring-up)

## Carrier and checks

This revision uses a **new 0.8 mm four-layer carrier** to route around the DAC and battery-connector cutouts. The XIAO and both original Adafruit boards stay intact. J1 land 18 mates with LCD flex pin 1, and J2 land 6 mates with touch flex pin 1. Both are ground. The backlight resistors, GPIO assignments and separate chip selects follow the preceding electrical design. [Routed board](pcb/carrier.kicad_pcb) · [Connection and pad table](pcb/connections.csv)

The STEP, print files and fit sheet use a portrait rear-view datum with the USB edge at the top. The CSV gives XY coordinates from the bottom-left corner in that view. The KiCad layout uses the panel drawing datum with the grip to the right, a quarter-turn from the STEP. The portrait board blank matches this revision's routed outline and locating holes.

The CAD build checks solid intersections, panel posts, battery clearance, port corridors, connector latch sweeps, rear-cover removal at seven offsets and connected watertight print meshes. The copper check reads back the KiCad file and verifies the assigned lands, net connectivity, inner and outer copper spacing and board edges. Native KiCad DRC, the fabricator's 0.8 mm four-layer stack, shell deflection, real connector engagement and powered operation still require verification.

## Rebuild

Use Python with CadQuery 2.6.1, trimesh, Shapely 2 and Matplotlib. The offline viewer generator uses three.js 0.166.1. From the repository root run the following commands.

```sh
python touchscreen_28/slim/board.py
python touchscreen_28/slim/portrait.py
python touchscreen_28/slim/fit_sheet.py
python touchscreen_28/slim/viewer.py /path/to/node_modules/three
node touchscreen_28/slim/verify_viewer.mjs
```

Set `CHROME_BIN` to a Chromium executable if it is installed outside the default location. The browser check runs offline.

The carrier sources reuse the published XIAO, Adafruit and Hirose land geometry recorded in the [component notes](../README.md#pcb-and-connections). The [life-size fit sheet](fit_sheet.pdf) includes the previous enclosure outline for comparison.
