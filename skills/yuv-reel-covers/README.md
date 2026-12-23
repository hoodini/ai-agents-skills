# yuv-reel-covers

Reel, Shorts, thumbnail and feed covers with the headline **behind** the subject, in the YUV.AI Neon Studio look. Hebrew and English.

| Hebrew | English | No photo |
|---|---|---|
| <img src="assets/example-depth-he.jpg" width="240" alt="Hebrew cover: the headline behind a macaw"> | <img src="assets/example-depth-en.jpg" width="240" alt="English cover: the headline behind a macaw"> | <img src="assets/example-type.jpg" width="240" alt="A type-only cover"> |

The macaw is rendered from code in Blender, so the examples contain no stock photo.

```powershell
pip install playwright; playwright install chromium
py gen_cover.py depth --cutout assets/demo-cutout.png --pre "One take" --main "FLY|*HIGHER*" --cut-h 42 --cut-y 17 --out cover
```

**Browser studio:** open `cover-studio.html`. Upload one photo, cut out the subject in the browser, type the headline, export any of nine formats.

![The cover studio](assets/studio.jpg)

- [SKILL.md](SKILL.md): how an agent uses it
- [style-spec.md](style-spec.md): the look, measured
- [prompts.md](prompts.md): prompts for AI scenes

Fonts: Anton, Karantina and Assistant, all under the SIL Open Font License.
