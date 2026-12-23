# frame.md — the design layer for video

`design.md` describes a brand for the **web** (scroll, hover, small text, chrome). None of that
exists in a 16:9 frame. **`frame.md`** is the same brand atoms re-expressed for the camera:
type scale for 1920×1080, dwell, motion personality, safe margins — so the agent composes without
guessing. It's a `DESIGN.md` superset; **atoms stay sacred, composition stays free, numbers come
from the script.**

## How HyperFrames consumes it
Read a design spec in precedence order: **`frame.md` → `design.md` → `DESIGN.md`** (check both
casings; `frame.md` wins). Bind its palette/typography onto `:root`; use its **exact** hex/fonts —
never invent. After authoring, verify every hex in the HTML is in the spec and every font matches.

## The YUV.AI frame
Use the bundled **[../assets/FRAME.md](../assets/FRAME.md)** — YUV.AI Neon Studio, a translation
of `yuv-design-system` (that skill wins on any difference; never add a colour or font here):
- grounds: **studio black** `#08080C` with violet and cyan light, or **paper white** for dense frames
- light and accents: **cyan** `#17BCCF` / `#5DE1EE` and **violet-blue** `#4645AA` / `#7A6BFF`, nothing else
- **one gradient word** (`#17BCCF → #7A6BFF`) per headline at most
- Hebrew **Assistant 700**; English **Inter Tight 500** + **Inter** + **JetBrains Mono**; Karantina and Anton only for short lockups
- cards radius 28–36 with no shadow on black, pills 999; a **white pill** with the glow ring for the one call to action
- the **real phoenix** resolving from blocks, the mark and name bottom-end, the link set on the closer

The full spec carries seven **Frame Treatments** (cover, feature number, statement, card catalog,
pipeline, loud tile, closing) and a pre-render self-audit. Format = YAML frontmatter (colors / typography ramp in `cqw`
/ components) + markdown. In a fixed-1920 composition, author px directly (`cqw × 19.2 = px`).

## Adapting another frame.md pack (e.g. HeyGen's gallery)
HeyGen ships frame packs (Coral, Capsule, Cartesian…) at hyperframes.dev/design. To rebrand one to
YUV.AI: keep its **structure** (frontmatter keys, treatments, the container-type:size law, the
"numerals come from the script" rule) and **swap the atoms** for the yuv-design-system tokens and
fonts. The bundled FRAME.md was built this way.
