#!/usr/bin/env bash
# Submit a Seedance 2.5 job from a prompt file through the Higgsfield CLI and print its job id.
# usage: hf_seedance.sh <prompt_file> <aspect> <video_ref_id> "<image ids, space separated>" draft
#        hf_seedance.sh <prompt_file> <aspect> <video_ref_id> "<image ids>" final <draft_job_id> [resolution=4k]
# DUR=<seconds> sets the length of a draft (default 30; a final always renders its draft's full length).
# The prompt goes in on stdin so Hebrew text survives the Windows command line.
set -e
PF="$1"; AR="$2"; VID="$3"; IMGS="$4"; MODE="$5"; DJ="$6"; RES="${7:-4k}"
DUR="${DUR:-30}"
args=(seedance_2_5 --mode omni_reference --duration "$DUR" --aspect_ratio "$AR" --generate_audio true --video-references "$VID")
for i in $IMGS; do args+=(--image-references "$i"); done
if [ "$MODE" = draft ]; then
  args+=(--draft true --resolution 480p)
else
  args+=(--draft_job_id "$DJ" --resolution "$RES" --bitrate_mode high)
fi
higgsfield generate create "${args[@]}" --json < "$PF" | python -c "
import sys, json
s = sys.stdin.read()
i = min(x for x in (s.find('{'), s.find('[')) if x >= 0)
d = json.loads(s[i:])
d = d[0] if isinstance(d, list) else d
# Without --wait the CLI returns the job id(s) as plain strings.
print(d if isinstance(d, str) else d.get('id'))
"
