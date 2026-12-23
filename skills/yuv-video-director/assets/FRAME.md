---
version: neon-studio-v5
name: YUV.AI Neon Studio — Frame (video / frame layer)
description: >
  The frame.md form of yuv-design-system v5 "Neon Studio", for HyperFrames. It is a
  translation, not a second brand: every value here comes from yuv-design-system SKILL.md
  (§1 palette, §2 type, §3 shape, §6 motion, §8 assets, §11 slides). If the two ever
  disagree, yuv-design-system wins; change it there, then rewrite this file from it.
  Studio black is the stage, paper white carries dense reading frames, light comes from
  cyan and violet-blue, and one word per headline takes the cyan-to-violet gradient.
source: yuv-design-system SKILL.md v5 and tokens/neon-studio.css
unit: the frame — 1920×1080 primary; 9:16 and 1:1 documented
principle: atoms are sacred · composition is free · numbers come from the script

colors:
  # studio: the default stage
  bg:          "#08080C"   # stage black
  panel:       "#14141B"   # cards and chips on black
  panel-2:     "#1D1D26"   # raised chips, secondary surfaces
  indigo:      "#2A2A58"   # deep wash in backdrops
  on-dark:     "#FFFFFF"   # headlines and body on black
  on-dark-2:   "#B9B9C9"   # secondary text on black
  # the three lights
  violet:      "#4645AA"   # the wall wash; small labels on paper
  violet-2:    "#7A6BFF"   # bright violet, second data series
  cyan:        "#17BCCF"   # the neon sign; live accents, first data series
  cyan-2:      "#5DE1EE"   # cyan text on black: kickers, labels, punch words
  # paper: dense reading frames
  paper:       "#FFFFFF"
  mist:        "#F3F3F7"   # quiet panels and cards on paper
  line:        "#E4E4EC"
  ink:         "#0E0E14"   # text on paper
  ink-2:       "#44444F"
  muted:       "#74748A"
  # signals, never decoration
  live:        "#FF3B5C"   # the on-air dot only
  threat:      "#FF2D55"   # bugs and attackers only
  neon:        "linear-gradient(90deg,#17BCCF,#7A6BFF)"
  glow:        "conic-gradient(#17BCCF,#4645AA,#7A6BFF,#4645AA,#17BCCF)"

typography:
  # — Hebrew —
  he-display:    { fontFamily: "Assistant", weight: 700, tracking: "-.02em", lineHeight: "1.04–1.2" }
  he-lockup:     { fontFamily: "Karantina", weight: 700, note: "short titles over photos only; ~1.35× the Anton size" }
  he-body:       { fontFamily: "Assistant", weight: 500, lineHeight: 1.5, note: "700 for emphasis and captions" }
  he-torah:      { fontFamily: "Bona Nova SC", note: "Torah and Jewish content replaces the Hebrew faces" }
  # — English —
  en-display:    { fontFamily: "Inter Tight", weight: 500, tracking: "-.045em", lineHeight: 0.96, note: "sentence case" }
  en-lockup:     { fontFamily: "Anton", upper: true, lineHeight: 1, note: "short lockups, slams and badges only" }
  en-body:       { fontFamily: "Inter", weight: 400, lineHeight: 1.5, note: "labels and buttons 600" }
  readout:       { fontFamily: "JetBrains Mono", weight: 500-700, note: "code, terminal, URLs" }
  # — 1080p scale —
  hero:          { px: "110–160", note: "≤4 words" }
  section:       { px: "80–110" }
  card-title:    { px: "40–52" }
  body-min:      { px: 28, note: "legibility floor for any load-bearing line; chips and labels ≥ 24" }

spacing:
  pad-x: "5cqw"
  pad-y: "4.5cqw"
  gap-grid: "1.8cqw"
  card-pad: "2.4cqw"

