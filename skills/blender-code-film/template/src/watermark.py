"""python watermark.py OUT.png LOGO.png    A 1920x1080 overlay: your logo with two lines of text (env TITLE, OWNER), and a fainter echo higher up so that cropping does not remove it."""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F = lambda s: ImageFont.truetype(os.environ.get('FONT', 'C:/Windows/Fonts/segoeuib.ttf' if os.name == 'nt' else 'DejaVuSans-Bold.ttf'), s)
im = Image.new('RGBA', (1920, 1080))
def mark(cx, cy, k, op):
    L = Image.new('RGBA', im.size); d = ImageDraw.Draw(L)
    p = Image.open(sys.argv[2]).convert('RGBA'); h = int(74 * k); p = p.crop(p.getbbox()); p = p.resize((int(p.width * h / p.height), h), Image.LANCZOS)
    a, b = F(int(38 * k)), F(int(17 * k)); t, n = os.environ.get('TITLE', 'YUV.AI'), os.environ.get('OWNER', 'YUVAL AVIDANI')
    w = p.width + int(16 * k) + max(d.textlength(t, a), d.textlength(n, b)); x, y = cx - w / 2, cy - h / 2
    L.alpha_composite(p, (int(x), int(y))); tx = x + p.width + 16 * k
    d.text((tx, cy - 38 * k), t, (255, 255, 255, 255), a); d.text((tx + 1, cy + 11 * k), n, (255, 255, 255, 235), b)
    A = L.getchannel('A'); S = Image.new('RGBA', im.size, (0, 0, 0, 0)); S.putalpha(A.filter(ImageFilter.GaussianBlur(4 * k)).point(lambda v: int(v * .55)))
    S.alpha_composite(L); S.putalpha(S.getchannel('A').point(lambda v: int(v * op))); im.alpha_composite(S)
mark(1716, 1004, 1., .78)
mark(960, 300, .72, .17)
im.save(sys.argv[1])
