"""The Next NFL City essay's charts, as inline SVG. Hand-run.

Reads data/results.json (tools/nfl_model.py) and draws in the page's colours
(the `sm-d-*` classes in design.py). Prints the markup between
`<!-- nfl:<name> -->` markers; `--write` puts each block into the essay:

    .venv/bin/python tools/nfl_figures.py --write
"""
import json
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from covid_figures import Plot, f, num, svg, text  # noqa: E402  the same chart helpers

POST = pathlib.Path(__file__).resolve().parent.parent / "content" / "posts" / "the-next-nfl-city"
ESSAY = POST / "index.md"
R = json.loads((POST / "data" / "results.json").read_text(encoding="utf-8"))

SHORT = {"Dallas Cowboys": "Cowboys", "Green Bay Packers": "Packers",
         "New York Giants": "Giants", "New York Jets": "Jets",
         "Los Angeles Rams": "Rams", "Cincinnati Bengals": "Bengals",
         "Las Vegas Raiders": "Raiders", "San Francisco 49ers": "49ers"}


def city(name):
    return name.split(",")[0].split("-")[0].split("/")[0]


def value():
    """Franchise value against the market's income per NFL team, log x."""
    p = Plot(70, 20, 520, 270, (math.log(15), math.log(1200)), (7, 18))
    ticks = [25, 50, 100, 200, 400, 800]
    p.grid([math.log(t) for t in ticks], [8, 10, 12, 14, 16, 18],
           xfmt=lambda v: f"${round(math.exp(v)):d}bn", yfmt=lambda v: f"${num(v)}bn")
    m = R["model"]
    t = R["teams"]
    xs = [math.log(min(r["income_per_nfl_team_bn"] for r in t)),
          math.log(max(r["income_per_nfl_team_bn"] for r in t))]     # the data's span only
    p.line(xs, [math.exp(m["intercept"] + m["slope"] * (x + math.log(1e9))) for x in xs],
           "sm-d-series sm-d-c1")
    t = R["teams"]
    p.dots([math.log(r["income_per_nfl_team_bn"]) for r in t], [r["value_bn"] for r in t],
           "sm-d-obs", 4)
    for r in t:
        if r["team"] in SHORT:
            x, y = p.X(math.log(r["income_per_nfl_team_bn"])), p.Y(r["value_bn"])
            dy = {"Jets": 18, "Giants": -8, "Bengals": 18, "Packers": -9}.get(SHORT[r["team"]], -8)
            anchor = "end" if SHORT[r["team"]] in ("Cowboys", "Giants") else "start"
            dx = -8 if anchor == "end" else 7
            p.body.append(text(x + dx, y + dy, SHORT[r["team"]], "sm-d-label", 12, anchor))
    p.body.append(text(70 + 260, 20 + 270 + 40, "Personal income of the metro, per NFL team (log scale)",
                       "sm-d-label", 12))
    return svg(620, 340, f"Each team's Forbes 2026 value against its metro's personal income "
               f"per NFL team. The fitted line rises gently: twice the income, about "
               f"{m['value_change_when_income_doubles']:.0%} more value. The Cowboys sit far "
               f"above it, and so do the Packers, in by far the smallest market.", p.body)


