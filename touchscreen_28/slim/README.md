# 2.8-inch portrait player

**58.55 × 117 × 12.9 mm** at the maximum envelope. The main body is 57 mm wide and tapers to 11.3 mm thick through the middle. A local 1.55 mm widening encloses the installed card. USB-C exits at the top and headphones plug into the side. Both remain usable with the cover installed.

[Interactive model](https://tunasafa.github.io/mp3-player-enclosure/touchscreen_28/slim/preview.html) · [Assembly STEP](assembly.step) · [Life-size comparison and fit sheet](fit_sheet.pdf) · [KiCad carrier](pcb/carrier.kicad_pcb)

[![Path-traced studio view and open rear of the Touchscreen 28 player](overview.png)](https://tunasafa.github.io/mp3-player-enclosure/touchscreen_28/slim/preview.html)

| Outside dimensions | Previous model | Portrait model |
|---|---:|---:|
| Maximum width | 82 mm | 58.55 mm |
| Length | 92 mm | 117 mm |
| Maximum thickness | 14.4 mm | 12.9 mm |
| Bounding footprint | 7,544 mm² | 6,850 mm² |
| Bounding-box volume | 108.63 cm³ | 88.37 cm³ |

The maximum portrait envelope is 23.45 mm narrower and 25 mm longer. The card pocket adds width locally along one edge. The full-size overlay on the fit sheet shows this trade at hand-held scale.

## How the parts fit

- The YT280S030-DCT loads into the tray from the rear. The 0.40 mm front lip covers at least 0.90 mm of the glass border around the full window and leaves the active area clear. A 0.15 mm trial tape layer sets the glass face 0.55 mm behind the front. The module pocket has 0.20 mm lateral clearance per side. The CAD includes the four 0.95 mm locating posts from the drawing. Both 0.5 mm flexes fold onto the component side of the carrier, contacts toward the screen. The trial bend radii are 1.70 mm for the LCD and 2.95 mm for touch. In the closed KiCad socket models the two stiffeners interfere with the jaws. Verify actual engagement and latch closure before committing these locations to copper.
- The intact Adafruit #6309 DAC sits in a cutout in the carrier at the top of the player. The carrier substrate clears the DAC board edge by 0.50 mm. The DAC sits directly above the display, with 0.25 mm clearance above the rear locating posts. Its existing jack faces the side wall. An eight-wire loom joins the DAC to J3.
- The XIAO ESP32-S3 Plus and the Adafruit #4682 microSD board mount on the carrier. The SD board sits on 0.30 mm shims and short soldered pins. Trim the pin tails to a maximum 0.25 mm below the carrier. The roof tapers above the SD board and ribbons. The open-lid model reserves space for each connector latch.
- One cell lies across the lower grip. The factory 103450 manual specifies 50 × 34 × 10 mm. The model uses that size for the pouch. The sample was measured at about 50 × 33 × 9 mm. Across the full larger envelope, the nominal thickness is **0.60 mm front skin + 0.15 mm liner + 10.00 mm cell + 1.50 mm overhead + 0.65 mm rear skin**. The lead exits at the taped short edge, runs above the side buttons and plugs into J4 on the carrier. The battery-side plug follows the JST PHR-2 drawing. Verify polarity and confirm the pack supplier’s expansion allowance before closure.
- **Three side buttons** sit on the edge opposite the headphone jack: volume up, volume down and play. The [printed caps](buttons.stl) slide in from inside the rear cover. Their flanges hold them in place, and they stand 0.4 mm proud of the side.

## Closures and card service

Latch the card on the breakout before installing the lid. The Adafruit footprint supplies the seated position, including the exposed card edge. The enclosed pocket gives its rear edge about **0.30 mm clearance** to a **1.15 mm nominal wall**. With the cover removed, the card can travel outward above the tray. Check the actual card in both seated and released positions. The reader STEP has rigid contacts.

The 0.50 mm outer step on the tray registers 0.60 mm into the cover, with 0.15 mm lateral and axial trial clearances. The screen has a continuous flat tape land. The four blind screw pilots and 2.92 × 1.0 mm counterbores provide flat under-head washer lands. The USB and headphone connectors have stepped entry bores, face lands and a 0.20 mm axial trial gap ahead of the connector faces. Try your actual plugs and their moulded shoulders. Any future gasket needs a thickness and compression check against these lands. The connector mouths are exposed and ingress performance is untested.

## Inspect the assembly

Open **Inside** to see the carrier in place. Select a component to read its source and its assembled width, length and height. **Isolate** hides the surrounding parts. **Exploded** separates the layers. USB-C and Headphones centre on their openings. **Internal card** removes the lid and frames the seated card and breakout. **Measure** gives the distance between two picked mesh surfaces in the assembled position, including when parts are separated on screen. Clearance volumes are available under **Part visibility**.

**Path tracing** sends camera rays through a bounding-volume hierarchy of the visible assembly triangles. The renderer samples four fixed rectangular studio lights and a diffuse studio environment, checks shadow rays against the geometry and follows diffuse and glossy bounces through four path segments. A transmissive cover-glass surface sits in front of the separately lit LCD. Light reflects from surfaces outside the camera frame. The 3D view includes a studio floor beneath the player to show its cast shadow. The floor is excluded from measurements and exports.

The viewer opens in the fast preview. Select **Path tracing** to enable progressive lighting. When the camera settles, a progress bar fills as the GPU accumulates the image and disappears when the render is complete. An edge-preserving filter smooths the early passes and eases off as more samples arrive. Moving or separating components restarts accumulation. Turning **Path tracing** off selects the raster preview. WebGL 2 devices without floating-point render targets use the raster preview. Photographic maps are registered to the boards, battery label, display back and both ribbons. [Texture sources](textures/README.md)

**Screen** frames the LCD straight on. Its 240 × 320 Now Playing interface covers the 43.2 × 57.6 mm active area. Tap the transport controls or seek bar to try three demo tracks. The illustrated sleeve, track data and playback clock run locally in the viewer. Audio playback and the hardware firmware are outside this display preview.

The DAC and microSD solids come from the Adafruit STEP assemblies. The XIAO uses the Plus V1.0 board outline, drilled lands and component placements. Its USB-C connector, shield, switches and antenna socket reuse Seeed package geometry. The expansion connector is reconstructed from its package dimensions. The factory drawing supplies the panel outline, glass, active area, posts and flex lengths. The pouch, PH plug and battery socket use factory dimensions and connector drawings. The wiring paths, screw choice and folded ribbon shape still need a physical trial. [Component sources and registration](vendor/README.md)

The 0.30 mm reinforced tips enter a 0.15 mm gap in the rigid, closed-latch KiCad geometry. The remaining CAD overlaps are **3.42 mm³ at J1** and **1.26 mm³ at J2**. Both are confined to the insertion zone. The manufacturer specifies a 0.30 mm flex. The first PLA trial must establish the actual seated height, reach and latch movement before ordering the board.

## First print

1. Print the [front tray](tray.stl), [rear cover](lid.stl), [button caps](buttons.stl) and [carrier blank](carrier_blank.stl) at 100% in millimetres. They are oriented for printing. Inspect the sliced paths at the thin skins, front lip and lid step. The two raised ends of the rear cover sit on the bed, with a shallow span beneath the tapered middle that may need support.
2. Print the A4 sheet at actual size and measure its 50 mm bar. Lower the unpowered display into the front tray from the rear, glass toward the window. Check the border and touch area before applying a continuous tape ring. Keep the flexes accessible above the back of the panel. Place the blank on its two locators. Align the printed artwork with the holes and try both sockets at their installed height. The board top is 6.38 mm from the outer front, and the trial flex centre plane is 7.055 mm. The stiffeners should enter straight and the controller island should lie flat. [Fit sheet](fit_sheet.pdf)
3. Try the 50 × 34 × 10 mm dummy, the three button caps, USB plug, card and headphones. For the first closure, use a dummy cell to check skin stiffness and clearance under hand pressure. The four screw positions are sized for a low-head M1.4 × 6 mm trial screw, with a 1.05 mm pilot, 1.6 mm clearance bore and 2.92 × 1.00 mm head recess. Check the actual head and screw grip in the print. Measure the combined head and washer thickness against the recess.
4. Before ordering the carrier, check flex reach and latch access on the real hardware, qualify the thin shells on the printer and verify connector polarity. The breadboard adapters remain bench tools. The existing USB-powered SD, DAC and display bring-up steps still apply. [Bench sequence](../README.md#usb-powered-bring-up)

## Carrier and checks

**[Order, solder and test the carrier board](pcb/README.md)**

Revision B is a 0.8 mm four-layer board with a solid ground layer. It adds a battery socket, faster charging, power switching, backlight dimming, battery measurement and the three side buttons. The XIAO and both Adafruit boards stay intact. J1 land 18 mates with LCD flex pin 1, and J2 land 6 mates with touch flex pin 1. Both are ground.

The STEP, print files and fit sheet use a portrait rear-view datum with the USB edge at the top. The CSV gives XY coordinates from the bottom-left corner in that view. The KiCad layout uses the panel drawing datum with the grip to the right, a quarter-turn from the STEP. The portrait board blank matches this revision's routed outline and locating holes.

The CAD build checks solid intersections, panel posts, battery clearance, both plug corridors, battery plug removal, button travel and retention, the closed card wall, open-back card travel, bonding and washer lands, connector latch sweeps, rear-cover removal at seven offsets and connected watertight print meshes. KiCad 9.0.9 checks the schematic, the board rules, every connection and the match between the two. Shell deflection, real connector engagement and powered operation still require verification.

## Rebuild

Use Python with CadQuery 2.6.1, trimesh, Shapely 2 and Matplotlib. The standalone viewer embeds Three.js, three-gpu-pathtracer and three-mesh-bvh, including their licences. Install the pinned JavaScript packages in a temporary build directory. From the repository root run the following commands.

```sh
python touchscreen_28/slim/portrait.py
python touchscreen_28/slim/fit_sheet.py
npm install --prefix /tmp/mytunas-viewer --no-audit --no-fund --save-exact three@0.166.1 three-gpu-pathtracer@0.0.23 three-mesh-bvh@0.8.3 xatlas-web@0.1.0
python touchscreen_28/slim/viewer.py /tmp/mytunas-viewer/node_modules/three
node touchscreen_28/slim/verify_viewer.mjs
```

The board is generated from [circuit.py](circuit.py). Changing the circuit or a position needs KiCad 9, its footprint library and [Freerouting](https://github.com/freerouting/freerouting). `KICAD_PYTHON` is the Python inside KiCad.

```sh
cd touchscreen_28/slim
python circuit.py && python make_schematic.py
$KICAD_PYTHON make_board.py place /path/to/footprints /tmp/carrier.dsn
java -jar freerouting.jar --gui.enabled=false --router.optimizer.enabled=false -de /tmp/carrier.dsn -do pcb/carrier.ses -mp 40
$KICAD_PYTHON make_board.py finish /path/to/footprints pcb/carrier.ses
kicad-cli pcb drc --schematic-parity --severity-all pcb/carrier.kicad_pcb
python make_fab.py "$(which kicad-cli)"
```

Set `CHROME_BIN` to a Chromium executable if it is installed outside the default location. The browser check runs offline. It checks the shadow of an off-camera blocker and the reflection of an off-camera luminous card in a mirror. Set `CHROME_ANGLE=metal` to exercise the native GPU in Chrome on macOS.

The carrier sources reuse the published XIAO, Adafruit and Hirose land geometry recorded in the [component notes](../README.md#pcb-and-connections). The [life-size fit sheet](fit_sheet.pdf) includes the previous enclosure outline for comparison.
