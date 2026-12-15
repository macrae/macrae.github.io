"""The Sphere Packing essay's diagrams, as inline SVG. Hand-run.

The essay was written in December 2026 from a Keynote deck of March 2009;
these redraw its figures (and replace its photographs) in the page's own
colours, the `sm-d-*` classes in design.py, so light and dark need one file.
Every number a figure prints is computed here. Prints the markup between
`<!-- sphere:<name> -->` markers; `--write` puts each block into the essay in
place of the previous one:

    .venv/bin/python tools/sphere_figures.py --write
"""
import math
import pathlib
import re
import sys

ESSAY = pathlib.Path(__file__).resolve().parent.parent / "content/posts/sphere-packing/index.md"
R3 = math.sqrt(3)

SQUARE = math.pi / 4                 # density of the square packing
HEXAGONAL = math.pi / (2 * R3)       # density of the hexagonal packing
KEPLER = math.pi / math.sqrt(18)     # density of the cannonball stack


def chord(n):
    """Gap between n points evenly spaced on a circle of radius 2r, where
    r = Dx/sqrt(3), in units of Dx: 2 * 2r * sin(pi/n)."""
    return 4 / R3 * math.sin(math.pi / n)


def unit_perimeter(sides):
    """Perimeter of the regular polygon of area 1 with `sides` sides."""
    a = math.sqrt(4 * math.tan(math.pi / sides) / sides)
    return sides * a


def f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def pc(v, places=2):
    return f"{100 * v:.{places}f}%"


def pts(points):
    return " ".join(f"{f(x)},{f(y)}" for x, y in points)


def svg(w, h, label, body):
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n'
            + "\n".join(body) + "\n</svg>")


def text(x, y, t, cls="sm-d-math", size=17, anchor="middle"):
    return f'<text class="{cls}" x="{f(x)}" y="{f(y)}" font-size="{size}" text-anchor="{anchor}">{t}</text>'


def circle(x, y, r, cls):
    return f'<circle class="{cls}" cx="{f(x)}" cy="{f(y)}" r="{f(r)}"/>'


def dots(centres, r=3.5):
    return ('<g class="sm-d-dot-hot">'
            + "".join(f'<circle cx="{f(x)}" cy="{f(y)}" r="{r}"/>' for x, y in centres)
            + "</g>")


def line(a, b, cls="sm-d-line"):
    return f'<line class="{cls}" x1="{f(a[0])}" y1="{f(a[1])}" x2="{f(b[0])}" y2="{f(b[1])}"/>'


def polygon(points, cls):
    return f'<polygon class="{cls}" points="{pts(points)}"/>'


def regular(cx, cy, radius, n, turn=0.0):
    return [(cx + radius * math.cos(turn + 2 * math.pi * k / n),
             cy + radius * math.sin(turn + 2 * math.pi * k / n)) for k in range(n)]


def clip(name, x, y, w, h):
    return (f'<clipPath id="{name}"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}"/></clipPath>')


# ------------------------------------------------------------------ figures

def stack():
    """Two layers of the cannonball stack, from above: the second layer sits
    in every other hollow of the first."""
    r, x0, y0, cols, rows = 30, 20, 20, 9, 6
    body = [clip("sphere-stack", 20, 20, 480, 260), '<g clip-path="url(#sphere-stack)">']
    first = []
    for j in range(-1, rows):
        for i in range(-1, cols):
            first.append((x0 + 2 * r * i + (r if j % 2 else 0), y0 + R3 * r * j))
    body += [circle(x, y, r, "sm-d-fill") for x, y in first]
    # a triangle of ten balls from the second layer, each resting in a hollow
    # of the first; drawn a little smaller so touching balls stay apart
    hx, hy = x0 + 2 * r * 2 + r, y0 + R3 * r * 4 - r / R3   # above row 4, between balls 2 and 3
    second = [(hx + 2 * r * i + r * j, hy - R3 * r * j)
              for j in range(4) for i in range(4 - j)]
    body += [circle(x, y, r - 1.5, "sm-d-new") for x, y in second]
    body.append("</g>")
    body.append(f'<rect class="sm-d-panel" x="20" y="20" width="480" height="260"/>')
    return svg(520, 300, "The cannonball stack seen from above. The first layer is a "
               "honeycomb of circles; a triangle of ten balls from the second layer, "
               "shaded, rests in the hollows between them.", body)


