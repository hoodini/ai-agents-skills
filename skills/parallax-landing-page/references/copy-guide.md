# Copy Guide — writing the five scenes

The animation is half the work. The copy is the other half. Generic copy will sink an otherwise beautiful landing. Read this before you write a single word of headline.

## The structural rule

Each of the 5 scenes is exactly three lines:

```
[KICKER]            ← 1–3 words, small cyan label
[HEADLINE]          ← 2–4 words, broken across 2 lines with <br>
[SUPPORTING LINE]   ← 4–8 words, one full sentence, ends with a soft punctuation
```

The kicker frames the moment ("Chapter 2", "A true story", "Workflow"). The headline is the punch. The supporting line is the emotional follow-through — the line that earns the trust the headline asked for.

Length matters because the typography is huge. A 6-word headline at 160px breaks the layout. Keep it tight.

## The five-beat arc

This structure is borrowed from short documentary editing — you have ~25 seconds of attention; spend each beat well.

| Scene | Beat | Job |
|---|---|---|
| 1 | **Hook** | Introduce the subject. Name it. State its essence in one phrase. |
| 2 | **Origin** | Where does it come from? What is its world? |
| 3 | **Stakes** | Why does it matter? Where does the story take place? |
| 4 | **Moment** | The personal turn — the speaker's act, the decision, the proximity. |
| 5 | **Resolution + CTA** | What happened. Then the call to action. |

You're not writing about a product. You're writing about a moment that includes a product.

## Voice rules

- **Headlines are commands or noun-phrases, never sentences.** "Born to run." "Built for flow." "Meet Marcus." Not "He was born to run." The supporting line is where sentences live. Sentence case, no all-caps.
- **Supporting lines are colloquial, almost spoken.** "the white lion of the Negev." "an AI that finally ships with you." "and knelt with food in my hands." Lowercase first word; trail off with a period (or `…` only for the loader script).
- **Avoid adjectives in the headline.** The image already shows the adjective. "Beautiful Cheetah" is wasted ink. "Born to run" lets the image do the work.
- **Specifics beat abstractions.** "Be'er Sheva" beats "the desert". "macOS · Windows · Linux" beats "every platform". "70 mph" beats "fast".

## Three real examples — read these carefully

### GitHub Desktop (product)

```
SCENE 1
A new chapter
GitHub
Desktop
the new build. native. fast. yours.

SCENE 2
Workflow
Where
code lives.
branches, PRs, reviews — at your fingertips.

SCENE 3
Performance
Built
for flow.
native speed. zero friction. all platforms.

SCENE 4
Intelligence
Copilot
inside.
an AI that finally ships with you.

SCENE 5 (CTA)
Now available
Ready?
macOS · Windows · Linux.
[ Download for macOS ] [ Windows ] [ Linux ] [ Next: Marcus → ]
```

### Marcus the white lion (personal moment, wildlife)

```
SCENE 1
A true story
Meet
Marcus.
the white lion of the Negev.

SCENE 2
Chapter 1
Born
of the desert.
a coat like snow over a land that burns.

SCENE 3
Chapter 2
Midbarium.
Be'er Sheva.
where wilderness meets wonder.

SCENE 4
Chapter 3
I crossed
the fence.
and knelt with food in my hands.

SCENE 5
The last frame
And the
king ate.
a moment frozen in time.
[ Visit Midbarium ] [ Open in Maps ] [ Next: Hope → ] [ ← Back ]
```

### Hope the cheetah (speed, motion, intimacy)

```
SCENE 1
A true story
Meet
Hope.
the fastest heart in the Negev.

SCENE 2
Chapter 1
Born
to run.
seventy miles an hour of wild grace.

SCENE 3
Chapter 2
Midbarium.
Be'er Sheva.
where the desert opens — she answers.

SCENE 4
Chapter 3
I came
close.
she looked at me — and let me stay.

SCENE 5
The last frame
A second
of stillness.
with the fastest cat alive.
[ Visit Midbarium ] [ Open in Maps ] [ ← Back to showcase ]
```

## Colour

White does the talking. The label above each headline is cyan (`--accent`), and one word on the whole page wears the cyan-to-violet gradient (`<span class="nw">`): pick the word the film is about. Supporting lines are white, or `soft` (grey) in scenes 2 and 4 for rhythm.

A film for another brand takes that brand's accent instead: set `--accent` and `--neon` in `:root`.

## Loader script tone

The loader sits on screen for about 1–3 seconds while frames preload. The line beneath the title should be a tiny hook — present-tense, ending in `…`.

Good examples (from the reference):
- `loading the new build…`
- `summoning the king of the Negev…`
- `summoning the runner…`

Bad: `Please wait while frames load.` (boring, breaks tone)

## Scroll hint tone

Short. 2–4 words, sentence case. Often a verb tied to the subject:

- `Scroll to play` (GitHub — software metaphor)
- `Scroll to enter` (Marcus — entering a kingdom)
- `Scroll to run` (Hope — running with the cheetah)

If you can't find a verb that suits the subject, fall back to `Scroll to begin`.

## CTAs in the final scene

2–4 CTAs, exactly one `cta solid`, the rest plain. Keep them short — 2–4 words each. End with a chain link (`Next: X →`) if this is part of a showcase, and a back-to-hub link (`← Back to showcase`).

Available CTA classes:
- `cta solid` — the white pill with the turning ring. One per page: the main action.
- `cta` — a dark glass pill for everything else.
