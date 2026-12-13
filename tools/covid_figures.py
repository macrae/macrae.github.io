"""The Inverse Modeling COVID-19 essay's charts, as inline SVG. Hand-run.

They replace the 2020 ggplot screenshots (black on white, lit up in dark
mode). Every number comes from the original analysis, the public repository
macrae/coronavirus, in two steps:

1. ``--extract SRC`` (SRC: a checkout of that repository). Reads the case
   data it used (covid19.csv) and the R session it saved (.RData: the MCMC
   samples and the sensitivity-range runs), re-runs the SEIR fit in Python
   and REFUSES to go on unless it reproduces the published coefficients
   (0.50510, 0.07098, 0.28953), the published sensitivity correlations
   (0.85, 0.98, 0.759) and the published MCMC correlations (0.317, -0.962,
   -0.33). Writes tools/covid_session.json. Needs numpy, scipy and rdata
   (not the site's venv):

       python -m venv /tmp/cv && /tmp/cv/bin/pip install numpy scipy rdata
       /tmp/cv/bin/python tools/covid_figures.py --extract ~/coronavirus

2. Drawing, stdlib only, from that file. Prints the markup between
   ``<!-- covid:<name> -->`` markers; ``--write`` puts each into the essay:

       .venv/bin/python tools/covid_figures.py --write

Colours come from the page (the ``sm-d-*`` classes in design.py), so the
charts follow light and dark with no second file.
"""
import json
import math
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ESSAY = ROOT / "content/posts/inverse-modeling-covid-19/index.md"
DATA = ROOT / "tools/covid_session.json"

START = (120000, 3000, 500, 0)          # S_0, E_0, I_0, R_0 in the R code
GUESS = (1.0, 0.2, 0.5)                 # beta, gamma, delta it started from
PUBLISHED = (0.50510, 0.07098, 0.28953)


# --------------------------------------------------------------- extract --

