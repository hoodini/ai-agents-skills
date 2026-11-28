#!/usr/bin/env bash
# Contact sheet: sheet.sh <out.jpg> <cols> <cell_px> <img1> <img2> ...
set -e
out="$1"; cols="$2"; cell="$3"; shift 3
tmp="$(mktemp -d)"
i=0
for f in "$@"; do
  i=$((i+1))
  label="$(basename "$f" | sed 's/\.[a-z]*$//')"
  ffmpeg -y -v error -i "$f" -vf "scale=${cell}:${cell}:force_original_aspect_ratio=decrease,pad=${cell}:${cell}:(ow-iw)/2:(oh-ih)/2,drawtext=fontfile='C\:/Windows/Fonts/arial.ttf':text='${label}':x=6:y=6:fontsize=18:fontcolor=yellow:box=1:boxcolor=black@0.6" -q:v 3 "$tmp/$(printf '%03d' $i).jpg"
done
rows=$(( (i + cols - 1) / cols ))
ffmpeg -y -v error -start_number 1 -i "$tmp/%03d.jpg" -vf "tile=${cols}x${rows}" -frames:v 1 -q:v 3 "$out"
rm -rf "$tmp"
echo "$out"
