---
name: blender-previz
description: "Yuval's Blender-to-AI-video pipeline, end to end, from nothing but a topic and a description. Claude builds a block-out 3D scene in Yuval's running Blender through the Blender MCP (simple painted shapes, jointed dummies that walk and act, readable signs, animated cameras with cuts), renders a previz video of up to 30 seconds, sends it to Yuval for approval or corrections, and only then goes to Higgsfield: reference stills when needed (with Yuval's likeness photos when he is in the scene), then the video with the previz as the video reference. Seedance 2.5 draft first, the high-quality final after he approves, or MAGI-2. Also makes alternate camera cuts of the same scene and previz-versus-AI split-screens. Use this skill whenever Yuval mentions Blender in any way: 'create in Blender', 'use Blender', 'make a video in Blender', 'build a scene in Blender', 'previz', 'צור בבלנדר', 'תשתמש בבלנדר', 'צור סרטון בבלנדר', 'סצנה בבלנדר', 'בלנדר', 'פריוויז'. Use it too when he wants an AI video that must follow a 3D scene, a planned camera move or exact blocking, even if he never says Blender and only gives a topic."
---

# Blender previz → AI video

Yuval describes a scene. You deliver a previz he can approve, then an AI video that follows it shot for shot. He set this workflow up on 2026-11-27 so that he never has to explain it again: when he gives a topic, do everything below without asking him how.

The idea behind the pipeline: a video model follows a reference video far better than it follows words. The previz fixes the camera, the cuts, the timing and the blocking. The prompt and the reference images add the look and say what each grey shape really is.

There are two points where Yuval decides, and they are the only places you stop:

1. **The previz** goes to him before anything is generated. It is free and takes minutes to change; a generation costs credits and up to 50 minutes.
2. **Spending credits.** He confirms the model and the cost before the first paid job, and with Seedance the draft goes to him before the high-quality final.

Everything else is yours to decide. State a choice in one line and carry on; don't ask.

## Defaults

| What | Default | When to change |
|---|---|---|
| Project folder | `C:\Users\User\Documents\blender-higgs` (`scripts/`, `previz/`, `prompts/`, `refs/`, `output/`) | he names another folder |
| Length | 30 s, 24 fps, 720 frames | a longer story: keep 30 s if it can be told in it, else several 30-second parts (video models take at most 30 s of reference video; `render_previz.sh` splits the file) |
| Aspect ratio | 1:1 (1080×1080) | he says where it will be shown: 16:9 for a normal YouTube frame, 9:16 for Reels and Shorts. 1:1 is his split-screen format: two squares fill a 16:9 frame side by side |
| Shots | about one per 4 to 6 seconds (5 to 8 in a 30 s film), none under 2 s | fast montage only if he asks |
| Written and spoken language in the video | English | he asks otherwise, or the place calls for it (Hebrew shop signs in Jerusalem) |
| Yuval in the scene | the `LOOK_HERO` dummy; his likeness photos later, by the rules in the `yuv-design-system` skill, section 7 | never generate him from text alone |
| Video model | none assumed: say which model and what it costs, and get his go-ahead | he has used both: MAGI-2 when he wants to save credits (one take, 75 for 30 s), Seedance 2.5 when he wants a draft first (90, then 480 or 1,020 for the final) |
| Quality | the best the chosen model offers | he has picked the costliest setting on one run and the cheapest model on another: don't assume either, state the cost and let him pick; always report what was spent |

## Step 1: plan the film

Turn the description into beats with times, then into shots. Write the plan as the comment block at the top of the scene script, not as a separate document:

```python
# Falafel King previz: 12 s, 1:1, five shots
#   1   0.0- 2.8  camera leads him up the pavement and pulls back; the taxi passes behind him
#   2   2.8- 5.2  from behind him, push in on the stand until the sign fills the frame; he waves
#   3   5.2- 7.6  over the vendor's shoulder: wind-up and throw (release at 7.0)
#   ...
# Cuts that must stay: 5.2 (the ball changes from the tray copy to the hand copy)
# Colour code: hero black t-shirt, vendor white apron, queue mixed, the ball brown, the taxi yellow
# Layout: stand at (0, 6), pavement x -4..4, road x 4..12, he walks north along x = 0.3
```

- Give every beat of his description a place. If he listed five reasons a character hesitates, the picture cannot show them all: put what can be seen on signs and props, and leave the rest for the prompt's sound section (an inner-voice whisper works).
- Decide where the cuts must fall. A cut is needed wherever the action is not continuous: a change of place, a prop that swaps hands, a character who is suddenly somewhere else. Other cuts are a choice.
- Decide what each shape will be colour-coded as. Three phones become a purple, an orange and a blue slab, and the prompt later says which is which.
- For camera ideas beyond plain coverage, read `references/camera-language.md`.
- When he asks for a continuous shot, a drone shot or a camera that "follows" someone, there are no cuts inside it, and a matching cut does not count. Every change of angle is flown: the camera overtakes, races ahead and turns round. The reference file has the recipe.