components:
  studio-stage:
    ground: "{colors.bg}"
    washes: "a wide radial violet wash rgba(70,69,170,.42) high on one side, a cyan light rgba(23,188,207,.16) from the other, a low violet-2 glow rgba(122,107,255,.18)"
    bokeh: "soft drifting violet bokeh, seeded (mulberry32), seekable"
    description: "THE stage for covers, statements, numbers and the closer. Never a sky, never stars."
  phoenix-reveal:
    source: "assets/logo-phoenix.png or yuv-design-system assets/phoenix-mark-1024.png"
    description: "The logo moment: the real phoenix resolves from pixel blocks (16 → 8 → 4 → 2 → 1 px), then the name types in. It keeps its own colours. Never redraw or recolour it."
  gradient-word:
    background: "{colors.neon}, clipped to the text"
    description: "ONE key word per headline at most. Many headlines have none."
  card:
    studio: "{colors.panel} fill, radius 28–36, no shadow; depth is panel against black"
    paper: "{colors.mist} fill, radius 28–36"
    description: "One idea each. A card that takes focus gets a 1.5px {colors.neon} border."
  chip:
    media: "dark glass: rgba(20,20,27,.6) with backdrop-filter blur(14px), white text, radius 999"
    studio: "{colors.panel} fill, white or {colors.cyan-2} text, radius 999"
  captions:
    style: "dark glass strip, Assistant 700–800 or Inter 600, white; punch words {colors.cyan-2}"
    rule: "never over a face or other text; never blink"
  cta:
    backgroundColor: "#FFFFFF"
    text: "{colors.ink}, 600"
    rounded: "999px"
    ring: "{colors.glow}, one turn every 5s"
    description: "The white pill. The ring sits behind ONE pill per frame."
  progress:
    track: "rgba(255,255,255,.14) on black, {colors.line} on paper"
    fill: "{colors.neon}"
    description: "Act rail, timelines, progress."
  photo-fade:
    fill: "linear-gradient(to top,rgba(42,34,150,.92) 0%,rgba(42,34,120,.5) 24%,rgba(8,8,12,0) 56%)"
    description: "Under any text on a photo or a video. Text never sits on a box over media."
  wordmark:
    asset: "the phoenix mark and YUV.AI set in type, or yuv-design-system assets/wordmark.png up to 320px"
    placement: "bottom-end of every shareable frame"
---

# YUV.AI Neon Studio — Frame (video / frame layer)

> **Derived file.** The brand lives in `yuv-design-system` (SKILL.md v5). This is its HyperFrames
> translation. Never add a colour, font or rule here that isn't there.

## Overview

YUV.AI at frame scale is **Yuval's own studio at night**: a near-black room, a violet-blue wash on
the wall and one cyan neon light. Covers, statements, big numbers and the closer sit on **studio
black**. Dense reading frames may sit on **paper white**. White type leads; the brand colour is the
**cyan-to-violet gradient**, used as light and as one word, never as a filled page.

Hebrew: **Assistant 700** headlines and Assistant for every running line. English: **Inter Tight
500** headlines in sentence case, **Inter** text, **JetBrains Mono** for code and URLs.
**Karantina** and **Anton** are for short lockups only.

### Frame Craft Bar
- **Squint** — one element dominates at 3–6× its neighbour: the headline, a number, or the phoenix.
- **Silence** — frames read 40–55% empty; the dark room is the negative space.
- **Restraint** — one gradient word, one ringed pill, one lit card per frame.
- **Reference** — a cinematic product film shot in a real studio; failure looks like a SaaS card
  grid, a rainbow HUD, or anything that reads as AI-generated.

## The Frame

- **Primary:** 1920×1080. **Vertical:** 1080×1920. **Square:** 1080×1080.
- **Safe area:** `5cqw`. The stage bleeds full-frame.
- **Container law:** every ground sets `container-type: size`; use `cqw`/`cqh`, never `vw`. In a
  fixed-1920 composition px are fine (`cqw × 19.2 = px`).