def extract(src):
    import csv
    import datetime as dt
    import numpy as np
    from scipy.integrate import odeint
    from scipy.optimize import least_squares

    src = pathlib.Path(src).expanduser()

    # The data, as fme_covid19.R builds it: active cases (confirmed minus
    # recovered minus deaths) by country and day, before 25 March 2020.
    sums = {}
    with open(src / "covid19.csv", newline="") as fh:
        for r in csv.DictReader(fh):
            c = r["Country/Region"]
            if c not in ("China", "Italy", "US"):
                continue
            d = dt.datetime.strptime(r["date"], "%m/%d/%y").date()
            if d >= dt.date(2020, 3, 25):
                continue
            v = sums.setdefault((c, d), [0.0, 0.0, 0.0])
            for i, k in enumerate(("confirmed", "recovered", "deaths")):
                v[i] += float(r[k] or 0)
    dates = sorted({d for (_, d) in sums})
    countries = {c: [round(sums[(c, d)][0] - sums[(c, d)][1] - sums[(c, d)][2]) for d in dates]
                 for c in ("China", "Italy", "US")}
    obs = np.array(countries["China"], float)
    t = np.arange(len(obs))
    sd = float(np.std(obs, ddof=1))     # modCost(err = "sd"): one weight for every point

    n = sum(START)
    y0 = np.array(START) / n

    def seir(p, times=t):
        b, g, d = p
        f = lambda y, _: [-b * y[0] * y[2], b * y[0] * y[2] - d * y[1], d * y[1] - g * y[2], g * y[2]]
        return odeint(f, y0, times, rtol=1e-10, atol=1e-12)

    def infected(p):
        return seir(p)[:, 2] * n

    # modFit on log parameters (SEIRcost2), from the guess.
    fit = least_squares(lambda lp: (infected(np.exp(lp)) - obs) / sd, np.log(GUESS),
                        xtol=1e-14, ftol=1e-14, gtol=1e-14)
    best = np.exp(fit.x)
    if not np.allclose(np.round(best, 5), PUBLISHED):
        raise SystemExit(f"the fit does not reproduce the published coefficients: {best}")

    # sensFun(SEIRcost, pars): relative sensitivity of the infected count,
    # (dy/dp)(p/y), at the parameters it was called with: the GUESS.
    def sens(p):
        p = np.array(p, float)
        y = infected(p)
        cols = []
        for j in range(3):
            q = p.copy()
            h = p[j] * 1e-6
            q[j] += h
            cols.append((infected(q) - y) / h * p[j] / y)
        return np.array(cols).T
    s = sens(GUESS)
    c = np.corrcoef(s.T)
    if not np.allclose([round(c[0, 1], 2), round(c[0, 2], 2), round(c[1, 2], 3)], [0.85, 0.98, 0.759]):
        raise SystemExit(f"the sensitivities do not reproduce the published correlations: {c}")

    # The saved session: MCMC samples and the sensRange runs.
    mcmc, runs = _session(src / ".RData")
    c = np.corrcoef(mcmc.T)
    if not np.allclose([round(c[0, 1], 3), round(c[0, 2], 3), round(c[1, 2], 2)], [0.317, -0.962, -0.33]):
        raise SystemExit(f"the saved MCMC is not the published one: {c}")
    if not np.allclose(mcmc[0], best, rtol=1e-4):
        raise SystemExit("the saved MCMC does not start at the fit")
    # One saved run, recomputed, must match what R wrote.
    p0 = [runs["beta"][0], runs["gamma"][0], runs["delta"][0]]
    again = seir(p0)
    if not np.allclose(again[:, 0], [runs[f"S{i}"][0] for i in t], atol=1e-6):
        raise SystemExit("the saved sensitivity-range runs do not match the model")

    bands = {}
    for k in "SEIR":
        m = np.array([runs[f"{k}{i}"] for i in t])      # time x run
        bands[k] = {"mean": m.mean(1), "q05": np.quantile(m, 0.05, axis=1),
                    "q95": np.quantile(m, 0.95, axis=1)}

    uniq, count = np.unique(mcmc, axis=0, return_counts=True)
    out = {
        "source": "github.com/macrae/coronavirus (fme_covid19.R, covid19.csv, .RData)",
        "dates": [d.isoformat() for d in dates],
        "active": countries,
        "sd": sd,
        "guess": GUESS,
        "fit": [float(v) for v in best],
        "initial_curve": infected(GUESS).round(1).tolist(),
        "fitted_curve": infected(best).round(1).tolist(),
        "sensitivity": {k: s[:, j].round(5).tolist() for j, k in enumerate(("beta", "gamma", "delta"))},
        "mcmc_samples": len(mcmc),
        "mcmc_accepted": int(len(uniq) - 1),
        "mcmc": {k: mcmc[:, j].round(6).tolist() for j, k in enumerate(("beta", "gamma", "delta"))},
        "bands": {k: {q: v.round(5).tolist() for q, v in b.items()} for k, b in bands.items()},
    }
    DATA.write_text(json.dumps(out, separators=(",", ":")) + "\n")
    print(f"wrote {DATA.relative_to(ROOT)}: fit {np.round(best, 5)}, R0 {best[0] / best[1]:.2f}, "
          f"{len(mcmc)} MCMC samples ({len(uniq)} distinct)")


def _session(path):
    """MCMC$pars (5000 x 3) and the sensRange data frame from the saved R
    workspace. Reads the top-level objects in order and stops at the first
    one rdata cannot parse (a byte-compiled function after the ones needed)."""
    import gzip
    import numpy as np
    from rdata.parser import _parser
    from rdata.parser._parser import DEFAULT_ALTREP_MAP, RObjectType as T
    from rdata.parser._xdr import ParserXDR

    # rdata turns a byte-code constant's type into an enum before checking
    # it, and fails on a value the enum lacks; R reads such a constant as an
    # ordinary item. Let an unknown value through as a plain int.
    known = {m.value for m in T}

    class Lenient:
        def __new__(cls, v):
            return T(v) if v in known else v
    for m in T:
        setattr(Lenient, m.name, m)
    _parser.RObjectType = Lenient

    b = gzip.decompress(path.read_bytes())
    p = ParserXDR(memoryview(b[7:]), expand_altrep=True, altrep_constructor_dict=DEFAULT_ALTREP_MAP)
    p.parse_int(), p.parse_int(), p.parse_int()
    p.parse_string(p.parse_int())
    refs, got = [None], {}
    while len(got) < 2:
        p.parse_int()
        tag = p.parse_R_object(refs)
        name = tag.value.value.decode() if tag.info.type == T.SYM else None
        val = p.parse_R_object(refs)
        if name in ("MCMC", "sR"):
            got[name] = val

    def attrs(x):
        d, a = {}, x.attributes
        while a is not None and a.info.type == T.LIST:
            tag = a.tag
            d[tag.value.value.decode() if tag.info.type == T.SYM else None] = a.value[0]
            a = a.value[1]
        return d

    mcmc = np.asarray(got["MCMC"].value[0].value).reshape((-1, 3), order="F")
    sr = got["sR"]
    names = [s.value.decode() for s in attrs(sr)["names"].value]
    runs = {k: np.asarray(v.value) for k, v in zip(names, sr.value)}
    return mcmc, runs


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