## Step 2: build it in Blender

Blender is already running on his PC with the MCP add-on. Use the official `Blender` server (`execute_blender_code`; assign a dict to `result`). A second server named `blender` exists and has timed out before. Load the tool with ToolSearch if it is deferred.

Whatever file is open in his Blender stays his. The kit builds in a scene of its own with its own name prefix and changes no other scene, and `save_blend(path)` writes that one scene to its own .blend in `previz/` without saving or renaming the open file. Two things do change in his session, so tell him when the open file was his own work: Blender's windows switch to the previz scene (he can switch back in the scene selector), and the previz scene sits in the open file until it is removed or the file is closed without saving. Never call `bpy.ops.wm.save_mainfile` or `save_as_mainfile` here.

Write one scene script, `scripts/build_previz_<slug>.py`, starting from `scripts/example_scene.py` in this skill. It loads `scripts/previz_kit.py`, which gives you painted meshes, signs with fitted text, jointed dummies with a procedural walk, hand IK and head look-at, props that appear, vanish or fly, and cameras that cut on timeline markers. `references/kit-api.md` describes the functions and the patterns; read it before writing the script (the kit's own docstrings have the rest). The three full scripts in `examples/` show larger scenes (an indoor store with props and signs, a street with a crowd, a jet over a city).

Run it through the MCP:

```python
p = r"C:\Users\User\Documents\blender-higgs\scripts\build_previz_<slug>.py"
ns = {}; exec(compile(open(p, encoding="utf-8").read(), p, "exec"), ns)
bpy.app.driver_namespace["PVZ"] = ns          # keep the namespace for the next call
result = ns["result"]
```

A build takes a few seconds, so change the script and rebuild rather than editing the scene by hand: the script is the scene.

What makes a block-out work for a video model:

- **Chunky, unambiguous shapes.** The model copies what it sees. Thin bent lines for street lamps came back as odd black poles; a table with two phones on it came back with four. Build a thing so that it reads as that thing, and put on the set only what should be in the film.
- **Real text on signs.** Use `sign_board` or `text`: the model reproduces lettering it can read in the reference video. Keep each sign to a few short lines.
- **Colour-coding.** The hero differs from everyone else at a glance; each key prop has its own colour.
- **Exposure.** White floors and a strong sun burn out. The kit's defaults (sun 2.2, sky 0.70, floors around 0.65) are tuned; text objects cast no shadow.
- **The safe area.** For a 1:1 film shown as half of a split-screen, 5.6% is trimmed from each side: keep lettering and key props inside the middle 89%.

## Step 3: look before you render

Render stills with the kit and read them. This is where most problems show.

```python
ns = bpy.app.driver_namespace["PVZ"]
result = {"frames": ns["test_frames"](r"<scratchpad>\test")}      # four stills per shot, half size
```

Tile them with `scripts/sheet.sh <out.jpg> <columns> <cell_px> <images...>` (4 columns gives one row per shot) and open the sheet. Check each shot for: the subject in frame and large enough, signs readable and inside the safe area, nothing blocking the lens, a shadow falling across the important prop, a prop visible before its moment, two shots in a row from nearly the same angle.

`finish()`'s report has `subject_in_frame` per shot. It tests one point at the subject's head against the frame, so a low count is a real warning, but a full count proves little: it cannot see a lamp post across the lens, a cropped sign or a hero cut off at the waist. The stills are the judge.

Fix the script, rebuild, look again. Three rounds is normal.

## Step 4: render, and send it to Yuval (decision 1)

Save the scene with `ns["save_blend"](r"...\previz\<slug>_previz.blend")`, then render outside the open Blender (name the output by its length: `_30s`, `_12s`):

```bash
bash ~/.claude/skills/blender-previz/scripts/render_previz.sh previz/<slug>_previz.blend <Scene_Name> <slug>_previz_30s
```

About a minute for 720 frames at 1080×1080. It writes the video, the 30-second parts if the film is longer, and a 40-frame contact sheet. Read the sheet once more.

Send him the video and the sheet with SendUserFile, with one line per shot saying what it shows, and stop. Ask one thing: approve, or what to change. Don't start Higgsfield work before he answers: a correction after generation wastes credits and close to an hour.

When he sends corrections, change the script, rebuild, re-render and send again. When he approves, go on without further questions.

## Step 5: Higgsfield

Read `references/higgsfield.md` first: it has the model ids, roles, costs, the upload commands and what each model has been measured to follow. Read `references/prompt-writing.md` before writing the prompt.

Before the first paid job of a run, tell him in one line which previz, which model and how many credits, and wait for his yes unless he named all three himself. Jobs cannot be cancelled and a draft finishes in minutes, so a misread request is spent before he can stop it. It has happened: an ambiguous "the last two" was read as two films where he meant one, with another model, and the wrong jobs ran. Uploads, prompts and cost estimates are free, so prepare everything first.

In short:

1. **Check the balance** and say what the run will cost. If it does not cover the run, stop and tell him: adding credits is his action.
2. **Reference stills, when they help.** For a realistic look, render a few previz frames at full size, upload them, and have GPT Image 2.6 re-create each as a photorealistic film still with the previz frame as the first reference. Add his likeness photos when he is in the frame. Look at every still at full size before using it: hands, lettering, which hand holds what, his kippah.
3. **Upload the previz video.**
4. **Write the prompt** to `prompts/video_prompt_<slug>.txt`.
5. **With Seedance 2.5: generate a draft**, wait for it, check it against the previz, and send it to him (decision 2). Drafts of one prompt differ a lot, so if the first is weak, say so and offer a second.
6. **After he approves**, finalize that draft at the resolution he chooses. **With MAGI-2** there is no draft: it is one take, so his go-ahead on the previz and the model is the only stop.

## Step 6: check the result, then deliver

A finished job is not a finished video. Before sending:

- Find the cuts (`ffmpeg -i out.mp4 -vf "select='gt(scene,0.3)',showinfo" -f null -`) and compare them with the previz cut points.
- Put frames of the previz and the result side by side at the same timestamps, shot by shot. Look for the camera move that was not followed, an extra or missing prop, wrong lettering, a face that drifted.
- When Yuval is in it, compare his face, the grey at his temples, the stubble and the kippah across the whole clip with his reference photos.
- Sound: you cannot hear it. Say so plainly unless a transcription tool is available to check the spoken lines.

Then build the split-screen he uses on YouTube (`scripts/compare_square_fill.sh` for a 1:1 pair, `scripts/compare_layout.sh` for 16:9 or 9:16 pairs; titles BLENDER INPUT and AI OUTPUT, no model name) and send the video and the split-screen. Files over 30 MiB don't reach his phone: send a compressed `preview_` copy and name the full-quality path.

Report in this order: what the model followed, what it did not, what you could not check, credits spent and left, where the files are. If the result misses the previz in a way that matters, say so and say what a second take would change; don't present a miss as a success.

## Another cut of the same scene

He may ask to see the same scene "from other angles". The action is baked from the scene script; only the shot list changes. Write a camera-only script that replaces the shots, and run it between the deferred build and the bake (`examples/cameras_apple_store_alt.py` is one, for the older script style; with the kit, set `DEFER_FINISH = True`, then `SHOTS.clear()`, new `shot(...)` calls, `bake_all()`, `finish()`). Keep the cuts that hide a jump in the action; move or add the others. Save it as a second .blend and deliver it with a split-screen of the two cuts (`compare_square_fill.sh a.mp4 b.mp4 out.mp4 "CUT A" "CUT B"`). `references/camera-language.md` lists the moves that have worked and how each is built.

## What is in this folder

| Path | What it is |
|---|---|
| `scripts/previz_kit.py` | the toolkit a scene script loads |
| `scripts/example_scene.py` | the smallest complete scene: copy it to start |
| `scripts/render_previz.sh` | headless render, encode, 30-second parts, contact sheet |
| `scripts/render_aspect.py` | re-render a saved previz at another aspect ratio |
| `scripts/sheet.sh` | tile images into a contact sheet |
| `scripts/compare_square_fill.sh`, `compare_layout.sh`, `crop_keys.py` | previz-versus-AI split-screens |
| `scripts/hf_seedance.sh` | Seedance draft and final through the CLI, prompt on stdin |
| `references/kit-api.md` | the kit's functions, the pose keys, patterns for props, throws, sets and cuts |
| `references/camera-language.md` | shot ideas and how to build each one |
| `references/higgsfield.md` | models, costs, commands, measured behaviour |
| `references/prompt-writing.md` | how the video prompt is built |
| `examples/` | three full scene scripts, two camera-only scripts for other cuts of one scene (new angles; one continuous shot across two sets), four prompts that were used |

When a run teaches something new about a model (what it followed, a cost, a limit), add it to `references/higgsfield.md` so the next run starts from it.
