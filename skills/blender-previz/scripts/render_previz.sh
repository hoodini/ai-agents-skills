#!/usr/bin/env bash
# Render a saved previz headless (the open Blender stays free), encode it and make a contact sheet.
#
# usage: render_previz.sh <file.blend> <scene> <out_basename> [jobs=2]
#
# Written next to the .blend:
#   frames_<base>/f####.jpg     every frame
#   <base>.mp4                  the whole film (H.264, crf 16)
#   <base>_part1.mp4, _part2... only when the film is longer than 30 s: video models take at most 30 s of
#                               reference video, so a longer previz is delivered in 30-second files
#   <base>_sheet.jpg            40 frames in a grid, to read the whole cut at a glance
# BLENDER=<path to blender.exe> overrides the default install path.
set -e
BLEND="$1"; SCENE="$2"; BASE="$3"; JOBS="${4:-2}"
BL="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.1/blender.exe}"
DIR="$(cd "$(dirname "$BLEND")" && pwd)"; FILE="$(basename "$BLEND")"
cd "$DIR"

INFO="$("$BL" -b "$FILE" --python-expr "import bpy; s = bpy.data.scenes['$SCENE']; print('PVZ', s.frame_start, s.frame_end, s.render.fps)" 2>/dev/null | grep '^PVZ' | tr -d '\r')"
read -r _ F0 F1 FPS <<< "$INFO"
[ -n "$FPS" ] || { echo "could not read scene '$SCENE' from $FILE"; exit 1; }
N=$((F1 - F0 + 1))
CH=$(( (N + JOBS - 1) / JOBS ))
mkdir -p "frames_$BASE"
rm -f "frames_$BASE"/f*.jpg
pids=()
for ((j = 0; j < JOBS; j++)); do
  a=$((F0 + j * CH)); b=$((a + CH - 1))
  [ "$a" -gt "$F1" ] && break
  [ "$b" -gt "$F1" ] && b=$F1
  "$BL" -b "$FILE" -S "$SCENE" -o "//frames_$BASE/f####" -F JPEG -s "$a" -e "$b" -a > "render_${BASE}_$j.log" 2>&1 &
  pids+=($!)
done
for p in "${pids[@]}"; do wait "$p"; done
GOT=$(ls "frames_$BASE" | grep -c '^f[0-9]*\.jpg$' || true)
[ "$GOT" -ge "$N" ] || { echo "only $GOT of $N frames were rendered: read render_${BASE}_*.log"; exit 1; }

ENC=(-c:v libx264 -pix_fmt yuv420p -crf 16 -preset slow -movflags +faststart)
ffmpeg -v error -y -framerate "$FPS" -start_number "$F0" -i "frames_$BASE/f%04d.jpg" "${ENC[@]}" "$BASE.mp4"
MAXF=$((30 * FPS))
if [ "$N" -gt "$MAXF" ]; then
  part=1; a=$F0
  while [ "$a" -le "$F1" ]; do
    n=$((F1 - a + 1)); [ "$n" -gt "$MAXF" ] && n=$MAXF
    ffmpeg -v error -y -framerate "$FPS" -start_number "$a" -i "frames_$BASE/f%04d.jpg" -frames:v "$n" "${ENC[@]}" "${BASE}_part$part.mp4"
    a=$((a + n)); part=$((part + 1))
  done
fi
# 40 frames spread evenly over the whole film, whatever its length
ffmpeg -v error -y -framerate "$FPS" -start_number "$F0" -i "frames_$BASE/f%04d.jpg" \
  -vf "select='eq(n\,0)+gt(floor(n*40/$N)\,floor((n-1)*40/$N))',scale=384:-2,tile=8x5" -frames:v 1 -q:v 3 "${BASE}_sheet.jpg"
echo "frames: $N at $FPS fps"
ls -1 "$DIR/$BASE"*.mp4 "$DIR/${BASE}_sheet.jpg"