def kde(xs, lo, hi, n=128):
    """R's density() with bw.nrd0, as ggplot draws it over the data's range."""
    m = len(xs)
    mean = sum(xs) / m
    sd = math.sqrt(sum((v - mean) ** 2 for v in xs) / (m - 1))
    s = sorted(xs)

    def q(p):
        h = (m - 1) * p
        i = int(h)
        return s[i] + (h - i) * (s[min(i + 1, m - 1)] - s[i])
    iqr = q(0.75) - q(0.25)
    bw = 0.9 * min(sd, iqr / 1.34) * m ** -0.2
    grid = [lo + (hi - lo) * i / (n - 1) for i in range(n)]
    k = 1 / (m * bw * math.sqrt(2 * math.pi))
    return grid, [k * sum(math.exp(-0.5 * ((g - v) / bw) ** 2) for v in xs) for g in grid]


def corr(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sab = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    return sab / math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))


GREEK = {"beta": "β", "gamma": "γ", "delta": "δ"}
DAYS = "Days since 22 January 2020"


def flow():
    """S -> E -> I -> R, with the SEIRS way back dashed."""
    w, h = 640, 172
    bw, bh, gap, y = 118, 54, 56, 104
    x0 = (w - 4 * bw - 3 * gap) / 2
    names = ("Susceptible", "Exposed", "Infectious", "Recovered")
    rates = ("β", "δ", "γ")
    body = ['<defs><marker id="cv-tip" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
            '<path class="sm-d-tip" d="M0,0 L10,5 L0,10 z"/></marker></defs>']
    for i, nm in enumerate(names):
        x = x0 + i * (bw + gap)
        hot = nm == "Infectious"
        body.append(f'<rect class="{"sm-d-hot" if hot else "sm-d-box"}" x="{f(x)}" y="{y}" width="{bw}" height="{bh}" rx="6"/>')
        body.append(text(x + bw / 2, y + bh / 2 + 5, nm, "sm-d-on-hot" if hot else None, 15))
        if i < 3:
            a, b = x + bw + 4, x + bw + gap - 4
            body.append(f'<line class="sm-d-line" x1="{f(a)}" y1="{y + bh / 2}" x2="{f(b)}" y2="{y + bh / 2}" marker-end="url(#cv-tip)"/>')
            body.append(text((a + b) / 2, y + bh / 2 - 10, rates[i], "sm-d-math", 19))
    sx, rx = x0 + bw / 2, x0 + 3 * (bw + gap) + bw / 2
    body.append(f'<path class="sm-d-hidden" d="M{f(rx)},{y - 4} C{f(rx)},{y - 66} {f(sx)},{y - 66} {f(sx)},{y - 8}" marker-end="url(#cv-tip)"/>')
    body.append(text(w / 2, y - 60, "ξ", "sm-d-math", 19))
    body.append(text(w / 2, y - 30, "SEIRS only: immunity wears off", "sm-d-label", 12))
    return svg(w, h, "The SEIR model as a flow: Susceptible to Exposed at rate beta, Exposed to "
                     "Infectious at rate delta, Infectious to Recovered at rate gamma. A dashed arrow "
                     "back from Recovered to Susceptible, at rate xi, is the SEIRS variant.", body)


