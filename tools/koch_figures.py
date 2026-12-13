"""The Koch's Snowflake essay's diagrams, as inline SVG. Hand-run.

They replace the 2020 screenshots, which were black on white and lit up the
page in dark mode. These take every colour from the page (the `sm-d-*`
classes in design.py), so they follow light and dark with no second file.
Prints the markup between `<!-- koch:<name> -->` markers; `--write` puts each
block into the essay in place of the previous one:

    .venv/bin/python tools/koch_figures.py --write
"""
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from koch_gif import koch  # noqa: E402  the same construction as the animation

ESSAY = pathlib.Path(__file__).resolve().parent.parent / "content/posts/kochs-snowflake/index.md"
R3 = math.sqrt(3)


def f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def pts(points):
    return " ".join(f"{f(x)},{f(y)}" for x, y in points)


def tri(x, y, side, up=True):
    """An equilateral triangle, base centred on x at height y."""
    h = side * R3 / 2
    return [(x - side / 2, y), (x, y - h if up else y + h), (x + side / 2, y)]


def stage(n, cx, cy, side):
    """The snowflake after n steps, the starting triangle of side `side`
    centred on (cx, cy). Clockwise on screen, so koch() pushes outward."""
    h = side * R3 / 2
    p = [(cx - side / 2, cy + h / 3), (cx, cy - 2 * h / 3), (cx + side / 2, cy + h / 3)]
    for _ in range(n):
        p = koch(p)
    return p


def added(n, cx, cy, side):
    """The small triangles step n adds: one on the middle third of each side
    of stage n - 1."""
    out = []
    p = stage(n - 1, cx, cy, side)
    for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]):
        dx, dy = (x1 - x0) / 3, (y1 - y0) / 3
        a, b = (x0 + dx, y0 + dy), (x0 + 2 * dx, y0 + 2 * dy)
        c, s = math.cos(-math.pi / 3), math.sin(-math.pi / 3)
        out.append([a, (a[0] + dx * c - dy * s, a[1] + dx * s + dy * c), b])
    return out


def svg(w, h, label, body):
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n'
            + "\n".join(body) + "\n</svg>")


def text(x, y, t, cls="sm-d-math", size=17, anchor="middle"):
    return f'<text class="{cls}" x="{f(x)}" y="{f(y)}" font-size="{size}" text-anchor="{anchor}">{t}</text>'


def height():
    side, x0, y0 = 240, 140, 236
    t = tri(x0 + side / 2, y0, side)
    apex, mid = t[1], (x0 + side / 2, y0)
    body = [
        f'<polygon class="sm-d-shape" points="{pts(t)}"/>',
        f'<line class="sm-d-cut" x1="{f(apex[0])}" y1="{f(apex[1])}" x2="{f(mid[0])}" y2="{f(mid[1])}"/>',
        text(mid[0] + 14, (apex[1] + y0) / 2 + 6, "h", anchor="start"),
        text((apex[0] + t[2][0]) / 2 + 16, (apex[1] + y0) / 2, "s", anchor="start"),
        text((mid[0] + t[2][0]) / 2, y0 + 26, "s/2"),
    ]
    return svg(520, 270, "An equilateral triangle with side s. Its height h runs from the top "
               "corner straight down to the middle of the base, cutting the base into two "
               "halves of s/2.", body)


def growth(n):
    """Stage n - 1, plus the triangles step n adds, equals stage n."""
    side = 150 if n == 1 else 132
    cy, top = 130, 26
    left, plus, mid, equals, right = 100, 212, 310, 408, 520
    new = added(n, 0, 0, side)
    sw = math.dist(new[0][0], new[0][2])
    cols = 1 if n == 1 else 3
    rows = math.ceil(len(new) / cols)
    gap = 12 if n == 1 else 9
    th = sw * R3 / 2
    y0 = cy - (rows * th + (rows - 1) * gap) / 2 + 12
    body = [text(left, top, f"n = {n - 1}", "sm-d-label", 15),
            text(right, top, f"n = {n}", "sm-d-label", 15),
            f'<polygon class="sm-d-fill" points="{pts(stage(n - 1, left, cy, side))}"/>',
            text(plus, cy + 8, "+", "sm-d-label", 26)]
    for i in range(len(new)):
        r, c = divmod(i, cols)
        x = mid + (c - (cols - 1) / 2) * (sw + gap)
        body.append(f'<polygon class="sm-d-new" points="{pts(tri(x, y0 + r * (th + gap) + th, sw))}"/>')
    body.append(text(equals, cy + 8, "=", "sm-d-label", 26))
    body.append(f'<polygon class="sm-d-fill" points="{pts(stage(n - 1, right, cy, side))}"/>')
    for t in added(n, right, cy, side):
        body.append(f'<polygon class="sm-d-new" points="{pts(t)}"/>')
    count = "three" if n == 1 else "twelve"
    return svg(620, 250,
               f"Step {n}: the shape after step {n - 1}, plus {count} small triangles, "
               f"makes the shape after step {n}.", body)


def sides(n):
    side, cx, cy = 150, 110, 120
    body = [f'<polygon class="sm-d-shape" points="{pts(stage(n, cx, cy, side))}"/>']
    if n:
        for a, _peak, b in added(n, cx, cy, side):
            body.append(f'<line class="sm-d-cut" x1="{f(a[0])}" y1="{f(a[1])}" '
                        f'x2="{f(b[0])}" y2="{f(b[1])}"/>')
    what = ["an equilateral triangle",
            "the six-pointed star, with the middle third of each original side dashed",
            "the star with a small triangle on each of its twelve sides, the replaced "
            "middle thirds dashed"][n]
    return svg(220, 230, f"Step {n}: {what}.", body)


FIGURES = {"height": height(), "growth-1": growth(1), "growth-2": growth(2),
           "sides-0": sides(0), "sides-1": sides(1), "sides-2": sides(2)}


def main(write):
    if not write:
        for name, markup in FIGURES.items():
            print(f"<!-- koch:{name} -->\n{markup}\n")
        return
    s = ESSAY.read_text(encoding="utf-8")
    for name, markup in FIGURES.items():
        pattern = re.compile(rf"<!-- koch:{name} -->\n<svg.*?</svg>", re.S)
        if not pattern.search(s):
            raise SystemExit(f"no <!-- koch:{name} --> block in the essay")
        s = pattern.sub(lambda _m: f"<!-- koch:{name} -->\n{markup}", s)
    ESSAY.write_text(s, encoding="utf-8")


if __name__ == "__main__":
    main("--write" in sys.argv)
