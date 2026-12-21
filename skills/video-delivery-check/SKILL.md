---
name: video-delivery-check
description: Check a finished MP4 against the delivery brief after a render, export, or interrupted video job. Use for video handoff, format checks, wrong aspect ratio, missing audio, or an existing render with no output file.
---

# Video Delivery Check

Use this skill when an editor or client needs a specific rendered file. Get the expected encoded width and height, target duration, allowed duration tolerance, and whether an audio track is required. Use the operator's chosen values when the brief permits several exports.

## Quick start

Run this from the skill folder with Python 3 and `ffprobe` installed. Use the path of the already exported MP4. For a 15-second vertical delivery with audio:

```bash
python3 scripts/check_delivery.py render.mp4 --width 1080 --height 1920 --seconds 15 --tolerance 0.25 --require-audio
```

The script reports dimensions, container duration, audio stream presence, and mismatches in JSON. Exit `0` means the requested metadata matched, `1` means a mismatch, and `2` means the path or metadata could not be checked. The dimension check uses encoded dimensions, so inspect playback orientation separately when the file has rotation metadata.

## Deliver an existing render

1. If the file is missing and a provider has already accepted an asynchronous job, keep its original receipt. Query the original job once using the provider's supported lookup, or ask the operator for its most recent status. Record a pending or failed job. Record a successful job without a usable output as incomplete delivery. Keep the original task ID for any further work.
2. Once the authorized file is available, apply the metadata check to the exact file intended for handoff. If a re-encode or crop is needed, save it separately and check the derived file again.
3. Open the file and review the start, middle, and end. Check playability, crop, caption language and timing, and whether the intended audio is audible. The presence of an audio stream alone says nothing about its contents. Record who reviewed the final file, the filename, and the remaining issues before marking it ready to send.

## Resources

- [FFprobe options](https://ffmpeg.org/ffprobe.html)
- [Seedance task lookup](https://docs.acedata.cloud/en/guides/seedance/seedance_tasks) is an example of retrieving an existing job by ID. The metadata checker runs locally after the operator has an MP4. The Ace Data Cloud team authored this example.