def planar():
    """Square and hexagonal packings of equal circles, side by side."""
    r, w, h, top = 20, 240, 200, 20
    body = []
    for k, (name, density) in enumerate((("square", SQUARE), ("hexagonal", HEXAGONAL))):
        x0 = 20 + k * 280
        cid = f"sphere-planar-{k}"
        body += [clip(cid, x0, top, w, h), f'<g clip-path="url(#{cid})">']
        for j in range(-1, 8):
            for i in range(-1, 8):
                if k == 0:
                    x, y = x0 + r + 2 * r * i, top + r + 2 * r * j
                else:
                    x, y = x0 + r + 2 * r * i + (r if j % 2 else 0), top + r + R3 * r * j
                body.append(circle(x, y, r, "sm-d-fill"))
        body.append("</g>")
        body.append(f'<rect class="sm-d-panel" x="{x0}" y="{top}" width="{w}" height="{h}"/>')
        body.append(text(x0 + w / 2, top + h + 28, f"{name}: {pc(density)} covered",
                         cls="sm-d-label", size=16))
    return svg(540, 260, f"Equal circles packed two ways. In rows and columns they cover "
               f"{pc(SQUARE)} of the plane; with each row shifted into the gaps of the "
               f"last, {pc(HEXAGONAL)}.", body)


def cell():
    """Three touching circles and the triangle joining their centres."""
    r, cx, base = 70, 260, 200
    a = (cx - r, base)
    b = (cx + r, base)
    c = (cx, base - R3 * r)
    body = [polygon([a, b, c], "sm-d-shade")]
    # the three sectors inside the triangle, each a sixth of a circle
    for p, start in ((a, -60), (b, 180), (c, 60)):
        t0, t1 = math.radians(start), math.radians(start + 60)
        p0 = (p[0] + r * math.cos(t0), p[1] + r * math.sin(t0))
        p1 = (p[0] + r * math.cos(t1), p[1] + r * math.sin(t1))
        body.append(f'<path class="sm-d-new" d="M{f(p[0])},{f(p[1])} L{f(p0[0])},{f(p0[1])} '
                    f'A{r},{r} 0 0 1 {f(p1[0])},{f(p1[1])} Z"/>')
    body += [circle(x, y, r, "sm-d-shape") for x, y in (a, b, c)]
    body.append(polygon([a, b, c], "sm-d-line"))
    body.append(dots([a, b, c]))
    return svg(520, 290, "Three touching circles of radius r. The triangle joining their "
               "centres has sides 2r; inside it are three slices of circle, each a "
               "sixth of a whole one, shaded.", body)


def ring():
    """Eight and seven points on the circle of radius 2r around p0."""
    R, top = 92, 20
    body = []
    for k, n in enumerate((8, 7)):
        cx, cy = 135 + k * 270, top + 120
        p = regular(cx, cy, R, n, -math.pi / 2)
        body.append(circle(cx, cy, R, "sm-d-hidden"))
        body.append(polygon(p, "sm-d-line"))
        body.append(line((cx, cy), p[0], "sm-d-cut"))
        body.append(dots(p + [(cx, cy)]))
        body.append(text(cx + 10, cy + 18, "p<tspan baseline-shift=\"sub\" font-size=\"12\">0</tspan>", anchor="start"))
        body.append(text(cx + 8, cy - R / 2, "2r", anchor="start", size=15))
        s = chord(n)
        verdict = "too close" if s < 1 else "just fits"
        body.append(text(cx, cy + R + 40, f"{n} points: {s:.3f} D<tspan baseline-shift=\"sub\" font-size=\"11\">x</tspan> apart, {verdict}",
                         cls="sm-d-label", size=15))
    return svg(540, 290, f"Points spaced evenly on a circle of radius 2r around p0. Eight are "
               f"{chord(8):.3f} Dx apart, closer than allowed; seven are {chord(7):.3f} Dx "
               f"apart, which just fits.", body)


