# Reel cover generator in the Neon Studio look (design system v5): black studio stage, white type,
# one word in the cyan-to-violet gradient, the headline BEHIND the subject and a punch line IN FRONT.
#
#   depth  the headline sits behind a cutout of the subject (the signature)
#   photo  a full-bleed photo with a fade; add --cutout of the same photo to put the headline behind the subject
#   type   no photo: type on the stage
#
#   py gen_cover.py depth --cutout assets/demo-cutout.png --pre "לראות את" --main "*העולם*|מלמעלה" --tag "BLENDER" --out bird
#   py gen_cover.py type --pre "THE FULL GUIDE" --main "CLAUDE|*CODE*" --size 16x9 --out guide
#
# Needs Python with Playwright:  pip install playwright  &&  playwright install chromium
import argparse, html, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
SIZES = {"9x16": (1080, 1920), "4x5": (1080, 1350), "1x1": (1080, 1080), "16x9": (1280, 720), "og": (1200, 630)}
HEB = re.compile(r"[\u0590-\u05FF]")

p = argparse.ArgumentParser()
p.add_argument("template", choices=["depth", "photo", "type"])
p.add_argument("--main", required=True, help="headline, 1-3 words; '|' breaks the line, *word* gets the gradient")
p.add_argument("--pre", default="", help="small setup line above the headline")
p.add_argument("--front", default="", help="punch line in front of the subject, 1-2 words")
p.add_argument("--cutout", default="", help="subject PNG with a transparent background")
p.add_argument("--photo", default="", help="full-bleed photo (photo template)")
p.add_argument("--tag", default="", help="series chip, top corner")
p.add_argument("--logo", default="", help="your logo file; it sits beside the signature")
p.add_argument("--sign", default="YUV.AI", help="signature, bottom centre")
p.add_argument("--size", choices=list(SIZES), default="9x16")
p.add_argument("--cut-h", type=float, default=0, help="subject height, percent of the frame")
p.add_argument("--cut-x", type=float, default=0, help="subject shift, percent of the width")
p.add_argument("--cut-y", type=float, default=0, help="subject lift from the bottom, percent of the height")
p.add_argument("--front-y", type=float, default=68, help="top of the punch line, percent; keep it off the face")
p.add_argument("--out", required=True, help="file name without extension, written to ./out")
a = p.parse_args()
if a.template == "depth" and not a.cutout: p.error("depth needs --cutout")
if a.template == "photo" and not a.photo: p.error("photo needs --photo")
if a.main.count("*") > 2: p.error("one gradient word per cover")

W, H = SIZES[a.size]
tall = H >= W
uri = lambda f: Path(f).resolve().as_uri()

def text(t):
    t = html.escape(t)
    return re.sub(r"\*([^*]+)\*", r'<span class="g">\1</span>', t)
def lang(t): return "he" if HEB.search(t) else "en"

lines = "".join(f'<div class="t {lang(a.main)} fit">{text(l.strip())}</div>' for l in a.main.split("|"))
pre = f'<div class="t {lang(a.pre)} pre">{text(a.pre)}</div>' if a.pre else ""
front = f'<div class="front t {lang(a.front)}">{text(a.front)}</div>' if a.front else ""
cut_h = a.cut_h or (56 if tall else 88)
cut = (f'<img class="cut" src="{uri(a.cutout)}" style="height:{cut_h}%;bottom:{a.cut_y}%;left:{50 + a.cut_x}%">' if a.cutout else "")
photo = f'<img class="photo" src="{uri(a.photo)}">' if a.photo else ""
logo = f'<img src="{uri(a.logo)}">' if a.logo else ""
tag = f'<div class="tag">{html.escape(a.tag)}</div>' if a.tag else ""

# The Instagram grid shows the middle 3:4 of a 9:16 cover: everything that matters stays inside it.
top = 285 / 1920 if a.size == "9x16" else .055
bottom = 285 / 1920 if a.size == "9x16" else .04
u = min(W, H) / 1080
title_top = {"depth": top + (.05 if tall else .03), "photo": (.55 if not a.cutout else top + .05) if tall else .2, "type": .27 if tall else .24}[a.template]