def overfit():
    """In-sample R² as features are added, against the honest R²."""
    o = R["overfitting"]
    p = Plot(60, 20, 470, 250, (1, len(o)), (-0.3, 0.6))
    p.grid(list(range(1, len(o) + 1)), [-0.2, 0, 0.2, 0.4, 0.6])
    p.body.append(f'<line class="sm-d-zero" x1="{f(p.X(1))}" y1="{f(p.Y(0))}" '
                  f'x2="{f(p.X(len(o)))}" y2="{f(p.Y(0))}"/>')
    ks = [r["k"] for r in o]
    p.line(ks, [r["in_sample_r2"] for r in o], "sm-d-series sm-d-c3")
    p.line(ks, [r["honest_r2"] for r in o], "sm-d-series sm-d-c1")
    last = o[-1]
    p.body.append(f'<g class="sm-d-c3">{text(p.X(len(o)) + 8, p.Y(last["in_sample_r2"]) + 4, "fit to all 32", "sm-d-key", 12, "start")}</g>')
    p.body.append(f'<g class="sm-d-c1">{text(p.X(len(o)) + 8, p.Y(last["honest_r2"]) + 4, "on a team it never saw", "sm-d-key", 12, "start")}</g>')
    p.body.append(text(60 + 235, 20 + 250 + 40, "Features chosen", "sm-d-label", 12))
    p.body.append(text(18, 20 + 125, "R²", "sm-d-label", 12))
    return svg(700, 320, f"Share of the variation in franchise value explained, as more market "
               f"features are chosen. Judged on the 32 teams it was fitted to, it climbs from "
               f"{o[0]['in_sample_r2']:.2f} to {last['in_sample_r2']:.2f}. Judged on each team "
               f"left out in turn, it falls below zero, to {last['honest_r2']:.2f}.", p.body)


def candidates():
    """Income per big-league team, top candidates, against today's NFL markets."""
    c = R["candidates"][:10]
    band = R["nfl_market_income_per_big_league_team_bn"]
    top, row = 30, 26
    h = top + row * len(c) + 40
    p = Plot(170, top, 420, row * len(c), (0, 260), (len(c), 0))
    p.grid([0, 50, 100, 150, 200, 250], [], xfmt=lambda v: f"${num(v)}bn")
    p.body.append(f'<rect class="sm-d-band sm-d-c3" x="{f(p.X(band["min"]))}" y="{top}" '
                  f'width="{f(p.X(band["median"]) - p.X(band["min"]))}" height="{row * len(c)}"/>')
    p.body.append(text((p.X(band["min"]) + p.X(band["median"])) / 2, top - 10,
                       "lower half of today's NFL markets", "sm-d-label", 11))
    for i, r in enumerate(c):
        y = top + row * i + row / 2
        cls = "sm-d-dot-hot" if i == 0 else "sm-d-obs"
        p.body.append(f'<g class="{cls}"><circle cx="{f(p.X(r["income_per_big_league_team_bn"]))}" cy="{f(y)}" r="5"/></g>')
        p.body.append(text(160, y + 4, city(r["name"]), "sm-d-label", 13, "end"))
        p.body.append(text(p.X(r["income_per_big_league_team_bn"]) + 10, y + 4,
                           f"${r['income_per_big_league_team_bn']:.0f}bn", "sm-d-label", 11, "start"))
    p.body.append(text(170 + 210, h - 6, "Personal income per big-league team, with an NFL team added",
                       "sm-d-label", 12))
    names = ", ".join(f"{city(r['name'])} ${r['income_per_big_league_team_bn']:.0f}bn" for r in c)
    return svg(620, h, f"The ten open markets with the most personal income per big-league "
               f"team once an NFL team is added: {names}. The band marks the lower half of "
               f"today's NFL markets, from ${band['min']:.0f}bn to ${band['median']:.0f}bn.",
               p.body)


