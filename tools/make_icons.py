"""Draw the favicon, the touch icon and the default share image. HAND-RUN.

These are committed files under content/assets/ rather than something
`make site` draws, because a picture rendered at build time would make the
byte-identical gate depend on which fonts and which Pillow the machine has.
Re-run this when the wordmark or the paper colour changes, then commit.
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "content" / "assets"

PAPER = "#fbfaf7"
INK = "#1b1a17"
ACCENT = "#7a2e1e"
SOFT = "#5f5b52"

SERIFS = [
    "/System/Library/Fonts/Supplemental/Iowan Old Style.ttc",
    "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
    "/System/Library/Fonts/Supplemental/Georgia.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
]


def font(size, bold=True):
    for path in SERIFS:
        if Path(path).exists():
            try:
                # The .ttc carries several faces; index 1 is the bold cut in
                # Iowan Old Style. Fall back to face 0 for a plain .ttf.
                return ImageFont.truetype(path, size, index=1 if bold and path.endswith(".ttc") else 0)
            except OSError:
                return ImageFont.truetype(path, size)
    sys.exit("no serif font found; add one to SERIFS")


def favicon_svg():
    # Plain SVG text in the site's own serif stack. Browsers render it with
    # whatever serif they have, which is exactly how the wordmark renders.
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        f'<rect width="64" height="64" rx="8" fill="{PAPER}"/>'
        '<text x="32" y="47" text-anchor="middle" font-family="Iowan Old Style,'
        ' Palatino, Georgia, serif" font-weight="600" font-size="44"'
        f' fill="{INK}">S</text>'
        f'<rect x="14" y="54" width="36" height="3" fill="{ACCENT}"/>'
        '</svg>\n'
    )
    (OUT / "favicon.svg").write_text(svg, encoding="utf-8")


def touch_icon():
    im = Image.new("RGB", (180, 180), PAPER)
    d = ImageDraw.Draw(im)
    f = font(124)
    d.text((90, 84), "S", font=f, fill=INK, anchor="mm")
    d.rectangle([40, 150, 140, 158], fill=ACCENT)
    im.save(OUT / "apple-touch-icon.png", optimize=True)


def share_image():
    im = Image.new("RGB", (1200, 630), PAPER)
    d = ImageDraw.Draw(im)
    d.text((600, 275), "Sean MacRae", font=font(118), fill=INK, anchor="mm")
    d.rectangle([520, 352, 680, 356], fill=ACCENT)
    d.text((600, 410), "Data science, mathematics, and things I have been thinking about",
           font=font(34, bold=False), fill=SOFT, anchor="mm")
    im.save(OUT / "share-default.png", optimize=True)


if __name__ == "__main__":
    favicon_svg()
    touch_icon()
    share_image()
    for name in ("favicon.svg", "apple-touch-icon.png", "share-default.png"):
        print(f"{name}: {(OUT / name).stat().st_size:,} bytes")
