---
name: video-to-landing-page
description: Turn any video into a cinematic scroll-driven landing page — Apple-style hero where scrolling progresses the visible frame through the video. Use when the user provides a video file and asks for "a landing page from this video", "scroll-frame website", "Apple-style scroll site", "hero that scrubs the video", "like the GitHub Copilot landing", or any equivalent. Extracts N evenly-spaced frames via ffmpeg, builds a self-contained HTML page with a sticky hero + JS scroll listener that swaps the visible frame as you scroll, plus headline, sections and CTA below. For YUV.AI pages the look comes from the yuv-design-system skill (Neon Studio); for any other project it follows that brand, or a palette picked from the video. Output is one folder with `index.html` and a `frames/` directory — drop on any static host.
---

# Video → Scroll-Driven Landing Page

Build a cinematic landing page where the hero is a video playing **on scroll** instead of time — like Apple product pages or the GitHub Copilot landing. Frames are extracted from the source video and swapped as the user scrolls; below the sticky hero, normal-scroll sections carry copy and CTA.

## When to invoke

- User drops a video and asks for a **landing page**, **scrolling site**, **scroll-frame hero**, or **website from a video**
- Mentions of "Apple-style scroll", "GitHub Copilot landing", "scrub-on-scroll", "frame on scroll"
- Hebrew equivalents: "דף נחיתה מסרטון", "אתר עם גלילה", "סרטון בגלילה"

## Save location

**Default:** `~/Documents/yuv-projects/landings/<slug>/` — always save landing pages here so you can find them again. Create the parent directory if missing.

```bash
mkdir -p ~/Documents/yuv-projects/landings
cd ~/Documents/yuv-projects/landings
# Build <slug>/ here.
```

Final path: `~/Documents/yuv-projects/landings/<slug>/`. Tell the user where the landing lives at the end of every build.

---

## Workflow (8 steps)

1. **Probe the source** — `ffprobe` for duration, fps, dimensions, audio.
2. **Pick frame count** — default `80`. Floor `40` (choppy if lower), ceiling `160` (heavy page). Choose by duration: ≤10s → 50, 10–30s → 80, 30–60s → 120, >60s → 160.
3. **Decide output directory** — default `~/Documents/yuv-projects/landings/<slug>/`. The `<slug>` is short, derived from the video name or the topic. Override only on explicit request.
4. **Extract frames** — run `references/extract-frames.py <source-video> <output-dir> [count]`. Outputs `output-dir/frames/f_0001.jpg`… with consistent JPG quality 82 and a max-width of 1920 (downscaled if source is larger).
5. **Copy and customise** `references/landing-template.html` into `output-dir/index.html`:
   - Replace the `__FRAMES__` placeholder with `<img>` tags for each frame (the build script does this for you when you pass `--build-html`).
   - Fill in `__HEADLINE__`, `__TAGLINE__`, `__CTA_TEXT__`, `__CTA_HREF__`, sections.
   - For Hebrew content: set `<html lang="he" dir="rtl">`; the template then switches to Assistant (see `references/design-notes.md`).
6. **Optimise frames** — the build script already scales to 1920px max-width. If the page total weight is > 12 MB, drop quality to 75 or reduce frame count.
7. **Preview** — `python -m http.server` inside the output directory and open `http://localhost:8000`. Scroll feels buttery on a decent machine.
8. **Deploy** — drop the folder on Vercel/Netlify/Cloudflare Pages. No build step needed.

## The scroll mechanic

- Outer scroller `.scroll-stage` height set in viewport units (default `600vh` = scroll 5 screens to traverse all frames).
- Sticky hero `position: sticky; top: 0; height: 100vh` containing all frames absolutely positioned and hidden except the active one.
- Scroll listener computes `progress = scrolledIntoStage / scrollableHeight` clamped 0–1.
- `idx = floor(progress * (N - 1))` — swap the `.active` class to that frame.
- Wrap the listener in `requestAnimationFrame` to keep 60fps.

## Design rules

- **YUV.AI project:** take the look only from `yuv-design-system` (Neon Studio, v5). The template already wears it.
- **Any other project:** use that brand's own colours, fonts and logo, or pick a palette from the video itself. Do not apply yuv-design-system.
- Hero overlays are **subtle**: one headline low in the frame on a fade, no box behind the text.
- Below-hero sections alternate white reading bands and black bands. Headlines in Inter Tight 500 sentence case, body in Inter at 17 to 20px, one main button as a pill.
- For Hebrew: respect RTL, Assistant 700 for headlines and Assistant 400 to 600 for body.

## File references

| File | Purpose |
| --- | --- |
| `references/extract-frames.py` | ffmpeg-based frame extractor; optionally builds the full HTML in one go |
| `references/landing-template.html` | Self-contained landing-page skeleton with the scroll mechanic |
| `references/design-notes.md` | Typography, palette, and motion defaults |