def countries(d):
    import datetime as dt
    dates = [dt.date.fromisoformat(s) for s in d["dates"]]
    day0 = dates[0]
    xs = [(x - day0).days for x in dates]
    w, h = 640, 340
    p = Plot(64, 20, 500, 270, (0, xs[-1]), (0, 60000))
    ticks = [dt.date(2020, 2, 1), dt.date(2020, 2, 15), dt.date(2020, 3, 1), dt.date(2020, 3, 15)]
    p.grid([(t - day0).days for t in ticks], [0, 20000, 40000, 60000],
           xfmt=lambda v: (day0 + dt.timedelta(days=v)).strftime("%-d %b"), yfmt=lambda v: num(v, "k"))
    cls = {"China": "sm-d-c1", "Italy": "sm-d-c2", "US": "sm-d-c3"}
    for c in ("US", "Italy", "China"):
        p.line(xs, d["active"][c], f"sm-d-series {cls[c]}")
    ends = {"China": d["active"]["China"][-1], "Italy": d["active"]["Italy"][-1], "US": d["active"]["US"][-1]}
    # Italy and the US end close together; keep their labels apart.
    ly = {"China": p.Y(ends["China"]), "Italy": p.Y(ends["Italy"]) - 4, "US": p.Y(ends["US"]) + 12}
    for c in ("China", "Italy", "US"):
        p.body.append(text(p.X(xs[-1]) + 8, ly[c] + 4, c, f"sm-d-key {cls[c]}", 13, "start"))
    peak = max(range(len(xs)), key=lambda i: d["active"]["China"][i])
    p.body.append(text(p.X(xs[peak]), p.Y(d["active"]["China"][peak]) - 9,
                       f'{d["active"]["China"][peak]:,} on {dates[peak].strftime("%-d %b")}', "sm-d-label", 12))
    return svg(w, h, "Active COVID-19 cases from 22 January to 24 March 2020. China rises to a peak "
                     "of about 58,000 in mid-February and falls to about 5,000; Italy and the United "
                     "States start late and climb steeply, each past 50,000 by 24 March.", p.body)


def china(d):
    obs = d["active"]["China"]
    t = list(range(len(obs)))
    p = Plot(64, 20, 540, 260, (0, 62), (0, 60000))
    p.grid([0, 10, 20, 30, 40, 50, 60], [0, 20000, 40000, 60000], yfmt=lambda v: num(v, "k"))
    p.dots(t, obs, "sm-d-obs")
    p.body.append(text(p.x + p.w / 2, 318, DAYS, "sm-d-label", 12))
    return svg(640, 326, "Active cases in China by day, 63 points, rising from 503 on 22 January to "
                         "a peak of 58,108 on day 26, then falling to 5,030 by 24 March.", p.body)


def fitted(d):
    obs = d["active"]["China"]
    t = list(range(len(obs)))
    p = Plot(64, 20, 500, 260, (0, 62), (0, 60000))
    p.grid([0, 10, 20, 30, 40, 50, 60], [0, 20000, 40000, 60000], yfmt=lambda v: num(v, "k"))
    p.line(t, d["initial_curve"], "sm-d-series sm-d-c3 sm-d-dash")
    p.line(t, d["fitted_curve"], "sm-d-series sm-d-c1")
    p.dots(t, obs, "sm-d-obs")
    b, g, dl = d["guess"]
    i_peak = max(t, key=lambda i: d["initial_curve"][i])
    p.body.append(text(p.X(i_peak) - 8, p.Y(d["initial_curve"][i_peak]) - 8, "Starting guess", "sm-d-key sm-d-c3", 13, "end"))
    p.body.append(text(p.X(62) + 8, p.Y(d["fitted_curve"][-1]) + 4, "Fitted", "sm-d-key sm-d-c1", 13, "start"))
    p.body.append(text(p.X(62) + 8, p.Y(obs[-1]) + 20, "Reported", "sm-d-label", 13, "start"))
    p.body.append(text(p.x + p.w / 2, 318, DAYS, "sm-d-label", 12))
    return svg(640, 326, "Active cases in China as points, the SEIR curve from the starting guess "
                         "(peaking near 41,000 on day 14, far too early) and the fitted curve, which "
                         "follows the points: a little low at the peak, a little high in the tail.", p.body)


def force(d):
    beta = d["fit"][0]
    tp = [round(0.05 * k, 2) for k in range(1, 21)]
    cr = [beta / x for x in tp]
    p = Plot(64, 20, 540, 250, (0, 1), (0, 11))
    p.grid([0, 0.25, 0.5, 0.75, 1], [0, 2.5, 5, 7.5, 10], xfmt=lambda v: num(v, "pct"))
    p.band([0.05, 0.10], [0, 0], [11, 11], "sm-d-shade")
    curve = [0.045 + i * 0.005 for i in range(192)]
    p.line(curve, [beta / x for x in curve], "sm-d-series sm-d-c3 sm-d-thin")
    p.dots(tp, cr, "sm-d-obs")
    for x in (0.05, 0.10):
        p.dots([x], [beta / x], "sm-d-dot-hot", 3.6)
        p.body.append(text(p.X(x) + 9, p.Y(beta / x) + 4, f"{beta / x:.1f} contacts a day at {x * 100:g}%",
                           "sm-d-key sm-d-c1", 13, "start"))
    p.body.append(text(p.x + p.w / 2, 308, "Chance of passing the virus on, per contact", "sm-d-label", 12))
    p.body.append(text(18, p.y + p.h / 2, "Contacts a day", "sm-d-label", 12, extra=f' transform="rotate(-90 18 {f(p.y + p.h / 2)})"'))
    return svg(640, 318, f"Contacts a day against the chance of transmission per contact, for the "
                         f"fitted beta of {beta:.3f}: their product is fixed, so the curve is a "
                         f"hyperbola. At 5% it takes {beta / 0.05:.1f} contacts a day; at 10%, {beta / 0.10:.1f}.", p.body)


