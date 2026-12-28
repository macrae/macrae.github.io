"""A piece's picture: content/work/<slug>/hero.jpg, 1200x630.

HAND-RUN. Never part of `make site`: it needs Pillow.

    .venv/bin/python tools/hero.py <slug> <picture> [<picture> ...]

`hero:` in a piece's front matter names the file. It is the picture beside the
piece on the landing page, across its row on /projects/, and the one a shared
link shows, which is why it is this shape (the size link previews are cut to)
and a JPEG (the one format every one of them reads).

    one picture       scaled and cut to fill the frame, from its centre
    several           side by side at one height on a dark ground, in the
                      order given: a row of cards, a before and an after

Pixels only: whatever the sources carried (a phone's GPS, a camera's serial
number) is not copied, and a test reads every hero for metadata.
"""
import pathlib
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = ROOT / "content" / "work"
SIZE = (1200, 630)
GROUND = (22, 21, 19)       # --sm-paper in the dark scheme: sits in both
MARGIN = 44                 # around a row of pictures, and half between them
QUALITY = 84
NAME = "hero.jpg"


def fill(im, size=SIZE):
    """One picture, cut to the frame from its centre."""
    w, h = size
    scale = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    left, top = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((left, top, left + w, top + h))


def row(ims, size=SIZE):
    """Several pictures at one height, centred as a group on the ground."""
    w, h = size
    gap = MARGIN // 2
    # As tall as the frame allows, or shorter if the row would not fit across.
    room = w - 2 * MARGIN - gap * (len(ims) - 1)
    tall = min(h - 2 * MARGIN, int(room / sum(im.width / im.height for im in ims)))
    sized = [im.resize((round(im.width * tall / im.height), tall), Image.LANCZOS) for im in ims]
    across = sum(im.width for im in sized) + gap * (len(sized) - 1)
    out = Image.new("RGB", size, GROUND)
    x = (w - across) // 2
    for im in sized:
        out.paste(im, (x, (h - tall) // 2))
        x += im.width + gap
    return out


def build(sources, dest):
    ims = []
    for src in sources:
        with Image.open(src) as im:
            ims.append(im.convert("RGB"))
    out = fill(ims[0]) if len(ims) == 1 else row(ims)
    clean = Image.new("RGB", out.size)
    clean.paste(out)                                    # pixels only
    dest.parent.mkdir(parents=True, exist_ok=True)
    clean.save(dest, "JPEG", quality=QUALITY, optimize=True, progressive=True)
    return clean.size


def main(argv):
    if len(argv) < 3:
        raise SystemExit(__doc__)
    piece = WORK / argv[1]
    if not (piece / "index.md").exists():
        raise SystemExit(f"no piece at {piece.relative_to(ROOT)}")
    size = build([pathlib.Path(a).expanduser() for a in argv[2:]], piece / NAME)
    print(f"{NAME}  {size[0]}x{size[1]}  -> {piece.relative_to(ROOT)}/  "
          f"(add `hero: {NAME}` to its front matter)")


if __name__ == "__main__":
    main(sys.argv)
