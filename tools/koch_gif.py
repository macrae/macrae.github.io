"""The Koch's Snowflake essay's animation: stages 0 to 6, looping. Hand-run.

Drawn from the construction itself rather than cut from the 2020 screen
recordings, so every stage sits in the same frame at the same scale. Writes a
light and a dark GIF beside the essay (macOS: it uses a system font):

    .venv/bin/python tools/koch_gif.py content/posts/kochs-snowflake/media
"""
import math
import sys

from PIL import Image, ImageDraw, ImageFont

STAGES = 7                 # n = 0 .. 6
SIZE = 520                 # pixels, square
PAD = 34                   # pixels around the finished flake
S = 3                      # drawn large, then reduced, for smooth lines
HOLD_MS, LAST_MS = 1100, 2600
THEMES = {"light": ((251, 250, 247), (27, 26, 23), (110, 106, 98)),
          "dark": ((22, 21, 19), (236, 231, 220), (160, 155, 146))}


def koch(points):
    """One step: every side becomes four, with the middle third pushed out."""
    out = []
    for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
        dx, dy = (x1 - x0) / 3, (y1 - y0) / 3
        a, b = (x0 + dx, y0 + dy), (x0 + 2 * dx, y0 + 2 * dy)
        # Rotate the middle third by -60 degrees: outward for a clockwise loop.
        c, s = math.cos(-math.pi / 3), math.sin(-math.pi / 3)
        peak = (a[0] + dx * c - dy * s, a[1] + dx * s + dy * c)
        out += [(x0, y0), a, peak, b]
    return out


def main(out):
    # Build at unit size, then fit the FINISHED flake to the frame so every
    # stage shares one scale and one centre.
    tri = [(0.0, 0.0), (0.5, -math.sqrt(3) / 2), (1.0, 0.0)]   # clockwise on screen
    stages = [tri]
    for _ in range(STAGES - 1):
        stages.append(koch(stages[-1]))
    xs = [x for x, _ in stages[-1]]
    ys = [y for _, y in stages[-1]]
    k = (SIZE - 2 * PAD) * S / max(max(xs) - min(xs), max(ys) - min(ys))
    ox = (SIZE * S - k * (max(xs) - min(xs))) / 2 - k * min(xs)
    oy = (SIZE * S - k * (max(ys) - min(ys))) / 2 - k * min(ys)
    stages = [[(ox + k * x, oy + k * y) for x, y in pts] for pts in stages]
    font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 17 * S)
    for name, (bg, ink, soft) in THEMES.items():
        frames = []
        for n, pts in enumerate(stages):
            im = Image.new("RGB", (SIZE * S, SIZE * S), bg)
            dr = ImageDraw.Draw(im)
            dr.line(pts + pts[:1], fill=ink, width=2 * S, joint="curve")
            dr.text((10 * S, (SIZE - 28) * S), f"n = {n}", font=font, fill=soft)
            frames.append(im.resize((SIZE, SIZE), Image.LANCZOS)
                            .quantize(colors=16, dither=Image.Dither.NONE))
        frames[0].save(f"{out}/koch-{name}.gif", save_all=True, append_images=frames[1:],
                       duration=[HOLD_MS] * (STAGES - 1) + [LAST_MS], loop=0,
                       optimize=True, disposal=1)
        print(name, len(frames), "frames")


if __name__ == "__main__":
    main(sys.argv[1])
