# mytunas — 2.8-inch touchscreen MP3 player

> *I got tired of renting my music.*

**Touchscreen 28 is the active prototype.** The next PLA fit build uses the one-cell portrait enclosure in `touchscreen_28/slim/`. The body is **57 mm wide**, with a local **58.55 mm** width over the enclosed microSD card. It is **117 mm long** and **12.9 mm thick** at the ends, tapering to **11.3 mm** in the middle.

**[Open the interactive Touchscreen 28 viewer](https://tunasafa.github.io/mp3-player-enclosure/touchscreen_28/slim/preview.html)**

[![Path-traced Touchscreen 28 with its Now Playing display, alongside the internal assembly](touchscreen_28/slim/overview.png)](https://tunasafa.github.io/mp3-player-enclosure/touchscreen_28/slim/preview.html)

## Progress

**27 December 2026: first picture on the real screen.** A XIAO ESP32-S3 Plus on a breadboard runs the music player on the 2.8-inch YT280S030.

<img src="hardware_bringup/first_player/first_picture.jpg" width="320" alt="The 2.8-inch screen lit up on a desk, showing a song title, playback buttons and volume, wired through two green adapters to a XIAO on a breadboard">

*The colours in this photo are reversed. The software has since been corrected to a dark background with an orange play button.*

| Part | Status |
|---|---|
| Screen and player interface | Working on the breadboard |
| Touch | Worked in a first test, then stopped responding. Connection being checked |
| Headphone sound | Not wired yet |
| Final circuit board | Design finished and checked in KiCad. Not made yet |

[Breadboard firmware](hardware_bringup/first_player/first_player.ino) · [Bring-up notes](hardware_bringup/README.md)

## Build the PLA fit prototype

Print the [front tray](touchscreen_28/slim/tray.stl), [rear cover](touchscreen_28/slim/lid.stl), [button caps](touchscreen_28/slim/buttons.stl) and [carrier blank](touchscreen_28/slim/carrier_blank.stl) at 100%. Start with the unpowered 2.8-inch YT280S030-DCT, its two flex tails and a dummy sized to the factory battery dimensions of 50 × 34 × 10 mm. Latch the microSD before closing the case. The card is serviced through the removable back. Check the continuous glass bonding land, lid register and the uncovered USB-C and headphone openings. Physical fit and powered testing are pending.

Open **Inside** to inspect the photographed board faces and both flexes, **Internal card** for the seated microSD, or **Exploded** for the assembly stack. The viewer opens in the fast preview. Select **Path tracing** to refine the lighting while the camera rests. A progress bar shows the render settling. Rotate the player to move the studio reflections across the cover glass. **Screen** opens the native-resolution Now Playing preview with an illustrated sleeve, track controls and a seek bar. Select a part for its CAD source and dimensions. The two closed-latch socket models show interference with the flex stiffeners. Checking both ribbons in the PLA assembly is the next design decision before ordering the PCB.

The custom carrier holds the Seeed XIAO ESP32S3 Plus and the intact Adafruit #4682 microSD breakout. It has sockets for both screen ribbons and the battery plug, a faster charger and three side buttons. The intact Adafruit #6309 DAC connects by a short harness. The separate breadboard adapters are for electrical bring-up.

[Assembly and printing instructions](touchscreen_28/slim/README.md) · [1:1 fit sheet](touchscreen_28/slim/fit_sheet.pdf) · [Assembly STEP](touchscreen_28/slim/assembly.step) · [Carrier board: order, solder and test](touchscreen_28/slim/pcb/README.md) · [Bench wiring and test sequence](touchscreen_28/README.md)

## Earlier designs

Development is paused on both designs. Their CAD, instructions and viewers are available for anyone who wants to build or revisit them.

| Design | Reference material |
|---|---|
| P04 clickwheel player, 115 × 60 × 12.9 mm | [Model and print files](revision_04/README.md) · [3D viewer](https://tunasafa.github.io/mp3-player-enclosure/revision_04/preview.html) |
| Model 02, 2.4-inch landscape touchscreen, 64 × 128 × 8.3 mm | [Model documentation](touchscreen_02/README.md) · [3D viewer](https://tunasafa.github.io/mp3-player-enclosure/touchscreen_02/preview.html) · [Model 02 PLA files](touchscreen_02/pla_fit/README.md) |

## Why this exists

Every month, another €10 disappears into a streaming service that decides what I can listen to, when, and on which devices. Skip limits, offline restrictions, algorithms picking songs for me, entire albums vanishing from catalogs overnight because some licensing deal fell through. And if I ever stop paying? Everything is gone.

I used to *own* music. I had files. I had albums. I could play them on whatever I wanted, wherever I wanted, forever. No subscription. No internet required. No corporation standing between me and a song.

So I'm building my own player: a physical device with a touchscreen, a headphone jack and a microSD card full of music that belongs to me. No accounts, no telemetry, no monthly fee.