def sensitivity(d):
    s = d["sensitivity"]
    t = list(range(len(s["beta"])))
    p = Plot(64, 20, 500, 270, (0, 62), (-7, 2))
    p.grid([0, 10, 20, 30, 40, 50, 60], [-6, -4, -2, 0, 2])
    p.body.append(f'<line class="sm-d-zero" x1="{p.x}" y1="{f(p.Y(0))}" x2="{p.x + p.w}" y2="{f(p.Y(0))}"/>')
    cls = {"beta": "sm-d-c1", "delta": "sm-d-c2", "gamma": "sm-d-c3"}
    for k in ("gamma", "delta", "beta"):
        p.line(t, s[k], f"sm-d-series {cls[k]}")
    for k in ("beta", "delta", "gamma"):
        p.body.append(text(p.X(62) + 8, p.Y(s[k][-1]) + 5, f"{GREEK[k]} {num(round(s[k][-1], 1))}",
                           f"sm-d-key {cls[k]} sm-d-math", 15, "start"))
    p.body.append(text(p.x + p.w / 2, 328, DAYS, "sm-d-label", 12))
    return svg(640, 336, "Relative sensitivity of the infected count to each parameter over 62 days, "
                         "at the starting guess. Delta leads for the first days, beta overtakes and "
                         "peaks near 1.7 on day 9; after the peak all three turn negative, and by day "
                         "62 gamma is the largest at -6.3, beta -3.7, delta -1.7.", p.body)


def pairs(cols, names, label, fmt, points=None, w=640):
    """A ggpairs-style matrix: density on the diagonal, points below,
    correlation above. Densities, correlations and scales come from `cols`;
    the points drawn from `points` when given."""
    points = points or cols
    n = len(names)
    m, gap, top = 48, 10, 26
    cell = (w - m - 8 - gap * (n - 1)) / n
    body = []
    lims = {}
    for k in names:
        lo, hi = min(cols[k]), max(cols[k])
        pad = (hi - lo) * 0.04
        lims[k] = (lo - pad, hi + pad)
    for i, ky in enumerate(names):
        for j, kx in enumerate(names):
            x, y = m + j * (cell + gap), top + i * (cell + gap)
            body.append(f'<rect class="sm-d-panel" x="{f(x)}" y="{f(y)}" width="{f(cell)}" height="{f(cell)}"/>')
            if i == 0:
                body.append(text(x + cell / 2, 16, GREEK[kx], "sm-d-math", 17))
            if j == n - 1:
                body.append(text(x + cell + 14, y + cell / 2 + 6, GREEK[ky], "sm-d-math", 17))
            if i == j:
                g, dens = kde(cols[kx], *lims[kx])
                p = Plot(x, y + 6, cell, cell - 6, lims[kx], (0, max(dens) * 1.05))
                p.line(g, dens, "sm-d-series sm-d-c1")
            elif i > j:
                p = Plot(x, y, cell, cell, lims[kx], lims[ky])
                p.specks(points[kx], points[ky], "sm-d-speck")
            else:
                r = corr(cols[kx], cols[ky])
                body.append(text(x + cell / 2, y + cell / 2 - 2, num(round(r, 3)), "sm-d-big", 24))
                body.append(text(x + cell / 2, y + cell / 2 + 20, "correlation", "sm-d-label", 11))
                continue
            body.extend(p.body)
            if i == n - 1:
                for v in fmt[kx]:
                    body.append(text(p.X(v), y + cell + 15, num(v), "sm-d-label", 11))
            if j == 0 and i > 0:
                for v in fmt[ky]:
                    body.append(text(x - 6, p.Y(v) + 4, num(v), "sm-d-label", 11, "end"))
    h = top + n * cell + (n - 1) * gap + 24
    return svg(w, int(h), label, body)


def sens_pairs(d):
    s = d["sensitivity"]
    return pairs(s, ("beta", "gamma", "delta"),
                 "The three sensitivity curves plotted against each other over the 63 days. All "
                 "three move together: correlations 0.85 for beta and gamma, 0.98 for beta and "
                 "delta, 0.759 for gamma and delta.",
                 {"beta": [-2, 0], "gamma": [-6, -3, 0], "delta": [-1, 0, 1]})