def hexcell():
    """One point, its six neighbours at Dx, and the hexagon of plane it owns."""
    D, cx, cy = 110, 260, 150
    K = D / R3
    nb = regular(cx, cy, D, 6, 0)
    hexagon = regular(cx, cy, K, 6, math.pi / 6)
    body = [polygon(hexagon, "sm-d-shade"), polygon(hexagon, "sm-d-shape")]
    body += [line((cx, cy), p) for p in nb]
    body.append(line((cx, cy), hexagon[0], "sm-d-cut"))
    body.append(dots(nb + [(cx, cy)]))
    body.append(text(cx + 0.78 * (nb[1][0] - cx) + 16, cy + 0.78 * (nb[1][1] - cy), "D<tspan baseline-shift=\"sub\" font-size=\"12\">x</tspan>"))
    body.append(text((cx + hexagon[0][0]) / 2 + 2, (cy + hexagon[0][1]) / 2 - 8, "K"))
    return svg(520, 300, "A point with six neighbours, each Dx away. The hexagon around it, of "
                         "corner radius K, is the part of the plane closer to it than to any "
                         "neighbour.", body)


def tilings():
    """The three regular tilings at equal tile area, with perimeters."""
    s = 34 / math.sqrt(1.0)  # pixels per unit of length, at tile area 1
    w, h, top = 160, 150, 20
    body = []
    for k, n in enumerate((3, 4, 6)):
        a = math.sqrt(4 * math.tan(math.pi / n) / n) * s   # side, in pixels
        x0 = 20 + k * 180
        cid = f"sphere-tile-{k}"
        body += [clip(cid, x0, top, w, h), f'<g clip-path="url(#{cid})">']
        if n == 4:
            for j in range(-1, 8):
                for i in range(-1, 8):
                    x, y = x0 + i * a, top + j * a
                    body.append(polygon([(x, y), (x + a, y), (x + a, y + a), (x, y + a)], "sm-d-fill"))
        elif n == 3:
            hh = a * R3 / 2
            for j in range(-1, 8):
                for i in range(-2, 10):
                    x, y = x0 + i * a / 2, top + j * hh
                    if (i + j) % 2 == 0:
                        body.append(polygon([(x, y + hh), (x + a / 2, y), (x + a, y + hh)], "sm-d-fill"))
                    else:
                        body.append(polygon([(x, y), (x + a, y), (x + a / 2, y + hh)], "sm-d-fill"))
        else:
            for j in range(-1, 8):
                for i in range(-1, 8):
                    x = x0 + i * 1.5 * a
                    y = top + j * R3 * a + (R3 * a / 2 if i % 2 else 0)
                    body.append(polygon(regular(x, y, a, 6), "sm-d-fill"))
        body.append("</g>")
        body.append(f'<rect class="sm-d-panel" x="{x0}" y="{top}" width="{w}" height="{h}"/>')
        name = {3: "triangles", 4: "squares", 6: "hexagons"}[n]
        body.append(text(x0 + w / 2, top + h + 26, f"{name}: {unit_perimeter(n):.3f}",
                         cls="sm-d-label", size=15))
    return svg(560, 210, f"The three regular tilings, every tile of area 1. Each tile's "
               f"perimeter: triangles {unit_perimeter(3):.3f}, squares "
               f"{unit_perimeter(4):.3f}, hexagons {unit_perimeter(6):.3f}.", body)


FIGURES = {"stack": stack(), "planar": planar(), "cell": cell(), "ring": ring(),
           "hexcell": hexcell(), "tilings": tilings()}


def main(write):
    if not write:
        for name, markup in FIGURES.items():
            print(f"<!-- sphere:{name} -->\n{markup}\n")
        return
    s = ESSAY.read_text(encoding="utf-8")
    for name, markup in FIGURES.items():
        pattern = re.compile(rf"<!-- sphere:{name} -->\n<svg.*?</svg>", re.S)
        if not pattern.search(s):
            raise SystemExit(f"no <!-- sphere:{name} --> block in the essay")
        s = pattern.sub(lambda _m: f"<!-- sphere:{name} -->\n{markup}", s)
    ESSAY.write_text(s, encoding="utf-8")


if __name__ == "__main__":
    main("--write" in sys.argv)