def leak():
    """Two panels, one scale: value against Forbes's revenue (leaky) and
    against market income (honest)."""
    body = []
    panels = [
        ("Forbes's revenue estimate", [(math.log(a), b) for a, b in R["leak"]["points"]],
         (math.log(560), math.log(1350)), [600, 900, 1200], lambda v: f"${round(math.exp(v)):d}m",
         R["leak"]["revenue_r2"]),
        ("market income", [(math.log(r["income_per_nfl_team_bn"]), r["value_bn"]) for r in R["teams"]],
         (math.log(15), math.log(1200)), [25, 100, 400], lambda v: f"${round(math.exp(v)):d}bn",
         R["model"]["in_sample_r2"]),
    ]
    for i, (title, pts, xlim, ticks, fmt, score) in enumerate(panels):
        p = Plot(60 + i * 310, 46, 240, 200, xlim, (7, 18))
        p.grid([math.log(v) for v in ticks], [8, 12, 16], xfmt=fmt,
               yfmt=lambda v: f"${num(v)}bn", ylabels=(i == 0))
        cls = "sm-d-dot-hot" if i == 0 else "sm-d-obs"
        p.dots([a for a, _ in pts], [b for _, b in pts], cls, 3.5)
        p.body.append(text(60 + i * 310, 18, f"against {title}", "sm-d-label", 12, "start"))
        p.body.append(text(60 + i * 310, 34, f"R² {score:.2f}", "sm-d-label", 12, "start"))
        body += p.body
    return svg(620, 280, f"Two panels. Franchise value plotted against Forbes's own revenue "
               f"estimate lines up tightly, R² {R['leak']['revenue_r2']:.2f}, because Forbes "
               f"values teams largely from revenue. Against the market's income, the honest "
               f"feature, R² is {R['model']['in_sample_r2']:.2f}.", body)


def extrapolate():
    """Each open market's predicted value, one-feature and ten-feature, against
    the range real teams span."""
    e = R["extrapolation"]
    lo, hi = min(r["value_bn"] for r in R["teams"]), max(r["value_bn"] for r in R["teams"])
    p = Plot(140, 30, 440, 110, (4, 18), (0, 2))
    p.grid([4, 6, 8, 10, 12, 14, 16, 18], [], xfmt=lambda v: f"${num(v)}bn")
    p.body.append(f'<rect class="sm-d-band sm-d-c3" x="{f(p.X(lo))}" y="30" width="{f(p.X(hi) - p.X(lo))}" height="110"/>')
    p.body.append(text((p.X(lo) + p.X(hi)) / 2, 22, f"every real team: ${num(lo)}bn to ${num(hi)}bn", "sm-d-label", 11))
    for row, (label, vals) in enumerate((("one feature", e["one_feature"]), ("ten features", e["ten_feature"]))):
        y = 60 + row * 50
        p.body.append(text(130, y + 4, label, "sm-d-label", 13, "end"))
        p.body.append('<g class="sm-d-obs">' + "".join(f'<circle cx="{f(p.X(v))}" cy="{f(y)}" r="3"/>' for v in vals) + "</g>")
    for k, top in enumerate(e["ten_feature_top"][:2]):
        p.body.append(text(p.X(top["ten_feature_bn"]) + (4 if k == 0 else -4), 96, city(top["name"]),
                           "sm-d-label", 11, "start" if k == 0 else "end"))
    a = e["ten_feature_top"][0]
    return svg(600, 170, f"Predicted franchise values for {e['n_open_markets']} open markets. The "
               f"one-feature model keeps them between ${e['one_feature_min_bn']:.0f}bn and "
               f"${e['one_feature_max_bn']:.1f}bn. The ten-feature model scatters them up to "
               f"${e['ten_feature_max_bn']:.1f}bn, for {city(a['name'])}, population "
               f"{a['pop2025']:,}.", p.body)


