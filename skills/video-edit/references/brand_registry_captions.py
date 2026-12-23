"""Put the two registry caption components in the Neon Studio look.

`hyperframes add caption-kinetic-slam` and `hyperframes add caption-parallax-layers`
install in their catalog colours (gold, and red serif type). Run this once in the
project folder after adding them:

    python brand_registry_captions.py

It edits compositions/components/ in place and can be run again safely.
For another brand, change the values in SWAPS.
"""
from pathlib import Path

LATIN = '"Anton", "Karantina", sans-serif'
SWAPS = {
    "caption-kinetic-slam.html": {
        "#FFD700": "#5DE1EE",
        '"Anton", sans-serif': LATIN,
        "family=Anton&display": "family=Anton&family=Karantina:wght@700&display",
    },
    "caption-parallax-layers.html": {
        "#eeeeee": "#5DE1EE",
        "#e50914": "#FFFFFF",
        "#a30610": "#4645AA",
        '"Instrument Serif", serif': LATIN,
        '"Instrument Serif"': '"Anton"',
        "Instrument+Serif:ital@0;1": "Anton&family=Karantina:wght@700",
    },
}

for name, swaps in SWAPS.items():
    path = Path("compositions/components") / name
    if not path.exists():
        print("not installed, skipped:", name)
        continue
    text = path.read_text(encoding="utf-8")
    for old, new in swaps.items():
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")
    print("recoloured:", name)