## Frame Treatments

### 1 · Phoenix Cover (identity · studio)
**Focal** the phoenix resolving from blocks on one side; the title on the other, white, one
gradient word. **Chrome** a `cyan-2` kicker; the mark and name bottom-end. **Density** sparse.

### 2 · Feature Number (anchor · studio)
**Focal** one number in Inter Tight 500 (Assistant 700 in Hebrew), white or gradient, with a short
`on-dark-2` line under it. **Density** sparse.

### 3 · Statement (voice · studio or paper)
**Focal** a 2–3 line statement, at most one gradient word. **Chrome** a small kicker: `cyan-2` on
black, `violet` on paper. **Density** sparse.

### 4 · Card Catalog (the pieces · studio or paper)
**Focal** a headline over 3–4 cards (`panel` on black, `mist` on paper, radius 28–36), each with a
label, a title and one line. **Density** the one dense frame.

### 5 · Pipeline (process)
**Focal** a tapered `neon` guide line that draws itself between stages and carries the object from
one to the next; official logos and icons at the stops. **Density** standard.

### 6 · Loud Tile (emphasis · at most once per video)
**Focal** a `linear-gradient(135deg,#17BCCF,#7A6BFF)` tile with 1–3 words in black Anton (Karantina
in Hebrew), beside a big white headline on black.

### 7 · Closing Plate (closer · studio)
**Focal** the guide line closes into a ring that opens on the phoenix; then the name and
"LET'S FLY HIGH" in spaced caps with the gradient. **Chrome** yuv.ai + 3 socials (or the linktree);
one white pill inside the `glow` ring. *(Only this frame may fade out.)*

## Motion (from yuv-design-system §6)
- Move by transform, not by fading in from nothing. Light may fade.
- Elements are born from pixel blocks and leave the same way; a thin light sweep crosses a panel as it lands.
- Headlines type in with a cyan block cursor; the key word turns to gradient after the last letter.
- 3–5 acts that match the story; at an act break the world tilts away in 3D.
- Threats are a red glitch trace in `threat`, never the gradient and never the phoenix.
- Everything is seekable: no `Date.now()`, `Math.random()` (seed a mulberry32), `setTimeout`.

## Aspect-Ratio Behavior

| Treatment | 16:9 | 9:16 | 1:1 |
|---|---|---|---|
| Phoenix Cover | phoenix one side, title the other | phoenix top, title below | stacked, centered |
| Feature Number | number start side, line under | number upper third | centered |
| Statement | start-anchored block ≤ 78cqw | stacked, larger | stacked |
| Card Catalog | head over 3–4-up | head top, cards stacked | head top, 2×2 |
| Pipeline | horizontal line | vertical line | compact line |
| Closing | phoenix centered, links below | phoenix top, links below | centered |

## Numerals & Claims (hard rule)

Never invent figures, stats, dates or counts. Use `— figure —`, `{metric}`, `N×` until the script
supplies the real number.

## Pre-Render Self-Audit

- **Ground** — studio black or paper white; no sky, no stars, no grey or beige.
- **Accent** — cyan and violet-blue only, as light; one gradient word; one ringed white pill.
- **Type** — Assistant (HE) or Inter Tight / Inter (EN); Karantina and Anton only in short lockups; ≥ 28px floor.
- **Shape** — cards 28–36, pills 999; no drop shadows on black.
- **Brand** — the real phoenix (never redrawn), the mark and name bottom-end, the link set on the closer.
- **Retired** — anything on the retired list at the top of yuv-design-system, and every shade of pink, magenta or gold.
- **Fabrication** — every numeral traces to the script.

## Fonts in the renderer

HyperFrames doesn't auto-resolve every face. For offline renders fetch the woff2 files with
`assets/builders/fetch_hebrew_fonts.py`, declare `@font-face`, wait for `document.fonts.ready`,
and check each face used before the first frame.