def college():
    """Share of residents enrolled in college: NFL markets, Austin, college towns."""
    c = R["college"]
    p = Plot(40, 40, 540, 60, (0, 0.28), (0, 1))
    p.grid([0, 0.05, 0.1, 0.15, 0.2, 0.25], [], xfmt=lambda v: f"{round(v * 100):d}%")
    p.body.append(f'<rect class="sm-d-band sm-d-c3" x="{f(p.X(c["nfl_min"]))}" y="40" '
                  f'width="{f(p.X(c["nfl_max"]) - p.X(c["nfl_min"]))}" height="60"/>')
    p.body.append(text((p.X(c["nfl_min"]) + p.X(c["nfl_max"])) / 2, 32, "NFL markets", "sm-d-label", 11))
    p.body.append('<g class="sm-d-obs">' + "".join(f'<circle cx="{f(p.X(v))}" cy="70" r="3"/>' for v in c["nfl"].values()) + "</g>")
    p.body.append(f'<g class="sm-d-dot-hot"><circle cx="{f(p.X(c["austin"]))}" cy="70" r="6"/></g>')
    p.body.append(text(p.X(c["austin"]), 92, "Austin", "sm-d-label", 12))
    for i, (name, v) in enumerate(sorted(c["towns"].items(), key=lambda kv: kv[1])):
        if v < c["nfl_max"]:
            continue
        p.body.append(f'<g class="sm-d-obs"><circle cx="{f(p.X(v))}" cy="70" r="5"/></g>')
        p.body.append(text(p.X(v), 58 if i % 2 else 92, name, "sm-d-label", 11))
    towns = ", ".join(f"{k} {v:.0%}" for k, v in sorted(c["towns"].items(), key=lambda kv: kv[1]) if v >= c["nfl_max"])
    return svg(620, 140, f"Share of residents (age 3 and up) enrolled in college or graduate "
               f"school, 2024. NFL markets run from {c['nfl_min']:.1%} to {c['nfl_max']:.1%}; "
               f"Austin is {c['austin']:.1%}. College towns: {towns}.", p.body)


def shared():
    """The two-team markets: each team's value against what its market predicts."""
    s = R["socal"]["shared_market_teams"]
    order = ["Los Angeles Rams", "Los Angeles Chargers", "New York Giants", "New York Jets"]
    p = Plot(160, 20, 400, 30 * len(order), (7, 14), (0, 1))
    p.grid([8, 10, 12, 14], [], xfmt=lambda v: f"${num(v)}bn")
    for i, team in enumerate(order):
        y = 20 + 30 * i + 15
        v, fit_ = s[team]["value_bn"], s[team]["fitted_bn"]
        p.body.append(f'<line class="sm-d-line" x1="{f(p.X(fit_))}" y1="{f(y)}" x2="{f(p.X(v))}" y2="{f(y)}"/>')
        p.body.append(f'<g class="sm-d-obs"><circle cx="{f(p.X(fit_))}" cy="{f(y)}" r="4"/></g>')
        p.body.append(f'<g class="sm-d-dot-hot"><circle cx="{f(p.X(v))}" cy="{f(y)}" r="5"/></g>')
        p.body.append(text(150, y + 4, team.split(" ", 2)[-1] if "Los" in team or "York" in team else team,
                           "sm-d-label", 13, "end"))
    p.body.append(text(160, 20 + 30 * len(order) + 36, "open: what the market predicts · filled: Forbes 2026",
                       "sm-d-label", 11, "start"))
    desc = "; ".join(f"{k.split(' ', 2)[-1]} ${s[k]['value_bn']}bn against ${s[k]['fitted_bn']:.1f}bn" for k in order)
    return svg(600, 20 + 30 * len(order) + 50, "The four teams that share a market, actual value "
               f"against what their market predicts: {desc}.", p.body)


FIGURES = {"value": value(), "leak": leak(), "overfit": overfit(), "extrapolate": extrapolate(),
           "college": college(), "candidates": candidates(), "shared": shared()}


def main(write):
    if not write:
        for name, markup in FIGURES.items():
            print(f"<!-- nfl:{name} -->\n{markup}\n")
        return
    s = ESSAY.read_text(encoding="utf-8")
    for name, markup in FIGURES.items():
        pattern = re.compile(rf"<!-- nfl:{name} -->\n<svg.*?</svg>", re.S)
        if not pattern.search(s):
            raise SystemExit(f"no <!-- nfl:{name} --> block in the essay")
        s = pattern.sub(lambda _m: f"<!-- nfl:{name} -->\n{markup}", s)
    ESSAY.write_text(s, encoding="utf-8")


if __name__ == "__main__":
    main("--write" in sys.argv)
