#!/bin/bash
# Copy every MP3 in a folder into the XIAO's flash (about 13.5 MB in total).
# Usage: hardware_bringup/first_player/load_music.sh ~/Music/test /dev/cu.usbmodemXXXX
# Without a port it only builds the image, so you can check that the songs fit.
set -euo pipefail
folder=${1:?Give a folder that contains .mp3 files}
port=${2:-}
repo=$(cd "$(dirname "$0")/../.." && pwd)
tools="$repo/.tools/arduino/data/packages/esp32/tools"
image="$repo/hardware_bringup/build/music.bin"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT

count=0
while IFS= read -r -d '' song; do
  name=$(basename "$song")
  cp "$song" "$stage/$(LC_ALL=C tr -cd 'A-Za-z0-9 ._-' <<<"${name%.*}" | cut -c1-48).mp3"
  count=$((count + 1))
done < <(find "$folder" -maxdepth 1 -type f -iname '*.mp3' ! -name '.*' -print0)
[ "$count" -gt 0 ] || { echo "No MP3 files in $folder"; exit 1; }

mkdir -p "$(dirname "$image")"
"$tools"/mklittlefs/*/mklittlefs -c "$stage" -b 4096 -p 256 -s 0xDE0000 "$image" ||
  { echo "These songs do not fit. Use fewer or smaller files."; exit 1; }
echo "$count song(s) ready in $image"
if [ -n "$port" ]; then
  "$tools"/esptool_py/*/esptool --chip esp32s3 --port "$port" write-flash 0x210000 "$image"
fi
