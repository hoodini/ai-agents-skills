# Scene prompts for covers

Generate the scene **without text**, cut out the subject, then set the headline here. The studio's "AI prompts" tab fills in these two templates.

## Hero

```
Vertical 9:16 image. low-angle hero shot of {SUBJECT}, {ACTION}, {PLACE}, the subject large in the
lower two thirds of the frame, {PROP} crossing the foreground out of focus. near-black background,
electric cyan rim light from one side and deep blue-violet light from behind, soft violet bokeh,
neutral white key light on the subject, natural colours on the subject. Clean empty dark space in the
upper third for a headline. Photoreal, sharp subject, shallow depth of field. No text, no letters,
no logos, no pink or magenta light, no gold or orange light.
```

## Portrait

```
Vertical 9:16 image. close cinematic portrait of {SUBJECT}, {ACTION}, {PLACE}, side key light, the
subject centred in the lower two thirds of the frame, {PROP} out of focus in the foreground.
(then the same light, space and exclusions as above)
```

## Notes

- **Say "blue-violet", not "purple" or "neon".** Models drift from those words to magenta. If the result still has pink light, ask for an edit that turns only that light blue-violet.
- **Midjourney:** move the exclusions to `--no text, letters, logo, pink, magenta, gold` and add `--ar 9:16 --style raw`.
- **A real person:** attach their own reference photos and ask to keep the identity exactly. Never describe a real face from memory.
- **Hebrew:** never ask a model to draw it.

## Example

SUBJECT "a blue-and-gold macaw" · ACTION "banking hard towards the camera, wings wide open" · PLACE "a dark film studio with light haze" · PROP "a few loose feathers" · headline "לראות את / *העולם* / מלמעלה".
