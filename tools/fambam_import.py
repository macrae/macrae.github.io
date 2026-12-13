"""Fambam, Hearth-Spark: the printed cards -> content/work/fambam/.

HAND-RUN (`make fambam SRC=...`). Never part of `make site`: it needs Pillow
and reads a private folder outside this repository.

It copies exactly three things across the privacy line: the 100 final card
faces and the card back, re-encoded as webp (which carries no metadata);
each card's NAME and GROUP from set.json, as alt text and for the sections;
and, for a re-dressed card, the name of the REAL card it plays as (a public
card name), which becomes a link to that card on Mana Map. Nothing else in
the source folder is read.

It rewrites the grid between each pair of `cards:<group>` markers in index.md
and nothing else: the headings and sentences around them are authored there.
"""
import json
import pathlib
import re
import sys
import urllib.parse

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
PIECE = ROOT / "content" / "work" / "fambam"
FULL_W, THUMB_W, QUALITY = 1000, 360, 82
COUNT = 100

# set.json's `group` values, each with its own pair of markers in index.md:
#   <!-- cards:Custom:start --> ... <!-- cards:Custom:end -->
# THE HEADINGS AND SENTENCES AROUND THE MARKERS ARE AUTHORED in index.md;
# this tool writes only the grid between a pair.
GROUPS = ("Commander", "Custom", "White-label", "Land")

# SAME ABILITY TEXT, SAME CARD (Sean, 12 December 2026). set.json files these
# as custom designs, but each has the rules text of a real card and differs
# only in its creature type, its cost, its colour or being legendary. "Only
# when the ability text has changed should we classify it as a new custom
# card." The page is for people who mostly do not play; no finer accounting
# than this is wanted. Found by comparing every custom card's text with the
# real card pool; the near-misses (a changed number, an added keyword) stay
# custom.
SAME_AS = {
    9: "Llanowar Elves",     # Glorietta Gopher
    10: "Sporemound",        # Gopher Colony: the token is a Gopher, not a Saproling
    17: "Soul's Fire",       # Red Comet
    25: "Tail Slash",        # Creek Patrol
}

# Cards the prose links to: name -> the id its figure carries.
ANCHORS = {"Family Photo": "family-photo"}

# Where a real card lives on Mana Map. A copy of sitegen.spec.MANAMAP_URL (a
# test holds the two together); the viewer there opens on `?card=<name>`.
MANAMAP_URL = "https://seanmacrae.com/manamap/"


def classify(cards):
    """set.json's cards as the page shows them: each with its `group` and,
    for a re-dressed card, `plays_as`. Pure; the input is not changed."""
    out = []
    for c in cards:
        same = SAME_AS.get(c["num"])
        if same and c["group"] != "Custom":
            raise SystemExit(f"card {c['num']} is in SAME_AS but set.json no longer "
                             f"calls it Custom ({c['group']}); drop it from SAME_AS")
        out.append({"num": c["num"], "name": c["name"],
                    "group": "White-label" if same else c["group"],
                    "plays_as": same or (c.get("plays_as") or "").strip()})
    return out


def map_link(real):
    """A real card's address on Mana Map."""
    return MANAMAP_URL + "?card=" + urllib.parse.quote(real)


def encode(src, dest, width):
    """One webp at `width`, stripped of everything but pixels."""
    with Image.open(src) as im:
        im = im.convert("RGB")
        height = round(im.height * width / im.width)
        im = im.resize((width, height), Image.LANCZOS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        im.save(dest, "WEBP", quality=QUALITY, method=6)
    return width, height


def grid(cards, group, thumb_size):
    """One group's cards as a grid. Pure: cards in, text out."""
    w, h = thumb_size
    rows = sorted((c for c in cards if c["group"] == group), key=lambda c: c["num"])
    if not rows:
        raise SystemExit(f"no cards in group {group!r}")
    # Under a re-dressed card, the real card's name, linking to it on Mana
    # Map. The viewer (content/assets/viewer.js) repeats whatever link a
    # figure's caption holds.
    def caption(c):
        if not c.get("plays_as"):
            return ""
        return (f'<figcaption><a class="sm-external" href="{escape(map_link(c["plays_as"]))}" '
                f'rel="noopener">{escape(c["plays_as"])}</a></figcaption>')
    # A card the prose points at gets an address on the page.
    def anchor(c):
        return f' id="{ANCHORS[c["name"]]}"' if c["name"] in ANCHORS else ""
    figs = "".join(
        f'<figure{anchor(c)}><a href="cards/{c["num"]:03d}.webp">'
        f'<img alt="{escape(c["name"])}" height="{h}" loading="lazy" '
        f'src="cards/t/{c["num"]:03d}.webp" width="{w}"/></a>{caption(c)}</figure>'
        for c in rows)
    return f'<div class="sm-gallery sm-cards sm-bleed">{figs}</div>'


def escape(text):
    return (text.replace("&", "&amp;").replace('"', "&quot;")
                .replace("<", "&lt;").replace(">", "&gt;"))


def main(argv):
    if len(argv) != 2:
        raise SystemExit("usage: fambam_import.py <path to the fambam folder>")
    src = pathlib.Path(argv[1]).expanduser()
    cards = classify(json.loads((src / "set.json").read_text(encoding="utf-8"))["cards"])
    if len(cards) != COUNT or sorted(c["num"] for c in cards) != list(range(1, COUNT + 1)):
        raise SystemExit(f"expected cards 1..{COUNT}, found {len(cards)}")
    size = None
    for c in cards:
        n = c["num"]
        hits = sorted((src / "cards").glob(f"{n:03d} - *.png"))
        if len(hits) != 1:
            raise SystemExit(f"card {n}: expected one final image, found {len(hits)}")
        encode(hits[0], PIECE / "cards" / f"{n:03d}.webp", FULL_W)
        this = encode(hits[0], PIECE / "cards" / "t" / f"{n:03d}.webp", THUMB_W)
        if size not in (None, this):
            raise SystemExit(f"card {n}: thumbnail is {this}, the others are {size}")
        size = this
    back = sorted((src / "cards").glob("000 - *.png"))
    if len(back) != 1:
        raise SystemExit("expected one card back")
    encode(back[0], PIECE / "cards" / "back.webp", FULL_W)

    stray = sorted({c["group"] for c in cards} - set(GROUPS))
    if stray:
        raise SystemExit(f"set.json has groups index.md has no markers for: {stray}")
    page = PIECE / "index.md"
    text = page.read_text(encoding="utf-8")
    for group in GROUPS:
        start, end = f"<!-- cards:{group}:start -->", f"<!-- cards:{group}:end -->"
        if text.count(start) != 1 or text.count(end) != 1:
            raise SystemExit(f"{page} needs exactly one {start} and one {end}")
        block = f"{start}\n{grid(cards, group, size)}\n{end}"
        text = re.sub(re.escape(start) + r".*?" + re.escape(end), lambda _: block,
                      text, flags=re.S)
    page.write_text(text, encoding="utf-8")
    print(f"{COUNT} cards and the back -> {PIECE.relative_to(ROOT)}/cards")


if __name__ == "__main__":
    main(sys.argv)
