# Writing the video prompt

The prompt has one job the previz cannot do: tell the model what the grey shapes are and what the finished picture should look like. It must not fight the previz. Everything it says about camera and timing should be a description of what the reference video already shows.

Four prompts that were used are in `examples/prompts/`. `video_prompt_apple_store.txt` is the fullest; read it before writing a new one. In these copies Yuval's description and the kippah rule are replaced by bracketed placeholders: the real wording lives only in the `yuv-design-system` skill, section 7, and goes into the prompt you submit in full. Write the prompt in English, save it to `prompts/video_prompt_<slug>.txt`, and pass it unchanged (`enhance_prompt` false).

## The order that works

1. **What the reference video is.** "Follow the reference video exactly. It is a block-out previz made of simple shapes and jointed dummies: it sets every camera move, every cut, the timing, the framing and the blocking for all 30 seconds. Keep its N shots and its cuts at ... seconds, and replace the block-out with a finished photorealistic picture." If the camera ever sees the hero from the side or behind, add: "Where the reference video shows the hero's side or back, show his side or back: never turn him to face the camera."
2. **The story in three sentences**, with its tone ("played dead serious as a Hollywood thriller about a very small decision").
3. **Who the hero is.** Which dummy he is (by its colours), then the description. For Yuval: "the man from the reference photos", the anchor text and the kippah rule from the `yuv-design-system` skill, section 7, and what he wears.
4. **What every shape is.** Go through the block-out: the transparent box is the glass cube entrance, the striped slab is the white marble tower, the yellow boxes are cabs, the orange slab is the new phone. Name every colour-coded thing and every kind of dummy (shoppers, staff). Anything left unnamed is rendered as it looks, so a thin grey pole stays a thin grey pole.
5. **The look.** Camera and lens family, light, grade, texture, and "one look for all shots". For realism: "photorealistic live-action cinema ... real people, natural skin texture ... nothing illustrated, no CGI look".
6. **The shot list with timecodes.** One paragraph per shot: `Shot 3, 8.5-13.5s:` then what the camera does and what happens, in the order it happens. Give positions in terms of the frame ("on the left of the frame"), since that is what the model sees.
7. **Sound.** Score, effects per shot, and any speech as exact short lines in quotation marks with the language named. An inner voice as a whisper carries what the picture cannot show.
8. **Lettering.** List every piece of text that may appear, spelled exactly, and close with "No titles, no subtitles, no captions, no HUD, no watermark." If a banner or sign appears only late, say when.

## What has mattered

- **Spell out all on-screen text**, in the shot where it is read and again in the lettering list. For Hebrew: "Hebrew letters only, no Arabic and no English".
- **Count things.** "On the table lie only the coffee cup and two phones." Without a count the model adds more.
- **A move the model resists needs beats.** An orbit written as one sentence became a spinning background. Write it as a list of moments with times and what is visible at each ("10.2 to 11s: directly behind him: his face is hidden; we see the back of his head, the kippah, the plain black back of his t-shirt"), say that he does not turn with the camera, and attach a still of the hard view.
- **Say where a sign may not appear yet**, if a reference still shows it in its late state.
- **Avoid trademarks of games and films** and uniformed-agency names; describe the style and let reference images carry it.
- **Length.** 6,000 to 7,600 characters has been accepted and followed. Past that is untested: trim adjectives before adding risk.
- **Don't contradict the previz.** If the prompt and the video disagree about who stands where or when a cut falls, the result is a compromise. When the blocking changes, rebuild the previz; don't patch it in words.

## Before submitting

Read the prompt against the contact sheet, shot by shot: every shot present, cut times identical to the script's, left and right as seen in the frame, every sign's text identical to the text object in the scene.