def mcmc(d):
    s = d["mcmc"]
    # Points drawn once each: a rejected step repeats the last sample.
    seen, xs = set(), {k: [] for k in s}
    for row in zip(s["beta"], s["gamma"], s["delta"]):
        if row in seen:
            continue
        seen.add(row)
        for k, v in zip(("beta", "gamma", "delta"), row):
            xs[k].append(v)
    return pairs(s, ("beta", "gamma", "delta"),
                 f"The {d['mcmc_samples']:,} MCMC samples of beta, gamma and delta: each "
                 "parameter's distribution on the diagonal, pairs of parameters below, "
                 "correlations above: 0.317 for beta and gamma, -0.962 for beta and delta, "
                 "-0.33 for gamma and delta.",
                 {"beta": [0.4, 0.5, 0.6], "gamma": [0.069, 0.071, 0.073], "delta": [0.2, 0.3, 0.4]},
                 points=xs)


def final(d):
    b = d["bands"]
    t = list(range(len(b["S"]["mean"])))
    p = Plot(64, 20, 500, 270, (0, 62), (0, 1))
    p.grid([0, 10, 20, 30, 40, 50, 60], [0, 0.25, 0.5, 0.75, 1], yfmt=lambda v: num(v, "pct"))
    # Exposed is the message (the least certain), so it takes the accent.
    cls = {"S": "sm-d-c3", "E": "sm-d-c1", "I": "sm-d-c2", "R": "sm-d-c3"}
    for k in "SRIE":
        p.band(t, b[k]["q05"], b[k]["q95"], f"sm-d-band {cls[k]}")
        p.line(t, b[k]["mean"], f"sm-d-series {cls[k]}")
    m = {k: b[k]["mean"] for k in b}
    p.body.append(text(p.X(15) + 6, p.Y(m["S"][13]) + 4, "Susceptible", "sm-d-key sm-d-c3", 13, "start"))
    p.body.append(text(p.X(62) + 8, p.Y(m["R"][-1]) + 4, "Recovered", "sm-d-key sm-d-c3", 13, "start"))
    p.body.append(text(p.X(62) + 8, p.Y(m["I"][-1]) + 4, "Infectious", "sm-d-key sm-d-c2", 13, "start"))
    p.body.append(text(p.X(24) + 4, p.Y(b["E"]["q95"][24]) - 7, "Exposed", "sm-d-key sm-d-c1", 13, "start"))
    p.body.append(text(p.x + p.w / 2, 328, DAYS, "sm-d-label", 12))
    p.body.append(text(18, p.y + p.h / 2, "Share of the population", "sm-d-label", 12,
                       extra=f' transform="rotate(-90 18 {f(p.y + p.h / 2)})"'))
    return svg(660, 336, "The fitted SEIR model for China: the share of the modelled population "
                         "susceptible, exposed, infectious and recovered by day, each a line with its "
                         "90% band from 100 parameter sets drawn from the MCMC samples. Susceptible "
                         "falls from 97% to near zero by day 40, recovered rises to about 94%, "
                         "infectious peaks near 45% around day 26, and exposed, the widest band, "
                         "peaks near 18% around day 19.", p.body)


FIGURES = {
    "flow": lambda d: flow(),
    "countries": countries,
    "china": china,
    "fitted": fitted,
    "force": force,
    "sensitivity": sensitivity,
    "sensitivity-pairs": sens_pairs,
    "mcmc": mcmc,
    "final": final,
}


def main(argv):
    if argv[:1] == ["--extract"]:
        extract(argv[1])
        return
    d = json.loads(DATA.read_text())
    write = "--write" in argv
    if not write:
        for name, fn in FIGURES.items():
            print(f"<!-- covid:{name} -->\n{fn(d)}\n")
        return
    s = ESSAY.read_text()
    for name, fn in FIGURES.items():
        markup = fn(d)
        pattern = re.compile(rf"<!-- covid:{name} -->\n<svg.*?</svg>", re.S)
        if not pattern.search(s):
            raise SystemExit(f"no <!-- covid:{name} --> block in the essay")
        s = pattern.sub(lambda _m: f"<!-- covid:{name} -->\n{markup}", s)
    ESSAY.write_text(s)
    print(f"wrote {len(FIGURES)} figures into {ESSAY.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1:])