page_html = f"""<!doctype html><meta charset="utf-8"><style>
@font-face{{font-family:Title;font-weight:700;src:url("{uri(HERE/'fonts/Karantina-700-hebrew.woff2')}");unicode-range:U+0590-05FF,U+FB1D-FB4F}}
@font-face{{font-family:Title;font-weight:700;src:url("{uri(HERE/'fonts/Karantina-700-latin.woff2')}");unicode-range:U+0000-0040,U+005B-0060,U+007B-00FF,U+2000-206F}}
@font-face{{font-family:Title;font-weight:700;src:url("{uri(HERE/'fonts/Anton-Regular.woff2')}");unicode-range:U+0041-005A,U+0061-007A;size-adjust:69.8%}}
@font-face{{font-family:Anton;src:url("{uri(HERE/'fonts/Anton-Regular.woff2')}")}}
@font-face{{font-family:Label;font-weight:800;src:url("{uri(HERE/'fonts/Assistant-800-hebrew.woff2')}");unicode-range:U+0590-05FF,U+FB1D-FB4F}}
@font-face{{font-family:Label;font-weight:800;src:url("{uri(HERE/'fonts/Assistant-800-latin.woff2')}");unicode-range:U+0000-00FF,U+2000-206F}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:{W}px;height:{H}px;overflow:hidden;background:#08080C;color:#fff;position:relative}}
.stage,.photo,.fade{{position:absolute;inset:0;width:100%;height:100%}}
.stage{{background:radial-gradient(80% 46% at 84% 20%,rgba(23,188,207,.22),transparent 70%),radial-gradient(75% 44% at 10% 40%,rgba(122,107,255,.26),transparent 70%),radial-gradient(120% 60% at 50% 108%,rgba(42,34,150,.85),transparent 72%)}}
.photo{{object-fit:cover}}
.fade{{background:linear-gradient(to top,rgba(30,24,112,.92) 0%,rgba(16,14,56,.8) 26%,rgba(8,8,12,.5) 48%,rgba(8,8,12,.12) 70%,rgba(8,8,12,.3) 100%)}}
.dim{{background:rgba(8,8,12,.38)}}
.foot{{background:linear-gradient(to top,rgba(33,27,120,.95) 0%,rgba(33,27,120,.5) 12%,rgba(33,27,120,0) 24%)}}
.title{{position:absolute;left:5%;right:5%;top:{title_top*100:.2f}%;text-align:center}}
.t{{white-space:nowrap;line-height:1}}
.he{{font-family:Title;font-weight:700;direction:rtl}}
.en{{font-family:Anton;font-weight:400;text-transform:uppercase;direction:ltr}}
.fit.he{{line-height:.8}} .fit.en{{line-height:1.12}}
.fit>s{{text-decoration:none;display:inline-block}}
.pre{{font-size:{(118 if tall else 96)*u:.0f}px;margin-bottom:{14*u:.0f}px}} .pre.en{{font-size:{(74 if tall else 66)*u:.0f}px}}
.g{{background:linear-gradient(90deg,#17BCCF,#7A6BFF);-webkit-background-clip:text;background-clip:text;color:transparent;padding:0 .04em}}
.cut{{position:absolute;transform:translateX(-50%)}}
.front{{position:absolute;left:5%;right:5%;top:{a.front_y}%;text-align:center;font-size:{190*u:.0f}px}} .front.en{{font-size:{124*u:.0f}px}}
.tag{{position:absolute;top:{top*100+.6:.2f}%;left:6%;font:800 {30*u:.0f}px/1 Label;padding:{14*u:.0f}px {24*u:.0f}px;border-radius:999px;background:rgba(20,20,27,.6);backdrop-filter:blur(14px);border:1.5px solid rgba(255,255,255,.16)}}
.sign{{position:absolute;left:0;right:0;bottom:{bottom*100+1:.2f}%;display:flex;gap:{14*u:.0f}px;justify-content:center;align-items:center;font:800 {32*u:.0f}px/1 Label;letter-spacing:.2em;text-indent:.2em}}
.sign img{{height:{64*u:.0f}px}}
</style><body>
<div class="stage"></div>{photo}{'<div class="fade"></div>' if a.photo else ''}{'<div class="fade dim"></div>' if a.photo and a.cutout else ''}
<div class="title">{pre}{lines}</div>
{cut}{'<div class="fade foot"></div>' if a.cutout and a.cut_y <= 0 else ''}{front}{tag}
<div class="sign">{logo}<span>{html.escape(a.sign)}</span></div>
<script>
// every headline line fills the column; the cap keeps a one-letter line sane
window.fit = () => {{ for (const el of document.querySelectorAll('.fit')) {{
  el.innerHTML = '<s>' + el.innerHTML + '</s>'; el.style.fontSize = '100px';
  const w = el.firstChild.getBoundingClientRect().width, max = {H * (.27 if tall else .46):.0f};
  el.style.fontSize = Math.min(max, 100 * el.clientWidth / w) + 'px'; }} }};
</script></body>"""

out = Path("out"); out.mkdir(exist_ok=True)
tmp = out / f"_{a.out}.html"
tmp.write_text(page_html, encoding="utf-8")
with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": W, "height": H})
    pg.goto(tmp.resolve().as_uri())
    pg.evaluate("""async () => { await Promise.all([['700 80px Title','אבג A1'],['400 80px Anton','ABC'],['800 30px Label','אבג ABC']].map(([f,t]) => document.fonts.load(f,t))); fit(); }""")
    broken = pg.evaluate("[...document.images].filter(i => !i.naturalWidth).map(i => i.src)")
    if broken: sys.exit(f"image not loaded: {broken}")
    pg.screenshot(path=str(out / f"{a.out}.png"))
    b.close()
tmp.unlink()
print(f"COVER -> {out / (a.out + '.png')}  {W}x{H}")
