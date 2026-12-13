"""The ComicsNet chapters' charts and diagrams, as inline SVG. Hand-run.

They replace 2020 screenshots (matplotlib and paper figures, black on white,
lit up in dark mode). Colours come from the page (the ``sm-d-*`` classes in
design.py), so they follow light and dark with no second file.

Where the numbers come from:

* confusion: the counts printed on the six 2020 confusion matrices
  (fastai's MultiLabelClassificationInterpretation, 2,488 validation covers;
  every matrix sums to 2,488, checked below).
* training: the fastai training tables of the same run, eight epochs and
  three more at a lower learning rate.
* metadata: TRACED from the 2020 density plot (tools/comicsnet_traced.json):
  each curve's pixels located by colour inside the plot panel and mapped
  through the axis limits. The data behind it was not kept.
* resnet: ResNet-34 as published (He et al., 2015): a 7x7 convolution, 16
  residual blocks of two 3x3 convolutions (3, 4, 6, 3 at 64, 128, 256, 512
  channels), a fully connected layer.
* unet: the U-Net as published (Ronneberger et al., 2015), with its sizes.

Prints the markup between ``<!-- comicsnet:<name> -->`` markers;
``--write`` puts each into its chapter:

    .venv/bin/python tools/comicsnet_figures.py --write
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from covid_figures import Plot, f, num, svg, text  # noqa: E402  the same chart helpers

ROOT = pathlib.Path(__file__).resolve().parent.parent
PIECE = ROOT / "content/work/comics-classifier"
TRACED = ROOT / "tools/comicsnet_traced.json"

VALID = 2488
# (label, average precision, [[TN, FP], [FN, TP]]): rows actual no / yes,
# columns predicted no / yes, as fastai printed them.
CONFUSION = [
    ("Lois Lane", 0.09, [[2365, 29], [78, 16]]),
    ("Green Lantern", 0.13, [[2280, 2], [193, 13]]),
    ("Wonder Woman", 0.28, [[2111, 7], [307, 63]]),
    ("Flash", 0.37, [[2186, 10], [199, 93]]),
    ("Batman", 0.41, [[1495, 2], [973, 18]]),
    ("Superman", 0.77, [[1584, 71], [190, 643]]),
]
TRAIN = {
    "train": [0.263187, 0.253285, 0.204526, 0.178141, 0.158253, 0.130053, 0.100582, 0.079564,
              0.071583, 0.067664, 0.067131],
    "valid": [0.176243, 0.240757, 0.326379, 0.177712, 0.152945, 0.139421, 0.125198, 0.132930,
              0.128030, 0.129970, 0.130084],
}
FIRST_STAGE = 8


def confusion():
    for name, _, m in CONFUSION:
        assert sum(map(sum, m)) == VALID, name
    w, cols = 660, 3
    pw, ph = 200, 168
    body = []
    for k, (name, ap, m) in enumerate(CONFUSION):
        x0 = 20 + (k % cols) * (pw + 20)
        y0 = 10 + (k // cols) * (ph + 26)
        (tn, fp), (fn, tp) = m
        body.append(text(x0, y0 + 14, name, None, 14, "start", ' font-weight="600"'))
        body.append(text(x0, y0 + 32, f"found {tp:,} of {tp + fn:,}", "sm-d-key sm-d-c1", 13, "start"))
        cw, chh, gx, gy = 70, 40, x0 + 58, y0 + 58
        body.append(text(gx + cw / 2, gy - 6, "says no", "sm-d-label", 11))
        body.append(text(gx + cw * 1.5, gy - 6, "says yes", "sm-d-label", 11))
        for r, (lab, row) in enumerate((("not on it", (tn, fp)), ("on cover", (fn, tp)))):
            yy = gy + r * chh
            body.append(text(gx - 6, yy + chh / 2 + 4, lab, "sm-d-label", 11, "end"))
            for c, v in enumerate(row):
                hot = r == 1 and c == 1
                body.append(f'<rect class="{"sm-d-hot" if hot else "sm-d-box"}" x="{gx + c * cw}" y="{yy}" width="{cw}" height="{chh}"/>')
                body.append(text(gx + c * cw + cw / 2, yy + chh / 2 + 5, f"{v:,}", "sm-d-on-hot" if hot else None, 14))
        body.append(text(gx + cw, gy + 2 * chh + 18, f"average precision {ap:.2f}", "sm-d-label", 11))
    h = 10 + 2 * (ph + 26)
    label = ("Confusion matrices for six characters over the 2,488 validation covers. "
             + "; ".join(f"{n}: on {m[1][0] + m[1][1]} covers, found {m[1][1]}, "
                         f"named wrongly {m[0][1]} times" for n, _, m in CONFUSION) + ".")
    return svg(w, h, label, body)


def training():
    n = len(TRAIN["train"])
    xs = list(range(1, n + 1))
    p = Plot(60, 22, 500, 230, (0.6, n + 0.4), (0, 0.35))
    p.grid(list(range(1, n + 1)), [0, 0.1, 0.2, 0.3])
    p.body.append(f'<rect class="sm-d-shade" x="{f(p.X(FIRST_STAGE + 0.5))}" y="{p.y}" '
                  f'width="{f(p.X(n + 0.4) - p.X(FIRST_STAGE + 0.5))}" height="{p.h}"/>')
    p.body.append(text(p.X((FIRST_STAGE + 1 + n) / 2), p.y + 16, "lower rate", "sm-d-label", 12))
    p.line(xs, TRAIN["train"], "sm-d-series sm-d-c3")
    p.line(xs, TRAIN["valid"], "sm-d-series sm-d-c1")
    p.dots(xs, TRAIN["train"], "sm-d-dot-soft", 2.6)
    p.dots(xs, TRAIN["valid"], "sm-d-dot-hot", 2.6)
    p.body.append(text(p.X(n) + 10, p.Y(TRAIN["train"][-1]) + 4, "Training", "sm-d-key sm-d-c3", 13, "start"))
    p.body.append(text(p.X(n) + 10, p.Y(TRAIN["valid"][-1]) + 4, "Validation", "sm-d-key sm-d-c1", 13, "start"))
    p.body.append(text(p.X(3) + 8, p.Y(TRAIN["valid"][2]) + 4, f'{TRAIN["valid"][2]:.3f}', "sm-d-key sm-d-c1", 12, "start"))
    p.body.append(text(p.x + p.w / 2, 290, "Epoch", "sm-d-label", 12))
    p.body.append(text(16, p.y + p.h / 2, "Loss", "sm-d-label", 12, extra=f' transform="rotate(-90 16 {f(p.y + p.h / 2)})"'))
    return svg(660, 300, "Training and validation loss by epoch. Training loss falls steadily from 0.263 to "
                         "0.080 over eight epochs; validation loss jumps to 0.326 at epoch 3, then falls to "
                         "0.125 at epoch 7. Three more epochs at a lower learning rate take training loss "
                         "to 0.067 while validation loss stays at 0.128 to 0.130.", p.body)


def metadata():
    d = json.loads(TRACED.read_text())
    p = Plot(70, 20, 500, 250, tuple(d["x_range"]), tuple(d["y_range"]))
    p.grid([-2000, 0, 2000, 4000, 6000, 8000], [0, 0.0005, 0.001, 0.0015, 0.002, 0.0025],
           xfmt=lambda v: f"{v:,.0f}".replace("-", "−"), yfmt=lambda v: f"{v:.4f}")
    p.line(*zip(*d["characters"]), "sm-d-series sm-d-c1")
    p.line(*zip(*d["pencils"]), "sm-d-series sm-d-c2")
    pk = max(d["pencils"], key=lambda t: t[1])
    p.body.append(text(p.X(pk[0]) + 10, p.Y(pk[1]) + 10, "Pencils (artists)", "sm-d-key sm-d-c2", 13, "start"))
    ck = max(d["characters"], key=lambda t: t[1])
    p.body.append(text(p.X(ck[0]) + 30, p.Y(ck[1]) - 8, "Characters", "sm-d-key sm-d-c1", 13, "start"))
    p.body.append(text(p.x + p.w / 2, 310, "Covers per label", "sm-d-label", 12))
    p.body.append(text(16, p.y + p.h / 2, "Density", "sm-d-label", 12, extra=f' transform="rotate(-90 16 {f(p.y + p.h / 2)})"'))
    return svg(640, 320, "Two density curves of how many covers each label has. Pencils (artists) peak "
                         "sharply near 240 covers, with a small bump near 1,000 and nothing past about "
                         "1,400. Characters peak lower and wider near 750 covers, with a long tail past "
                         "5,000.", p.body)


def resnet():
    """A residual block, then the 34 layers with their 16 skips."""
    body = ['<defs><marker id="cn-tip" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
            '<path class="sm-d-tip" d="M0,0 L10,5 L0,10 z"/></marker></defs>']
    # The block.
    y, bh = 70, 40
    boxes = [("x", 30, 40, None), ("3×3 conv", 110, 110, "box"), ("3×3 conv", 270, 110, "box"),
             ("+", 432, 36, "hot"), ("out", 520, 40, None)]
    centres = []
    for lab, x, w, kind in boxes:
        if kind:
            body.append(f'<rect class="sm-d-{"hot" if kind == "hot" else "box"}" x="{x}" y="{y}" width="{w}" height="{bh}" rx="{18 if kind == "hot" else 5}"/>')
        body.append(text(x + w / 2, y + bh / 2 + 5, lab, "sm-d-on-hot" if kind == "hot" else ("sm-d-math" if lab in ("x", "out") else None),
                         18 if lab in ("+", "x") else 14))
        centres.append((x, x + w))
    for (a0, a1), (b0, b1) in zip(centres, centres[1:]):
        body.append(f'<line class="sm-d-line" x1="{a1 + 4}" y1="{y + bh / 2}" x2="{b0 - 4}" y2="{y + bh / 2}" marker-end="url(#cn-tip)"/>')
    body.append(text(250, y + bh / 2 - 8, "ReLU", "sm-d-label", 11))
    body.append(text(486, y + bh / 2 - 8, "ReLU", "sm-d-label", 11))
    sx, ex = 50, 450
    body.append(f'<path class="sm-d-cut" d="M{sx},{y - 4} C{sx},{y - 52} {ex},{y - 52} {ex},{y - 4}" marker-end="url(#cn-tip)"/>')
    body.append(text((sx + ex) / 2, y - 42, "skip connection: the input is added back", "sm-d-key sm-d-c1", 12))
    # The network: 1 + 32 + 1 layers.
    stages = [(3, 64), (4, 128), (6, 256), (3, 512)]
    top, hgt, x = 172, 44, 22
    step = 17
    body.append(f'<rect class="sm-d-box" x="{x}" y="{top}" width="12" height="{hgt}"/>')
    body.append(text(x + 6, top + hgt + 16, "7×7", "sm-d-label", 10))
    x += step + 4
    for blocks, ch in stages:
        x_start = x
        for _ in range(blocks):
            body.append(f'<rect class="sm-d-box" x="{x}" y="{top}" width="12" height="{hgt}"/>')
            body.append(f'<rect class="sm-d-box" x="{x + step}" y="{top}" width="12" height="{hgt}"/>')
            body.append(f'<path class="sm-d-hidden" d="M{x + 2},{top - 2} C{x + 2},{top - 16} {x + step + 10},{top - 16} {x + step + 10},{top - 2}"/>')
            x += 2 * step
        body.append(text((x_start + x - step + 12) / 2, top + hgt + 16, f"{blocks} blocks · {ch}", "sm-d-label", 11))
        x += 6
    body.append(f'<rect class="sm-d-box" x="{x}" y="{top}" width="12" height="{hgt}"/>')
    body.append(text(x + 6, top + hgt + 16, "fc", "sm-d-label", 10))
    body.append(text(330, top + hgt + 40, "34 layers: one 7×7 convolution, 16 blocks of two 3×3 convolutions, one fully connected layer",
                     "sm-d-label", 11))
    return svg(660, 260, "Top: a residual block. The input x passes through two 3 by 3 convolutions, and a skip "
                         "connection adds x back to their output before the last ReLU. Bottom: ResNet-34 as a row "
                         "of 34 layers, a 7 by 7 convolution, then 3, 4, 6 and 3 residual blocks at 64, 128, 256 "
                         "and 512 channels, each block's two layers joined by a dashed skip, then a fully "
                         "connected layer.", body)


def unet():
    """The U-Net of Ronneberger et al. (2015), with its sizes. Each pool
    arrow drops straight down and each up-convolution rises straight up, so
    the columns line up the way the original figure's do."""
    down = [((572, 570, 568), (1, 64, 64)), ((284, 282, 280), (64, 128, 128)),
            ((140, 138, 136), (128, 256, 256)), ((68, 66, 64), (256, 512, 512))]
    bottom = ((32, 30, 28), (512, 1024, 1024))
    up = [((392, 390, 388), (128, 64, 64)), ((200, 198, 196), (256, 128, 128)),
          ((104, 102, 100), (512, 256, 256)), ((56, 54, 52), (1024, 512, 512))]
    gap, row0, pitch = 13, 40, 76
    heights = [50, 44, 38, 32, 26]

    def width(ch):
        return 4 + 20 * (ch / 1024) ** 0.5

    body = ['<defs><marker id="cn-tip2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
            '<path class="sm-d-tip" d="M0,0 L10,5 L0,10 z"/></marker></defs>']

    def column(x, lv, chans):
        y, h = row0 + lv * pitch, heights[lv]
        bars = []
        for i, c in enumerate(chans):
            w = width(c)
            body.append(f'<rect class="sm-d-box" x="{f(x)}" y="{y}" width="{f(w)}" height="{h}"/>')
            body.append(text(x + w / 2, y + h + 11, f"{c:,}", "sm-d-label", 9))
            if bars:
                px = bars[-1][1]
                body.append(f'<line class="sm-d-line" x1="{f(px + 1)}" y1="{y + h / 2}" x2="{f(x - 1)}" y2="{y + h / 2}" marker-end="url(#cn-tip2)"/>')
            bars.append((x, x + w))
            x += w + gap
        return bars

    def vline(x, y1, y2, cls):
        body.append(f'<line class="{cls}" x1="{f(x)}" y1="{f(y1)}" x2="{f(x)}" y2="{f(y2)}" marker-end="url(#cn-tip2)"/>')

    left, x = [], 70
    for lv, (sizes, chans) in enumerate(down):
        bars = column(x, lv, chans)
        body.append(text(bars[0][0] - 6, row0 + lv * pitch + heights[lv] / 2 + 3, f"{sizes[0]}²", "sm-d-label", 9, "end"))
        left.append(bars)
        x = bars[-1][0]
    bot = column(x, 4, bottom[1])
    body.append(text(bot[0][0] - 6, row0 + 4 * pitch + heights[4] / 2 + 3, f"{bottom[0][0]}²", "sm-d-label", 9, "end"))
    for lv in range(4):          # max pool: straight down from the last bar
        bx = left[lv][-1][0] + 3
        vline(bx, row0 + lv * pitch + heights[lv] + 15, row0 + (lv + 1) * pitch - 2, "sm-d-down")
    right = [None] * 4
    x = bot[-1][0]
    prev_top_bars = bot
    for lv in (3, 2, 1, 0):      # up-convolution: straight up into the first bar
        bars = column(x, lv, up[lv][1])
        right[lv] = bars
        ux = bars[0][0] + 3
        vline(ux, row0 + (lv + 1) * pitch - 2, row0 + lv * pitch + heights[lv] + 15, "sm-d-up")
        body.append(text(bars[-1][1] + (28 if lv == 0 else 6), row0 + lv * pitch + heights[lv] / 2 + 3, f"{up[lv][0][-1]}²", "sm-d-label", 9, "start"))
        x = bars[-1][0]
    for lv in range(4):          # copy across
        y = row0 + lv * pitch + heights[lv] / 2
        body.append(f'<line class="sm-d-line" x1="{f(left[lv][-1][1] + 3)}" y1="{f(y)}" x2="{f(right[lv][0][0] - 3)}" y2="{f(y)}" '
                    f'stroke-dasharray="2 3" marker-end="url(#cn-tip2)"/>')
    out = right[0][-1][1]
    y0 = row0 + heights[0] / 2
    body.append(f'<line class="sm-d-line" x1="{f(out + 2)}" y1="{y0}" x2="{f(out + 22)}" y2="{y0}" marker-end="url(#cn-tip2)"/>')
    body.append(text(out + 12, row0 - 8, "output", "sm-d-label", 10, "middle"))
    body.append(text(left[0][0][0], row0 - 8, "input", "sm-d-label", 10, "start"))
    key = [("sm-d-line", "", "3×3 convolution"), ("sm-d-down", "", "2×2 max pool"),
           ("sm-d-up", "", "2×2 up-convolution"), ("sm-d-line", ' stroke-dasharray="2 3"', "copy across")]
    ky = row0 + 4 * pitch + heights[4] + 40
    for i, (cls, extra, lab) in enumerate(key):
        kx = 40 + i * 150
        body.append(f'<line class="{cls}" x1="{kx}" y1="{ky}" x2="{kx + 22}" y2="{ky}"{extra}/>')
        body.append(text(kx + 28, ky + 4, lab, "sm-d-label", 11, "start"))
    width_total = max(out + 70, 640)
    return svg(int(width_total), int(ky + 14), "The U-Net. On the left, the image shrinks from 572 to 28 pixels square through pairs "
               "of 3 by 3 convolutions and 2 by 2 max pools, while the channels grow from 64 to "
               "1,024. On the right, up-convolutions grow it back to 388 pixels square and the "
               "channels fall to 64; at each level the left side's feature maps are copied across "
               "and joined to the right side's. Numbers over each bar are channels; the numbers "
               "beside each row are its width in pixels.", body)


FIGURES = {
    "classification": {"metadata": metadata, "resnet": resnet, "training": training, "confusion": confusion},
    "restoration": {"unet": unet},
}


def main(argv):
    write = "--write" in argv
    for chapter, figs in FIGURES.items():
        path = PIECE / chapter / "index.md"
        s = path.read_text()
        for name, fn in figs.items():
            markup = fn()
            if not write:
                print(f"<!-- comicsnet:{name} -->\n{markup}\n")
                continue
            pattern = re.compile(rf"<!-- comicsnet:{name} -->\n<svg.*?</svg>", re.S)
            if not pattern.search(s):
                raise SystemExit(f"no <!-- comicsnet:{name} --> block in {chapter}")
            s = pattern.sub(lambda _m: f"<!-- comicsnet:{name} -->\n{markup}", s)
        if write:
            path.write_text(s)
            print(f"wrote {len(figs)} figures into {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1:])
