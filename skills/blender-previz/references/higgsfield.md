# Higgsfield: models, commands and what has been measured

Contents: [access](#access) · [credits](#credits) · [uploads and waiting](#uploads-and-waiting) · [reference stills](#reference-stills-gpt-image-26) · [Yuval's likeness](#yuvals-likeness) · [Seedance 2.5](#seedance-25-draft-then-final) · [MAGI-2](#magi-2) · [which references to attach](#which-references-to-attach) · [content filter](#content-filter) · [measured so far](#measured-so-far)

Model parameters change. Before the first submit of a session, confirm the model's current parameters with `models_explore` (`action: get`, `model_id: ...`) or `higgsfield model get <job_type>`. Treat the numbers here as the last measurement, dated, not as a promise.

## Access

Two ways in, same account:

- **The Higgsfield MCP server.** Its tools are usually deferred: load `balance`, `models_explore`, `estimate_video_cost`, `generate_image`, `generate_image_batch`, `generate_video`, `jobs_wait` with one ToolSearch call. `medias[].value` takes an upload id or a finished job id, never a URL.
- **The `higgsfield` CLI**, installed and logged in on his PC. It is the simple way to upload a local file and to wait on a long job.

## Credits

- Check `balance` before a run and say what the run will cost (`estimate_video_cost` with the real parameters gives the exact number).
- Name the model and the cost before the first paid job and wait for his yes, unless he named both himself. He has chosen the costliest setting on one run and the cheapest model on another, so neither is a standing rule. Report what was spent and what is left at the end.
- A submitted job cannot be cancelled (the CLI has no cancel), and drafts finish in minutes.
- If the balance does not cover the next submit, stop and tell him. Adding credits is his action; don't try to buy them.

## Uploads and waiting

```bash
higgsfield upload create previz/<slug>_previz_30s.mp4 --json        # -> {"id": "...", "type": "video", "url": "..."}
higgsfield upload create previz/frames_<slug>/f0255.jpg --json      # one file per call
higgsfield generate wait <job_id> --timeout 90m --interval 15s --quiet --json > output/jobs/<slug>/<name>.json
```

`--timeout` needs a unit (`10m`, `90m`); a bare number is an error. Run a long wait as a background command. The JSON has `status`, `result_url` and the full `params` (save it: it is the record of exactly what was submitted). Download the result with `curl -s -o <file> <result_url>`.

## Reference stills (GPT Image 2.6)

Model `gpt_image_2_6`, `quality: xhigh`, `resolution: 2k`, `aspect_ratio` matching the film, role `image_references`. 3.5 credits a still (measured 2026-11-27).

The recipe that kept composition, signs and likeness on the first try:

1. Upload a rendered previz frame and pass it **first** in the references.
2. Then his likeness photos if he is in the frame (see below), then optionally one earlier still "for the look of the place".
3. Prompt: "The first image is a 3D block-out previz frame. Re-create it as a photorealistic live-action film still, keeping its camera angle, its composition and the position of every person and object exactly. Images 2 to 4 are reference photos of the hero." Then describe the place, the people and the look.
4. **Spell out every sign's text** ("reads exactly: ..."). Where a prompt left a sign's words out, the model invented other product names.
5. Say which hand holds what in terms of the frame ("the hand on the RIGHT side of the frame"). A back view came out with the two phones swapped.

Look at each still at full size before using it: trace each arm and count fingers, read every letter, check the kippah and that nothing was added (a wristwatch appeared once). To fix a still, run an edit pass with that still as the only reference: "Edit this photograph. Keep ... exactly as they are. Change only: ...". It has fixed lettering and swapped props in one pass.

Make a still for each look the film needs and for any view the model is likely to get wrong: a wide of the place, the hero close from the front, any sign that fills the frame, the last image, and a back view if the camera goes behind him.

## Yuval's likeness

The rules and the reference photos are in the `yuv-design-system` skill, section 7. Read that section; do not copy its rules or ids here. What matters for this pipeline:

- Always attach his photos; never describe him from text alone. The short set is five photos; for a side or back view include the profile and from-behind photos.
- Put the anchor text beside the images in the prompt, with the kippah rule (shows from behind, the side and above; from the front it is out of sight).
- MAGI-2 does not take Higgsfield Elements. His Element exists, but for MAGI-2 the photos go in as plain `image_references`.
- He will not accept "it doesn't look like me". Compare frames across the whole clip with the photos before delivery.

## Seedance 2.5: draft, then final

Model `seedance_2_5`, mode `omni_reference`: up to 10 reference videos and up to 30 reference images (checked 2026-11-28). `duration` 4 to 30 s; `resolution` 480p, 720p, 1080p or 4k.

| Step | Settings | Cost for 30 s | Time |
|---|---|---|---|
| Draft | `draft: true`, 480p | 90 credits | about 10 min |
| Final at 1080p | `draft_job_id: <draft>`, the prompt again | 480 credits | about 10 min |
| Final at 4K | same, `resolution: 4k`, `bitrate_mode: high` | 1,020 credits | about 10 min |

Cost scales with the length: 3 credits a second for a draft (a 12 s draft is 36), 34 a second at 4K (12 s is 408). A draft can be finalized for seven days.

- The final is the same take as its draft, so a draft he approves is what he gets. One draft can be finalized more than once.
- Drafts of one prompt differ a lot (plain block-out-like buildings in one, rich light in the next). Run two when the first is weak, and pick.
- Sizes: 1:1 "1080p" is 1440×1440; 4K is 2880×2880 at 1:1, 3840×2160 at 16:9, 2160×3840 at 9:16 (HEVC, about 150 MB for 30 s).
- 4K held no extra real detail over 1080p of the same take when measured (round-trip SSIM 0.9991). He was told on 2026-11-26 and still chose 4K for those finals. For a new final, state both costs once and let him choose.
- `scripts/hf_seedance.sh <prompt_file> <aspect> <video_id> "<image ids>" draft` submits through the CLI with the prompt on stdin, which keeps Hebrew intact, and prints the job id. `... final <draft_job_id> [4k]` finalizes.

## MAGI-2

Model `magi_2` (Sand AI). One take, no draft.

- Parameters (2026-11-27): `duration` 4 to 30, `resolution` 1080p only, `generate_audio`, `enhance_prompt` (keep it false: the prompt is already exact), `aspect_ratio` 21:9, 16:9, 4:3, 1:1, 3:4, 9:16. Roles: `video_references` (up to 5 videos, 30 s in total), `image_references` (up to 10), `audio_references`.
- 75 credits for 30 s (2.5 a second: 12 s is 30). 44 to 50 minutes for 30 s. Output is 25 fps; 1:1 comes out 1440×1440.
- A 7,634-character prompt was accepted and stored whole. Longer is untested.

## Which references to attach

Ten images at most on MAGI-2. The mix that has worked: 4 or 5 likeness photos, then stills made for the film. When there are more stills than room, drop the one whose content the previz video and the prompt already carry most clearly; keep likeness photos and any still of a text-heavy sign.

## Content filter

Jobs can end `ip_detected` or `nsfw`. Avoided so far by not naming a game franchise and not writing "NYPD". Real brand and product names (Apple Store, iPhone, Starbucks) passed in both GPT Image 2.6 and MAGI-2 on 2026-11-27. A style comes from reference images, not from a trademark in the prompt.

## Measured so far

Add to this list after every run: date, model, what was asked, what came back.

- **2026-11-26, Seedance 2.5, NYC jet (1:1) and Mea Shearim street (1:1, 16:9, 9:16).** Followed cuts and blocking well. Short Hebrew words on signs rendered correctly; a long phrase stayed garbled. It put Arabic on a sign until the prompt said "Hebrew letters only, no Arabic and no English".
- **2026-11-26, MAGI-2, NYC jet.** Added a second jet in one shot: weaker on blocking than Seedance on that scene.
- **2026-11-26, MAGI-2, Mea Shearim 1:1.** All five cuts within 0.05 s, every action kept, but two shots framed tighter than the previz and a stand visible from the first frame of its shot. The kippah came out cream and showed from the front.
- **2026-11-27, MAGI-2, Apple Store 1:1, 7 shots.** All six cuts within 0.2 s, framing matched shot for shot, every sign letter-perfect (two hanging signs with prices, a four-line sign, "SOLD OUT", a name on a cup), likeness held. It did not do the 360° orbit: it spun the background and kept his face to the lens. It copied thin bent lamp posts literally and showed four phones on a table that had two. Speech was requested; the track was never listened to.
- **2026-11-29, Seedance 2.5 draft (480p), Apple Store cut B 1:1, 7 shots, 8,072-character prompt.** Accepted at that length. Judged from one frame a second, not watched in motion and not listened to: it kept every unusual move of the previz, the top shot corkscrewing down over the avenue, the plan view of the store, the frame rocking with the phones, the macro on the cup, the first-person shot, the whip to the sign, the half roll and the dolly zoom, and every sign read correctly. Seedance followed camera language that MAGI-2 had flattened on cut A (the orbit).
- **2026-11-29, MAGI-2, Apple Store cut C 1:1, a 15-second continuous shot plus four cuts, 7,704-character prompt (accepted, stored whole), under 35 minutes.** It kept the whole continuous move: the dive, the door, the spiral staircase, the overtake, the 180-degree turn and the push-in, with no cut at the hidden join between the two sets. The four real cuts landed within 0.15 s and every sign read correctly. Two lessons. A camera move that is continuous but very fast in the previz (a 45-degree tilt in a third of a second) came out as what looks like a cut: keep any change of view slower than that, or the model snaps it. And the street, which had no look still, came out like a clean CG render while the store, which had five, looks filmed: make a still for every location. It also put three phones on a table that had two.
- **Portraits as extra image references** (clean ones, no overlays) gave a visibly steadier face than busy images.
