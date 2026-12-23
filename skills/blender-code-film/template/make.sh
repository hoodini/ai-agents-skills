#!/bin/bash
# make.sh NAME SCALE SPP    the whole take. Motion check: ./make.sh motion 0.25 8    Final: ./make.sh final 1 0 (0 = samples per world).
# Resumable. FPS=60 for 60 frames a second (use another NAME). LOGO=mark.png adds a watermarked copy (TITLE and OWNER set its text).
source "$(dirname "$0")/env.sh"; NAME=${1:-final}; O="$BD/$NAME"; mkdir -p "$O/exr" "$O/png"; T0=$SECONDS; prepare || exit 1
for w in ${WORLDS:-0 2 1}; do bl shoot.py -- "$BD" $w all ${3:-0} ${2:-1} "$O/exr" >> "$O/log.txt" 2>&1 || { echo "world $w failed"; tail -15 "$O/log.txt"; exit 1; }; echo "world $w done at $((SECONDS-T0))s"; done
cd "$ROOT/src"; "$PY" grade.py "$BD" "$O/exr" "$O/png" all 8 && "$PY" sound.py "$BD" "$O/audio.wav" || exit 1
V="scale=trunc(iw/2)*2:trunc(ih/2)*2:out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"; E="-c:v libx264 -preset slow -crf 15 -profile:v high -c:a aac -b:a 320k -movflags +faststart -t 30"
ffmpeg -v error -y -framerate $FPS -i "$O/png/p%04d.png" -i "$O/audio.wav" -vf "$V" $E "$ROOT/film_${NAME}_clean.mp4" || exit 1
if [ -n "$LOGO" ]; then "$PY" watermark.py "$O/mark.png" "$LOGO" && ffmpeg -v error -y -framerate $FPS -i "$O/png/p%04d.png" -i "$O/mark.png" -i "$O/audio.wav" -filter_complex "[1][0]scale2ref=w=iw:h=ih[m][v];[v][m]overlay,$V[o]" -map "[o]" -map 2:a $E "$ROOT/film_${NAME}.mp4" || exit 1; fi
"$PY" "$ROOT/scan.py" "$O"; ls -la "$ROOT"/film_${NAME}*.mp4; echo "TOTAL $((SECONDS-T0))s"
