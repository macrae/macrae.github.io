"""The CardBERT page's figure: two spaces, the same 12,000 cards, by colour identity.

Hand-run, macOS (it uses a system font). Reads Mana Map's projection file and
writes the light and dark pictures:

    .venv/bin/python tools/cardbert_figure.py ~/mana-map/data/eval/space_projections.json content/work/mana-map/cardbert
"""
import json, sys, random
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]
d = json.load(open(src))
ident = d["facts"]["identity"]
FIGURES = {
    "spaces": [("function (ability)", "function"), ("cardbert (masked fields)", "CardBERT")],
    "autoencoder": [("vae (masked imputation)", "The autoencoder")],
}
NAMES = [("W", "White"), ("U", "Blue"), ("B", "Black"), ("R", "Red"), ("G", "Green"), ("C", "Colourless"),
         (None, "Two or more colours")]
S = 3                                    # drawn large, then reduced
PW, PH, GAP, BOT, ROW = 690, 560, 36, 8, 40
THEMES = {
    "light": dict(bg=(251, 250, 247), other=(27, 26, 23, 22), ink=(27, 26, 23), rule=(215, 211, 202),
                  pal=dict(W=(214, 168, 28), U=(38, 110, 190), B=(120, 70, 160), R=(205, 62, 44), G=(34, 140, 78), C=(120, 116, 108))),
    "dark": dict(bg=(22, 21, 19), other=(236, 231, 220, 20), ink=(236, 231, 220), rule=(62, 59, 54),
                 pal=dict(W=(240, 208, 96), U=(96, 165, 240), B=(178, 132, 222), R=(240, 110, 92), G=(92, 196, 128), C=(170, 165, 155))),
}


def font(size, idx=0):
    return ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", size * S, index=idx)


def norm(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    k = min((PW - 30) / (x1 - x0), (PH - 30) / (y1 - y0))
    ox = (PW - k * (x1 - x0)) / 2; oy = (PH - k * (y1 - y0)) / 2
    return [(ox + k * (x - x0), oy + k * (y - y0)) for x, y in pts]


def legend(dr, t, width, draw=True):
    """The key, wrapped to `width`. Returns how many rows it took."""
    x, row = 2, 0
    for key, label in NAMES:
        w = 26 + dr.textlength(label, font=font(23)) / S
        if x + w > width and x > 2:
            x, row = 2, row + 1
        if draw:
            y = row * ROW
            fill = t["pal"][key] if key else t["other"][:3] + (90,)
            dr.ellipse([x * S, (y + 16) * S, (x + 18) * S, (y + 34) * S], fill=fill)
            dr.text(((x + 26) * S, (y + 11) * S), label, font=font(23), fill=t["ink"])
        x += w + 30
    return row + 1


order = list(range(len(ident)))
random.Random(7).shuffle(order)          # no colour is drawn on top of the rest
for stem, spaces in FIGURES.items():
    W = len(spaces) * PW + (len(spaces) - 1) * GAP
    for name, t in THEMES.items():
        probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        TOP = legend(probe, t, W, draw=False) * ROW + 64
        H = TOP + PH + BOT
        im = Image.new("RGB", (W * S, H * S), t["bg"])
        dr = ImageDraw.Draw(im, "RGBA")
        legend(dr, t, W)
        for c, (key, label) in enumerate(spaces):
            pts = norm(d["spaces"][key]["points"])
            x0 = c * (PW + GAP)
            dr.text(((x0 + 2) * S, (TOP - 46) * S), label, font=font(26, 1), fill=t["ink"])
            dr.line([(x0 * S, (TOP - 6) * S), ((x0 + PW) * S, (TOP - 6) * S)], fill=t["rule"], width=S)
            for lit in (False, True):
                for i in order:
                    if (ident[i] in t["pal"]) == lit:
                        X, Y = (x0 + pts[i][0]) * S, (TOP + pts[i][1]) * S
                        fill = t["pal"][ident[i]] + (215,) if lit else t["other"]
                        dr.ellipse([X - 2.6 * S, Y - 2.6 * S, X + 2.6 * S, Y + 2.6 * S], fill=fill)
        im = im.resize((W, H), Image.LANCZOS)
        im.save(f"{out}/{stem}-{name}.webp", quality=84, method=6)
        print(stem, name, im.size)
