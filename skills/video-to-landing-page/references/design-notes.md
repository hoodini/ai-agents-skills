# Design notes — scroll-driven landing page

**For YUV.AI, the look comes only from `yuv-design-system` (Neon Studio, v5).** `landing-template.html` already wears it; copy the tokens from its `tokens/neon-studio.css` and let it win on any difference.
**For another brand, that brand wins.** Replace the `:root` block, the fonts and the logo with theirs, and keep only the layout and the scroll mechanic.

## Type

| Language | Headlines | Text |
| --- | --- | --- |
| English | **Inter Tight 500**, sentence case, tight tracking (-.045em), line height .96 | **Inter** 400 to 600 |
| Hebrew | **Assistant 700**, tracking -.02em, line height 1.04 to 1.12 | **Assistant** 400 to 600 |

- Anton (English) and Karantina 700 (Hebrew) only for a lockup of one to four words over a photo.
- One word per headline can carry the cyan-to-violet gradient: `<span class="nw">word</span>`. Many headlines need none.

## Surfaces

- **Hero:** the video frame, full bleed. The headline sits low, on the violet-blue fade (`--hero-fade`). No box behind the text and no text shadow.
- **Below the hero:** paper `#FFFFFF` bands for reading and studio black `#08080C` bands between them (`.section.dark`). Cards on paper are `#F3F3F7`.
- **Buttons:** white pill with black text on black, ink pill on paper, cyan on hover. The rotating ring (`.cta.main`) belongs to one button per page.
- Small labels: `#5DE1EE` on black, `#4645AA` on paper. No drop shadows on black.
- Radius 16 for cards, 999 for pills.

## Motion

- Scroll is the primary motion. Nothing else plays by itself in the hero.
- Sections reveal once: 28px up with a fade, about .9s. Everything stops under `prefers-reduced-motion`.

## Hebrew

`<html lang="he" dir="rtl">` switches the template to Assistant. The text aligns to the start side by itself.
