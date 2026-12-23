---
name: blender-code-film
description: "Make a finished cinematic 3D film, or a 3D game, from code alone: Python/NumPy builds every model, texture, movement and sound, Blender Cycles path-traces it, and a finishing step grades it. No AI video, no downloaded assets, no credits. Use when someone asks for a film, clip or scene made in Blender or 'only in code': 'תשתמש בבלנדר כדי ליצור סרט', 'סרט בקוד בלבד', 'כמו הסרטון של הסנאי', 'כמו Logan', 'אנימציה ברמת פיקסאר בקוד', 'code-only film', 'procedural film', 'first-person animal film', 'make a Pixar-quality animation in Blender'. Also for a 3D game built from the same procedural assets: 'משחק תלת מימד', 'משחק תעופה עם Logan', '3D game'. Not for a previz that feeds an AI video model (Seedance, MAGI, Higgsfield): that is blender-previz. If they only say 'Blender' and it is unclear which they want, ask one question: code only, or a previz for AI video."
---

# Film from code

One idea carries this skill: **a language model cannot see a scene, but it can write rules that build one, let a physical renderer light it, look at the result, and correct the rules.** The renderer supplies the realism. The looking supplies the quality. Skip the looking and the result is ugly, however good the code is.

`template/` is a complete working film (a macaw's flight from Honolulu to New York, 30 s, one unbroken take). Start from its engine, replace its world. `references/lessons.md` lists the mistakes already paid for: read it before writing code.

## What is needed

Blender 5.1+, ffmpeg, a GPU, and Python 3.11+ in a venv with `template/requirements.txt`. The scripts find `.venv` in the project folder; otherwise set `PY` and `BLENDER`. Check free disk: a 30 s 1080p film writes about 20 GB of EXR.

## The order of work

Each step has a check. Do not start the next step on a failed check.

1. **Story.** 30 seconds, one line per beat with times. Default to **one continuous take**: no cuts, no blinks to black, no fades; the first and last frames are strong pictures, because they become the thumbnail. Every film needs one moment the viewer will tell someone about, and a character we get to see. In a first-person film that takes a mirror, a shadow or a reflection. Decide where the sun is in each shot now: backlight and low sun do most of the work.
2. **Hero first.** Build the thing closest to the camera and render it alone, from outside and from the film's camera. *Check: a stranger would name it from the picture.*
3. **Worlds.** One builder per place, at true scale in metres, one seed. Render 3 or 4 views of each. *Check: the place is recognisable without a caption.*
4. **Performance.** `flight.py` bakes the whole film to `track.npz`: for each frame at three shutter moments, the eye, head, body, focus, exposure, blinks, limb phase. Picture, finishing and sound all read this one file. *Check: it prints speeds and the smallest clearance to the ground.*
5. **Storyboard.** `look.sh` renders chosen frames through the entire chain at half size. Look, list what is weak, fix, repeat. Expect 4 to 8 rounds. This loop is where the quality comes from.
6. **Full-size frames.** One per shot at final settings. Problems with texture, noise and depth of field only show here.
7. **Motion check.** `make.sh motion 0.25 8`: all frames at quarter size with sound. `scan.py` runs at the end and should list no jumps.
8. **Final.** `make.sh final`, in the background. It resumes after a stop. Tell them a time measured from the full-size frames, not a guess.
9. **Verify the file:** frame count, duration, audio level, a contact sheet, `scan.py` again. Then deliver, with a copy under 30 MB for a phone.

Between steps 5 and 8, show them stills. Don't wait for the end.

## The bar

Judge every storyboard against these and write down the answers honestly before fixing:

- Would this frame be mistaken for a film still? If not, name the one thing that gives it away.
- Is there a clear light source, and does it rim the hero?
- Is there depth: something near, something in the middle, haze far away?
- Does the hero read sharply, and does it take up enough of the frame?
- Is any surface flat, any pattern regular, any silhouette a box?
- Does something move all the time besides the camera?
- Is there sparkle: sun through leaves, glitter on water, a wet street, a reflection?
- Zoom into every sign and logo at full size. Is it readable, and not mirrored?

"It works technically" is not a pass.

## How each part is made

| Part | Method |
|---|---|
| Animals, hands, feet | bones in NumPy, vertices posed per frame, a `velocity` attribute for motion blur |
| Feathers, leaves, scales | one parametric template, thousands of placed copies with small random differences |
| Smooth organic bodies | signed distances or lathes and tubes, fused with a voxel remesh |
| Buildings | a glass core behind piers and spandrels: real window depth, box count grows with floors + bays |
| Trees, crowds, traffic, cities | a few meshes, thousands of instances through geometry nodes |
| Terrain, coast | height functions of world position, a fine patch near the camera and coarse ones beyond |
| Water | colour from depth through absorption, swell and foam from distance to shore |
| Clouds | from above: a volume with procedural density. Far away: heaps of noisy spheres |
| One take across far places | one flight line in its own frame; each world only turns and shifts it; the change happens inside a marched 3D cloud that is the same on both sides, with 8 frames cross-faded |
| Windows | rooms worked out in the shader, blinds, panes a hair out of true so reflections break |
| Sparkle | glitter drawn after denoising from the odds that a facet mirrors the sun; light shafts from the open sky near the sun |
| Air | haze computed in finishing from the distance channel, exactly, for free |
| Light | one sun that agrees with a physical sky; a linked helper lamp on the hero when the story needs it |
| Sound | synthesised in NumPy from the same track, so each wing beat lands on its frame |

## Honesty

State what was checked and what was not. You cannot hear the sound: say that levels were measured and ask them to listen. "Code only" means no assets and no generative media; it does not mean no engine. Blender is doing the light, and the film's credits should say so. Do not copy code from repositories without a licence, and keep the notices of those that have one: the template includes parts of Squirrel View by Daniel Zambrini (MIT, see `template/THIRD_PARTY_NOTICES.md`).

## Credit

Ask where the maker's credit goes. The template writes a clean film and, with `LOGO=`, a watermarked one: a corner mark plus a faint echo higher up. A name built into the world (a sign, a sail) is much harder to remove. `TITLE` and `OWNER` set its text. Real brands: the plain name only, no drawn logo, and say that it is a trademark.

## A game instead of a film

Blender has no game engine since version 2.80. It makes the assets; the game runs in a real-time engine. Read `references/games.md`. Default to Three.js in the browser: nothing to install, one link to send, and the NumPy builders translate directly.

## Explaining it

When someone asks how or why this works, build the answer from the ground up with `references/why-it-works.md` (in Hebrew).
