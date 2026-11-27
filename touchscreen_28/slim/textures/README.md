# Touchscreen 28 surface maps

The standalone viewer embeds the following photographs. Planar projection in the assembly’s millimetre datum keeps the artwork registered while the model rotates or explodes. Upward-facing surfaces inside each registered rectangle receive the image. The remaining faces use the component material. Surface maps do not change mechanical dimensions.

| Map | Source and registration |
|---|---|
| DAC top | Adafruit #6309 overhead product photo, cropped to the 31.75 × 25.40 mm PCB outline. The jack extends beyond the image and retains its CAD material. [Adafruit photograph](https://cdn-shop.adafruit.com/970x728/6309-04.jpg) |
| microSD breakout top | Adafruit #4682 overhead photo. The mounting holes establish orientation on the 25.40 × 22.86 mm board. [Adafruit photograph](https://cdn-shop.adafruit.com/970x728/4682-07.jpg) |
| XIAO top | Seeed Studio’s XIAO ESP32S3 Plus product photo, registered between the USB nose and the opposite PCB edge. [Seeed Studio photograph](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/xiaoesp32s3plus.png) |
| Cell face | Project owner’s photo of the 103450 pack. The crop includes the real cell markings, foil and taped lead edge. Unobstructed laminate supplies the fill where the connector obscures the pouch. Neutral balance uses the bare foil. |
| LCD flex, touch flex and panel back | Project owner’s rear-view ruler photo of the YT280S030-DCT. The two ribbon samples cover their respective straight return legs. A clear patch of the metal backing supplies the backplate finish. These surface details are photographic references for the fitted module. |

PLA, solder mask, connector housings, plated contacts, foil and glass each use their own physically based material. The PLA layer pitch in the rendering is 0.20 mm. The studio environment supplies the broad reflections. The optional screen-space ray pass traces a reflected ray and a short shadow ray against the current depth image. Off-screen surfaces use the studio environment.
