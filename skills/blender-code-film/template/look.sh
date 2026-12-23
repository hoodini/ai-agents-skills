#!/bin/bash
# look.sh "world:frames world:frames" COLS NAME    chosen frames through the whole chain. Env: SPP (24) SCALE (0.5). A new NAME every round.
source "$(dirname "$0")/env.sh"; prepare || { echo "prepare failed"; exit 1; }
O="$BD/$3/exr"; P="$BD/$3/png"; mkdir -p "$O" "$P"; L=""
for q in $1; do s=${q%%:*}; f=${q#*:}; L="$L,$f"; bl shoot.py -- "$BD" $s $f ${SPP:-24} ${SCALE:-0.5} "$O" > "$BD/$3/log$s.txt" 2>&1 || { tail -15 "$BD/$3/log$s.txt"; exit 1; }; grep "avg" "$BD/$3/log$s.txt" | tail -1; done
U=$(echo ${L#,} | tr ',' '\n' | sort -n | uniq | paste -sd,)
(cd "$ROOT/src" && "$PY" grade.py "$BD" "$O" "$P" $U 6) || exit 1
F=(); for i in ${U//,/ }; do F+=("$P/p$(printf %04d $i).png"); done; "$PY" "$ROOT/sheet.py" "$BD/$3.png" 640 $2 "${F[@]}" && echo "$BD/$3.png"
