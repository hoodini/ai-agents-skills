#!/usr/bin/env python3
"""Check the encoded dimensions, duration, and audio of a local MP4."""

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys


def inspect(path):
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-protocol_whitelist", "file", "-f", "mov",
            "-show_entries", "format=duration:stream=codec_type,width,height:stream_disposition=attached_pic",
            "-of", "json", str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=15,
    )
    return json.loads(result.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--height", type=int, required=True)
    parser.add_argument("--seconds", type=float, required=True)
    parser.add_argument("--tolerance", type=float, default=0.25)
    parser.add_argument("--require-audio", action="store_true")
    args = parser.parse_args()
    if args.width <= 0 or args.height <= 0 or not math.isfinite(args.seconds) or args.seconds <= 0:
        parser.error("width, height and seconds must be positive and finite")
    if not math.isfinite(args.tolerance) or args.tolerance < 0:
        parser.error("tolerance must be nonnegative and finite")

    path = args.video.resolve()
    if path.suffix.lower() != ".mp4" or not path.is_file():
        parser.error("video must be an existing local MP4 file")

    try:
        data = inspect(path)
        streams = data.get("streams", [])
        duration = float(data.get("format", {}).get("duration", "NaN"))
    except FileNotFoundError:
        print("ffprobe is required", file=sys.stderr)
        return 2
    except (subprocess.SubprocessError, ValueError):
        print("Could not read MP4 metadata", file=sys.stderr)
        return 2

    video = next(
        (s for s in streams if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")),
        {},
    )
    width, height = video.get("width"), video.get("height")
    has_audio = any(stream.get("codec_type") == "audio" for stream in streams)
    problems = []
    if (width, height) != (args.width, args.height):
        problems.append("Unexpected encoded dimensions")
    if not math.isfinite(duration) or abs(duration - args.seconds) > args.tolerance:
        problems.append("Duration outside the requested tolerance")
    if args.require_audio and not has_audio:
        problems.append("Missing audio stream")
    print(json.dumps({
        "width": width, "height": height,
        "duration_seconds": duration if math.isfinite(duration) else None,
        "has_audio_stream": has_audio, "problems": problems,
    }, indent=2))
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
