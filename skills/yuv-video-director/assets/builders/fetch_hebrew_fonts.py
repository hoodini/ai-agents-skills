"""Fetch the Neon Studio Hebrew faces (yuv-design-system §2) as woff2 subsets covering the FULL
Hebrew alphabet + latin + digits: Assistant 700/800 (headlines, running text,
captions) and Karantina 700 (short lockups over photos only),
plus JetBrains Mono 500 for links and code. The HyperFrames renderer can't auto-resolve them, so the templates declare @font-face."""
import re, urllib.request, urllib.parse, os
os.makedirs("fonts", exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
TEXT = ("אבגדהוזחטיכךלמםנןסעפףצץקרשת"
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
        "?!,.·:;-–—'\"()%+=×@ ")
def fetch(family, w, out):
    url = "https://fonts.googleapis.com/css2?family=%s:wght@%d&text=%s" % (family.replace(" ", "+"), w, urllib.parse.quote(TEXT))
    css = urllib.request.urlopen(urllib.request.Request(url, headers=UA)).read().decode()
    m = re.search(r"url\((https://[^)]+)\)", css)
    open(out, "wb").write(urllib.request.urlopen(urllib.request.Request(m.group(1), headers=UA)).read())
    print(out, os.path.getsize(out), "bytes")
fetch("Karantina", 700, "fonts/Karantina-700.woff2")
fetch("Assistant", 700, "fonts/Assistant-700.woff2")
fetch("Assistant", 800, "fonts/Assistant-800.woff2")
fetch("JetBrains Mono", 500, "fonts/JetBrainsMono-500.woff2")
