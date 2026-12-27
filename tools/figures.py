"""What the figure tools share: the chart helpers, and the one way a drawn
figure gets into a page.

    <!-- prefix:name -->
    <svg ...> ... </svg>

Each tool (koch, sphere, covid, comicsnet, nfl) draws its figures as inline
SVG and names the pages they belong to; `run` prints them or, with `--write`,
swaps each into its page after its marker. There were five copies of that
loop and the helpers lived in covid_figures.py, which the other tools
imported, data-reading top level and all.

`swap` is pure, and WRITING TWICE CHANGES NOTHING: tests/test_figures.py
swaps every tool's figures into its committed page and expects the page back,
so a figure edited by hand in the markdown, or a tool changed and not re-run,
fails the suite.
"""
import math
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent


def swap(page, prefix, blocks, where="the page"):
    """`page` with each named block's <svg> replaced. Pure: text in, text out."""
    for name, markup in blocks.items():
        pattern = re.compile(rf"<!-- {prefix}:{name} -->\n<svg.*?</svg>", re.S)
        if not pattern.search(page):
            raise SystemExit(f"no <!-- {prefix}:{name} --> block in {where}")
        page = pattern.sub(lambda _m: f"<!-- {prefix}:{name} -->\n{markup}", page)
    return page


def run(prefix, pages, write):
    """Print every figure, or with `write` put each into its page.
    `pages` is {path: {name: markup}}."""
    for path, blocks in pages.items():
        if not write:
            for name, markup in blocks.items():
                print(f"<!-- {prefix}:{name} -->\n{markup}\n")
            continue
        where = str(path.relative_to(ROOT))
        path.write_text(swap(path.read_text(encoding="utf-8"), prefix, blocks, where),
                        encoding="utf-8")
        print(f"wrote {len(blocks)} figures into {where}")


# ------------------------------------------------------------------ draw --

def f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;")


def text(x, y, t, cls=None, size=13, anchor="middle", extra=""):
    c = f' class="{cls}"' if cls else ""
    return f'<text{c} x="{f(x)}" y="{f(y)}" font-size="{size}" text-anchor="{anchor}"{extra}>{t}</text>'


def svg(w, h, label, body):
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">\n'
            + "\n".join(body) + "\n</svg>")


def nice(lo, hi, n=5):
    """Round tick values covering [lo, hi]."""
    span = hi - lo
    step = 10 ** math.floor(math.log10(span / n))
    for m in (1, 2, 2.5, 5, 10):
        if span / (step * m) <= n:
            step *= m
            break
    first = math.ceil(lo / step - 1e-9) * step
    out, v = [], first
    while v <= hi + 1e-9 * step:
        out.append(round(v, 10))
        v += step
    return out


def num(v, kind=None):
    if kind == "k":
        return "0" if v == 0 else f"{v / 1000:g}K"
    if kind == "pct":
        return f"{v * 100:g}%"
    if abs(v - round(v)) < 1e-9:
        return f"{round(v):d}".replace("-", "−")
    return f"{v:g}".replace("-", "−")


class Plot:
    """One panel: a box in the viewBox, linear scales, light gridlines."""

    def __init__(self, x, y, w, h, xlim, ylim):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.xlim, self.ylim = xlim, ylim
        self.body = []

    def X(self, v):
        a, b = self.xlim
        return self.x + (v - a) / (b - a) * self.w

    def Y(self, v):
        a, b = self.ylim
        return self.y + self.h - (v - a) / (b - a) * self.h

    def grid(self, xt=None, yt=None, xfmt=None, yfmt=None, size=12, xlabels=True, ylabels=True):
        for v in yt or []:
            yy = self.Y(v)
            self.body.append(f'<line class="sm-d-grid" x1="{f(self.x)}" y1="{f(yy)}" x2="{f(self.x + self.w)}" y2="{f(yy)}"/>')
            if ylabels:
                self.body.append(text(self.x - 7, yy + 4, (yfmt or num)(v), "sm-d-label", size, "end"))
        for v in xt or []:
            xx = self.X(v)
            self.body.append(f'<line class="sm-d-grid" x1="{f(xx)}" y1="{f(self.y)}" x2="{f(xx)}" y2="{f(self.y + self.h)}"/>')
            if xlabels:
                self.body.append(text(xx, self.y + self.h + 17, (xfmt or num)(v), "sm-d-label", size))

    def line(self, xs, ys, cls):
        d = " ".join(("M" if i == 0 else "L") + f"{f(self.X(a))},{f(self.Y(b))}" for i, (a, b) in enumerate(zip(xs, ys)))
        self.body.append(f'<path class="{cls}" d="{d}"/>')

    def band(self, xs, lo, hi, cls):
        top = [f"{f(self.X(a))},{f(self.Y(b))}" for a, b in zip(xs, hi)]
        bot = [f"{f(self.X(a))},{f(self.Y(b))}" for a, b in zip(reversed(xs), reversed(lo))]
        self.body.append(f'<path class="{cls}" d="M{" L".join(top + bot)}Z"/>')

    def dots(self, xs, ys, cls, r=3):
        self.body.append(f'<g class="{cls}">' + "".join(
            f'<circle cx="{f(self.X(a))}" cy="{f(self.Y(b))}" r="{r}"/>' for a, b in zip(xs, ys)) + "</g>")

    def specks(self, xs, ys, cls):
        """Many points as one path of zero-length round-capped strokes."""
        d = "".join(f"M{f(self.X(a))} {f(self.Y(b))}h0" for a, b in zip(xs, ys))
        self.body.append(f'<path class="{cls}" d="{d}"/>')
