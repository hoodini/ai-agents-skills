#!/usr/bin/env bash
# Full-bleed side-by-side for a 1:1 pair on a 1920x1080 canvas, same look as compare_layout.sh wide_fill.
# Each square video is scaled to the full height and trimmed left and right to fill its half,
# so about 11% of the width is lost and nothing is black around it.
#
# usage: compare_square_fill.sh <previz.mp4> <ai.mp4> <out.mp4> [TITLE_A="BLENDER INPUT"] [TITLE_B="AI OUTPUT"]
# BIAS=0..1 moves the crop window sideways (0.5 = centre; lower keeps more of the left). It may be an
# ffmpeg expression of t with commas escaped, e.g. BIAS='if(lt(t\,10)\,0.5\,0.2)'.
# Audio comes from the AI video. Both inputs are 30 s and are synced by time.
set -e
A="$1"; B="$2"; OUT="$3"; TA="${4:-BLENDER INPUT}"; TB="${5:-AI OUTPUT}"
BIAS="${BIAS:-0.5}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
case "$A" in /*|?:*) ;; *) A="$PWD/$A";; esac
case "$B" in /*|?:*) ;; *) B="$PWD/$B";; esac
case "$OUT" in /*|?:*) ;; *) OUT="$PWD/$OUT";; esac
cd "$HERE"
mkdir -p assets
[ -f assets/Anton-Regular.ttf ] || cp "C:/Users/User/Desktop/edit/fonts/Anton-Regular.ttf" assets/Anton-Regular.ttf
T="fontfile=assets/Anton-Regular.ttf"
CW=1920; CH=1080; PW=958; X2=962
F="assets/fade_${PW}x190_185.png"
[ -f "$F" ] || ffmpeg -y -v error -f lavfi -i "color=black:s=${PW}x190,format=rgba,geq=r=0:g=0:b=0:a='185*(1-Y/190)'" -frames:v 1 "$F"
FG="[0:v]fps=24,scale=-2:${CH}:flags=lanczos,crop=${PW}:${CH}:(iw-${PW})*(${BIAS}):0[p];\
[1:v]fps=24,scale=-2:${CH}:flags=lanczos,crop=${PW}:${CH}:(iw-${PW})*(${BIAS}):0[s];\
[2:v]format=rgba,split[f1][f2];\
color=c=0x08080C:s=${CW}x${CH}:r=24:d=30[bg];\
gradients=s=${CW}x6:c0=0x17BCCF:c1=0x7A6BFF:x0=0:y0=0:x1=${CW}:y1=0:r=24:d=30,format=rgba[bar];\
color=c=0x08080C:s=${CW}x6:r=24:d=30[cover];\
[bg][p]overlay=0:0[a];[a][s]overlay=${X2}:0[b];[b][f1]overlay=0:0[c];[c][f2]overlay=${X2}:0[d];\
[d][bar]overlay=0:$((CH-6))[e];[e][cover]overlay=x='${CW}*t/30':y=$((CH-6))[g];\
[g]drawtext=$T:text='$TA':fontsize=46:fontcolor=white:x=30:y=24,\
drawtext=$T:text='$TB':fontsize=46:fontcolor=0x5DE1EE:x=${X2}+30:y=24,format=yuv420p[v]"
ffmpeg -y -v error -i "$A" -i "$B" -loop 1 -framerate 24 -i "$F" -filter_complex "$FG" -map "[v]" -map "1:a?" \
  -t 30 -r 24 -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart "$OUT"
echo "$OUT"
