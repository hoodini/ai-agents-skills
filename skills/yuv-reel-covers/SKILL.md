---
name: yuv-reel-covers
description: >
  Covers for Instagram Reels, TikTok, YouTube and feed posts in the YUV.AI Neon Studio look: a huge
  Hebrew or English headline BEHIND a cutout of the subject, an optional punch line IN FRONT, a black
  studio stage with cyan and violet-blue light, and one word in the cyan-to-violet gradient. One command
  per cover, plus an offline browser studio with AI cutout. Use for cover, reel cover, thumbnail,
  עטיפה, קאבר, תמבנייל, or to make an Instagram grid look consistent.
---

# yuv-reel-covers

The look comes from the `yuv-design-system` skill (Neon Studio, v5). This skill adds only the cover
layout and defines no colours of its own; if the two disagree, the design system wins.

**Which cover skill:** covers of Yuval himself use his private `yuv-cover` skill (the "presenter" style:
a generated portrait, a two-line title and official logos). Use this one for the depth effect, for
subjects that are not Yuval, for any quick cover from a photo, and for the browser studio.

## The formula (read [style-spec.md](style-spec.md) for the measures)

1. Black stage `#08080C`, cyan light from the right, violet from the left, violet-blue rising from below.
   Or a full-bleed photo with a dark fade.
2. A small white setup line, then a headline of 1-3 words that fills the width. Exactly one word in the
   `#17BCCF → #7A6BFF` gradient, the rest white.
3. The headline sits behind the subject; the subject overlaps part of it but every word stays readable.
4. Optional punch line in front, below the face.
5. Series tag top left on dark glass, signature bottom centre.
6. Hebrew titles in Karantina 700, English titles in Anton uppercase. No slant, outline, shadow or sticker.

## Make a cover

```powershell
pip install playwright; playwright install chromium       # once
npx --yes hyperframes@latest remove-background photo.png -o cutout.png   # once per photo, runs locally

py gen_cover.py depth --cutout cutout.png --pre "לראות את" --main "*העולם*|מלמעלה" --tag "BLENDER" --out bird
py gen_cover.py photo --photo scene.png --pre "סרט שלם" --main "*בקוד* בלבד" --out film
py gen_cover.py type  --pre "THE FULL GUIDE" --main "CLAUDE *CODE*" --size 16x9 --out guide
```

| Option | What it does |
|---|---|
| `--main` | the headline; `\|` breaks the line, `*word*` gets the gradient (one per cover) |
| `--pre`, `--front` | the small line above; the punch line in front |
| `--size` | `9x16` (default), `4x5`, `1x1`, `16x9`, `og` |
| `--cut-h`, `--cut-x`, `--cut-y` | subject height, sideways shift and lift, in percent |
| `--front-y` | top of the punch line, in percent |
| `--logo`, `--sign` | your logo file beside the signature; the signature text (default YUV.AI) |

The PNG lands in `out/`. The phoenix logo comes from the `assets/` of the private design system.

**In the browser:** open [cover-studio.html](cover-studio.html). It works offline except for the UI
fonts and the cutout model, which load from a CDN; the photo never leaves the browser. It covers nine
formats and writes scene prompts. Rebuild it with `py build_app.py`.

## Rules

1. At most 3 words behind and 2 in front. If the line is longer, rewrite it.
2. Nothing covers a face.
3. A new photo is cut out first; never paste a rectangle.
4. An AI scene is generated with no text in it ([prompts.md](prompts.md)); the type is set here, so
   Hebrew is always exact.
5. A real person is generated only from their own reference photos, never from a description.
6. Open the PNG and check: the headline reads behind the subject, one gradient word, and on 9:16
   everything important sits between y 285 and 1635 (the grid crop).
