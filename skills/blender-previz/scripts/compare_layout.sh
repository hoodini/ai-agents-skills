#!/usr/bin/env bash
# Previz-versus-AI comparison for social, Neon Studio look, no regeneration needed.
#
# Full-bleed modes (each video fills its whole half, cropped to fit, no black around it):
#   wide_fill: 1920x1080, two halves side by side -> the 9:16 pair (top and bottom trimmed) or the 16:9 pair (sides trimmed)
#   tall_fill: 1080x1920, two halves stacked      -> the 16:9 pair (sides trimmed) or the 9:16 pair (top and bottom trimmed)
# Framed modes (whole picture kept, on a black stage with margins):
#   wide: 1920x1080, two 9:16 panels side by side -> 9:16 pair
#   tall: 1080x1920, two 16:9 panels stacked      -> 16:9 pair
#
# usage: compare_layout.sh <mode> <previz.mp4> <ai.mp4> <out.mp4> [TITLE_A="BLENDER INPUT"] [TITLE_B="AI OUTPUT"]
# Crop position in the fill modes: BIAS=0..1 (0.5 = centre; 0 = keep the top / left edge, 1 = the bottom / right edge).
# BIAS may be an ffmpeg expression of t with escaped commas, so the crop can follow the action and jump on cuts;
# scripts/crop_keys.py turns a list of (time, position) keys into such an expression.
# BIAS_A (previz panel) and BIAS_B (AI panel) override BIAS for one panel.
# Audio comes from the AI video. Both inputs are 30 s and are synced by time.
set -e
MODE="$1"; A="$2"; B="$3"; OUT="$4"; TA="${5:-BLENDER INPUT}"; TB="${6:-AI OUTPUT}"
BIAS="${BIAS:-0.5}"; BIAS_A="${BIAS_A:-$BIAS}"; BIAS_B="${BIAS_B:-$BIAS}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
case "$A" in /*|?:*) ;; *) A="$PWD/$A";; esac
case "$B" in /*|?:*) ;; *) B="$PWD/$B";; esac
case "$OUT" in /*|?:*) ;; *) OUT="$PWD/$OUT";; esac
cd "$HERE"
mkdir -p assets
[ -f assets/Anton-Regular.ttf ] || cp "C:/Users/User/Desktop/edit/fonts/Anton-Regular.ttf" assets/Anton-Regular.ttf
T="fontfile=assets/Anton-Regular.ttf"
ENC=(-t 30 -r 24 -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart)

fade() { # width height peak-alpha -> png that fades from dark at the top to clear
  local f="assets/fade_${1}x${2}_${3}.png"
  [ -f "$f" ] || ffmpeg -nostdin -y -v error -f lavfi -i "color=black:s=${1}x${2},format=rgba,geq=r=0:g=0:b=0:a='${3}*(1-Y/${2})'" -frames:v 1 "$f"
  echo "$f"
}
cover() { # panel-width panel-height bias -> scale to cover the panel, then crop at the bias position
  echo "fps=24,scale=${1}:${2}:force_original_aspect_ratio=increase:force_divisible_by=2:flags=lanczos,crop=${1}:${2}:(iw-${1})*(${3}):(ih-${2})*(${3})"
}

if [ "$MODE" = wide_fill ]; then
  CW=1920; CH=1080; PW=958; X2=962
  F=$(fade $PW 190 185)
  FG="[0:v]$(cover $PW $CH "$BIAS_A")[p];[1:v]$(cover $PW $CH "$BIAS_B")[s];\
[2:v]format=rgba,split[f1][f2];\
color=c=0x08080C:s=${CW}x${CH}:r=24:d=30[bg];\
gradients=s=${CW}x6:c0=0x17BCCF:c1=0x7A6BFF:x0=0:y0=0:x1=${CW}:y1=0:r=24:d=30,format=rgba[bar];\
color=c=0x08080C:s=${CW}x6:r=24:d=30[cover];\
[bg][p]overlay=0:0[a];[a][s]overlay=${X2}:0[b];[b][f1]overlay=0:0[c];[c][f2]overlay=${X2}:0[d];\
[d][bar]overlay=0:$((CH-6))[e];[e][cover]overlay=x='${CW}*t/30':y=$((CH-6))[g];\
[g]drawtext=$T:text='$TA':fontsize=46:fontcolor=white:x=30:y=24,\
drawtext=$T:text='$TB':fontsize=46:fontcolor=0x5DE1EE:x=${X2}+30:y=24,format=yuv420p[v]"
  ffmpeg -nostdin -y -v error -i "$A" -i "$B" -loop 1 -framerate 24 -i "$F" -filter_complex "$FG" -map "[v]" -map "1:a?" "${ENC[@]}" "$OUT"
  echo "$OUT"; exit 0
fi

if [ "$MODE" = tall_fill ]; then
  CW=1080; CH=1920; PH=958; Y2=962
  F1=$(fade $CW 330 200)       # tall fade: the top title sits below the app's own top bar
  F2=$(fade $CW 190 185)
  FG="[0:v]$(cover $CW $PH "$BIAS_A")[p];[1:v]$(cover $CW $PH "$BIAS_B")[s];\
color=c=0x08080C:s=${CW}x${CH}:r=24:d=30[bg];\
gradients=s=${CW}x4:c0=0x17BCCF:c1=0x7A6BFF:x0=0:y0=0:x1=${CW}:y1=0:r=24:d=30,format=rgba[bar];\
color=c=0x08080C:s=${CW}x4:r=24:d=30[cover];\
[bg][p]overlay=0:0[a];[a][s]overlay=0:${Y2}[b];[b][2:v]overlay=0:0[c];[c][3:v]overlay=0:${Y2}[d];\
[d][bar]overlay=0:${PH}[e];[e][cover]overlay=x='${CW}*t/30':y=${PH}[g];\
[g]drawtext=$T:text='$TA':fontsize=50:fontcolor=white:x=32:y=212,\
drawtext=$T:text='$TB':fontsize=50:fontcolor=0x5DE1EE:x=32:y=${Y2}+26,format=yuv420p[v]"
  ffmpeg -nostdin -y -v error -i "$A" -i "$B" -loop 1 -framerate 24 -i "$F1" -loop 1 -framerate 24 -i "$F2" -filter_complex "$FG" -map "[v]" -map "1:a?" "${ENC[@]}" "$OUT"
  echo "$OUT"; exit 0
fi

# ---- framed modes ----
if [ "$MODE" = wide ]; then
  CW=1920; CH=1080; PW=552; PH=980
  X1=378; Y1=76; X2=990; Y2=76
  TY1=18; TY2=18; FS=40; BARY=1072
else
  CW=1080; CH=1920; PW=1040; PH=586
  X1=20; Y1=330; X2=20; Y2=1026
  TY1=266; TY2=962; FS=44; BARY=1634
fi
R=28
MASK="assets/mask_${PW}x${PH}.png"
if [ ! -f "$MASK" ]; then
  hx=$(python -c "print(($PW-1)/2)"); hy=$(python -c "print(($PH-1)/2)")
  ffmpeg -nostdin -y -v error -f lavfi -i "color=white:s=${PW}x${PH},format=gray,geq=lum='if(gt(abs(X-$hx)\,$hx-$R)*gt(abs(Y-$hy)\,$hy-$R)\,255*clip($R+0.5-hypot(abs(X-$hx)-($hx-$R)\,abs(Y-$hy)-($hy-$R))\,0\,1)\,255)'" -frames:v 1 "$MASK"
fi
FG="[0:v]fps=24,scale=${PW}:${PH}:flags=lanczos,format=rgba[p];\
[1:v]fps=24,scale=${PW}:${PH}:flags=lanczos,format=rgba[s];\
[2:v]format=gray,split[m1][m2];\
[p][m1]alphamerge[pr];[s][m2]alphamerge[sr];\
color=c=0x08080C:s=${CW}x${CH}:r=24:d=30[bg];\
gradients=s=${CW}x5:c0=0x17BCCF:c1=0x7A6BFF:x0=0:y0=0:x1=${CW}:y1=0:r=24:d=30,format=rgba[bar];\
color=c=0x08080C:s=${CW}x5:r=24:d=30[cover];\
[bg][pr]overlay=${X1}:${Y1}[a];[a][sr]overlay=${X2}:${Y2}[b];\
[b][bar]overlay=0:${BARY}[c];[c][cover]overlay=x='${CW}*t/30':y=${BARY}[d];\
[d]drawtext=$T:text='$TA':fontsize=$FS:fontcolor=white:x=${X1}+(${PW}-text_w)/2:y=${TY1},\
drawtext=$T:text='$TB':fontsize=$FS:fontcolor=0x5DE1EE:x=${X2}+(${PW}-text_w)/2:y=${TY2},format=yuv420p[v]"
ffmpeg -nostdin -y -v error -i "$A" -i "$B" -loop 1 -framerate 24 -i "$MASK" -filter_complex "$FG" -map "[v]" -map "1:a?" "${ENC[@]}" "$OUT"
echo "$OUT"
