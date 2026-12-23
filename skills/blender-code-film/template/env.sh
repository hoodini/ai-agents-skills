# Finds Python and Blender. Override with environment variables: PY=/path/to/python BLENDER=/path/to/blender
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && (pwd -W 2>/dev/null || pwd))"; export PYTHONUTF8=1
if [ -z "$PY" ]; then for p in "$ROOT/.venv/Scripts/python.exe" "$ROOT/.venv/bin/python" "$(command -v python3)" "$(command -v python)"; do [ -x "$p" ] && PY="$p" && break; done; fi
if [ -z "$BLENDER" ]; then for b in "$(command -v blender)" "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" "/Applications/Blender.app/Contents/MacOS/Blender"; do [ -x "$b" ] && BLENDER="$b" && break; done; fi
[ -x "$BLENDER" ] || { echo "Blender 5.1 not found: set BLENDER=/path/to/blender"; exit 1; }
"$PY" -c "import numpy, scipy, cv2, OpenEXR, numba, PIL" 2>/dev/null || { echo "Python packages missing: pip install -r requirements.txt (or set PY)"; exit 1; }
export FPS="${FPS:-30}"; BD="$ROOT/build"; mkdir -p "$BD"
bl(){ (cd "$ROOT/src" && "$BLENDER" -b --factory-startup --python-exit-code 1 -P "$@"); }
prepare(){ [ -f "$BD/agx.npz" ] || bl lut.py -- "$BD/agx.npz" >/dev/null 2>&1 || return 1; bl shoot.py -- "$BD" world >/dev/null 2>&1 || return 1; (cd "$ROOT/src" && "$PY" flight.py "$BD"); }
