"""The Next NFL City: the model. Hand-run, standard library only.

Reads the essay's data/metros.csv and data/teams.csv (tools/nfl_data.py
writes them) and writes data/results.json, which the figures and the prose
are checked against:

    .venv/bin/python tools/nfl_model.py

The traps of a 32-row dataset, each measured here rather than asserted:
  * a leaky feature (Forbes's own revenue estimate) that fits too well;
  * one outlier (the Cowboys) moving the slope;
  * choosing features on the same 32 rows they are judged on;
  * a many-feature model extrapolating to cities unlike any team's;
  * the question itself: value is not the same as whether a market can carry
    a team, so candidates are also held to the markets that do.
"""
import csv
import json
import math
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "content" / "posts" / "the-next-nfl-city" / "data"
HOME_TERRITORY_MILES = 75
Z95 = 1.96


# ------------------------------------------------------------ least squares

def solve(a, b):
    """Gaussian elimination with partial pivoting; a is n x n."""
    n = len(a)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        if abs(m[c][c]) < 1e-12:
            raise ValueError("singular")
        for r in range(n):
            if r != c:
                k = m[r][c] / m[c][c]
                m[r] = [x - k * y for x, y in zip(m[r], m[c])]
    return [m[i][n] / m[i][i] for i in range(n)]


def fit(rows, y):
    """OLS with an intercept. rows: list of feature lists."""
    x = [[1.0] + r for r in rows]
    k = len(x[0])
    xtx = [[sum(xi[i] * xi[j] for xi in x) for j in range(k)] for i in range(k)]
    xty = [sum(xi[i] * yi for xi, yi in zip(x, y)) for i in range(k)]
    return solve(xtx, xty)


def predict(beta, r):
    return beta[0] + sum(b * v for b, v in zip(beta[1:], r))


def r2(y, yhat):
    mean = sum(y) / len(y)
    return 1 - sum((a - b) ** 2 for a, b in zip(y, yhat)) / sum((a - mean) ** 2 for a in y)


def loo(rows, y):
    """Leave-one-out predictions."""
    out = []
    for i in range(len(y)):
        beta = fit(rows[:i] + rows[i + 1:], y[:i] + y[i + 1:])
        out.append(predict(beta, rows[i]))
    return out


def rmse(y, yhat):
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(y, yhat)) / len(y))


# ------------------------------------------------------------ the data

def load():
    metros = {r["cbsa"]: r for r in csv.DictReader(open(DATA / "metros.csv", encoding="utf-8"))}
    teams = list(csv.DictReader(open(DATA / "teams.csv", encoding="utf-8")))
    return metros, teams


def income_per_nfl_team(m, add=0):
    return float(m["personal_income_2025"]) / (int(m["nfl_teams"]) + add)


def income_per_big_league_team(m, add=0):
    return float(m["personal_income_2025"]) / (int(m["nfl_teams"]) + int(m["other_big_league_teams"]) + add)


def feature_pool(m, add=0):
    """Every market measure the overfitting demonstration may choose from:
    a wide, hopeful list, the kind a small dataset should not be given."""
    inc, pop = float(m["personal_income_2025"]), float(m["pop2025"])
    hh, rich = float(m["households_2024"]), float(m["households_200k_2024"])
    nfl = int(m["nfl_teams"]) + add
    oth = int(m["other_big_league_teams"])
    return {
        "log income per NFL team": math.log(inc / nfl),
        "log income per big-league team": math.log(inc / (nfl + oth)),
        "log population per NFL team": math.log(pop / nfl),
        "log income per person": math.log(inc / pop),
        "log GDP per NFL team": math.log(float(m["gdp_2025"]) / nfl),
        "share of households over $200k": rich / hh,
        "log median household income": math.log(float(m["median_household_income_2024"])),
        "population growth 2020-2025": float(m["growth_2020_2025"]),
        "other big-league teams": oth,
        "log population": math.log(pop),
        "log personal income": math.log(inc),
        "persons per household": pop / hh,
        "latitude": float(m["lat"]),
        "longitude": float(m["lon"]),
    }


# ------------------------------------------------------------ the analysis

def forward_select(names, table, y, k):
    """Greedy forward selection by in-sample R², k features."""
    chosen = []
    for _ in range(k):
        best = None
        for n in names:
            if n in chosen:
                continue
            rows = [[r[c] for c in chosen + [n]] for r in table]
            try:
                beta = fit(rows, y)
            except ValueError:
                continue      # collinear with what is already chosen
            score = r2(y, [predict(beta, r) for r in rows])
            if best is None or score > best[0]:
                best = (score, n)
        chosen.append(best[1])
    return chosen


def overfitting(table, y, kmax=10):
    """In-sample R² when k features are chosen on all 32 teams, against the
    honest R²: the features chosen again inside every leave-one-out fold."""
    names = list(table[0].keys())
    out = []
    for k in range(1, kmax + 1):
        chosen = forward_select(names, table, y, k)
        rows = [[r[c] for c in chosen] for r in table]
        insample = r2(y, [predict(fit(rows, y), r) for r in rows])
        honest = []
        for i in range(len(y)):
            rest, ry = table[:i] + table[i + 1:], y[:i] + y[i + 1:]
            sel = forward_select(names, rest, ry, k)
            beta = fit([[r[c] for c in sel] for r in rest], ry)
            honest.append(predict(beta, [table[i][c] for c in sel]))
        out.append({"k": k, "chosen": chosen, "in_sample_r2": round(insample, 4),
                    "honest_r2": round(r2(y, honest), 4)})
    return out


def share(m, key):
    return float(m[key[0]]) / float(m[key[1]])


def college_share(m):
    return float(m["college_students_2024"]) / float(m["enrollment_universe_2024"])


def income_growth(m):
    return float(m["personal_income_2025"]) / float(m["personal_income_2020"]) - 1 \
        if m["personal_income_2020"] else None


def per_team(m, *, mls=False, others=True, add=1):
    n = int(m["nfl_teams"]) + add + (int(m["other_big_league_teams"]) if others else 0) \
        + (int(m["mls_teams"]) if mls else 0)
    return float(m["personal_income_2025"]) / n


def ranks(values):
    order = sorted(values, key=lambda k: -values[k])
    return {k: order.index(k) + 1 for k in values}


def main():
    metros, teams = load()
    y = [math.log(float(t["forbes_value_2026_bn"])) for t in teams]
    markets = [metros[t["cbsa"]] for t in teams]

    # The model, chosen in advance: one feature, the market's income per NFL
    # team. Compared with no feature at all, by leave-one-out error.
    x = [[math.log(income_per_nfl_team(m))] for m in markets]
    beta = fit(x, y)
    mean_only = [sum(y[:i] + y[i + 1:]) / (len(y) - 1) for i in range(len(y))]
    held = loo(x, y)
    sigma = rmse(y, held)
    span = (min(r[0] for r in x), max(r[0] for r in x))

    table = [feature_pool(m) for m in markets]
    over = overfitting(table, y)

    # Candidates: a metro with no team, outside every home territory.
    floor = sorted(income_per_big_league_team(m) for m in metros.values() if int(m["nfl_teams"]))
    candidates = []
    for m in metros.values():
        if int(m["nfl_teams"]) or float(m["miles_to_nearest_nfl_stadium"]) <= HOME_TERRITORY_MILES:
            continue
        xv = math.log(income_per_nfl_team(m, add=1))
        if not span[0] <= xv <= span[1]:
            continue          # no prediction outside what the teams span
        mid = predict(beta, [xv])
        candidates.append({
            "cbsa": m["cbsa"], "name": m["name"], "pop2025": int(m["pop2025"]),
            "growth_2020_2025": float(m["growth_2020_2025"]),
            "personal_income_bn": round(float(m["personal_income_2025"]) / 1e9, 1),
            "income_per_big_league_team_bn": round(income_per_big_league_team(m, add=1) / 1e9, 1),
            "other_big_league_teams": int(m["other_big_league_teams"]),
            "nearest_nfl_team": m["nearest_nfl_team"],
            "miles_to_nearest_nfl_stadium": float(m["miles_to_nearest_nfl_stadium"]),
            "predicted_value_bn": round(math.exp(mid), 2),
            "predicted_low_bn": round(math.exp(mid - Z95 * sigma), 2),
            "predicted_high_bn": round(math.exp(mid + Z95 * sigma), 2),
        })
    candidates.sort(key=lambda c: -c["income_per_big_league_team_bn"])
    for c in candidates:
        m = metros[c["cbsa"]]
        c["college_share"] = round(college_share(m), 4)
        c["income_growth_2020_2025"] = round(income_growth(m), 4) if income_growth(m) is not None else None
        c["households_200k_share"] = round(float(m["households_200k_2024"]) / float(m["households_2024"]), 4)

    # TRAP: A LEAKY FEATURE. Forbes estimates value largely from revenue, so
    # revenue "predicts" value because it is half of how value was made.
    rev = [[math.log(float(t["forbes_revenue_2025_m"]))] for t in teams]
    leak = {"revenue_r2": round(r2(y, [predict(fit(rev, y), r) for r in rev]), 4),
            "points": [[float(t["forbes_revenue_2025_m"]), float(t["forbes_value_2026_bn"])] for t in teams]}

    # TRAP: ONE OUTLIER. The slope without the Cowboys.
    keep = [i for i, t in enumerate(teams) if t["team"] != "Dallas Cowboys"]
    slope_without = fit([x[i] for i in keep], [y[i] for i in keep])[1]

    # TRAP: EXTRAPOLATION. The ten-feature model, fitted on all 32, asked
    # about every open market; against the one-feature model.
    ten = over[-1]["chosen"]
    big_beta = fit([[r[c] for c in ten] for r in table], y)
    # The same open markets the candidates come from: inside the income range
    # the teams span, so the one-feature model is never extrapolating.
    open_markets = [metros[c["cbsa"]] for c in candidates]
    wild = [math.exp(predict(big_beta, [feature_pool(m, add=1)[c] for c in ten])) for m in open_markets]
    tame = [math.exp(predict(beta, [math.log(income_per_nfl_team(m, add=1))])) for m in open_markets]

    # Is the pick a college town? Share of residents enrolled in college.
    nfl_metros = [m for m in metros.values() if int(m["nfl_teams"])]
    towns = {"Provo": "39340", "Gainesville": "23540", "State College": "44300",
             "Ann Arbor": "11460", "South Bend": "43780", "Columbus": "18140"}
    college = {"nfl_min": round(min(college_share(m) for m in nfl_metros), 4),
               "nfl_median": round(sorted(college_share(m) for m in nfl_metros)[len(nfl_metros) // 2], 4),
               "nfl_max": round(max(college_share(m) for m in nfl_metros), 4),
               "austin": round(college_share(metros["12420"]), 4),
               "towns": {k: round(college_share(metros[v]), 4) for k, v in towns.items()},
               "nfl": {m["name"]: round(college_share(m), 4) for m in nfl_metros}}

    # Growth: income 2020 -> 2025, metros over a million people.
    big = [m for m in metros.values() if int(m["pop2025"]) > 1_000_000 and income_growth(m) is not None]
    growth = sorted(((round(income_growth(m), 4), m["name"]) for m in big), reverse=True)

    # Does the pick survive other reasonable definitions of "enough money"?
    top = [c["cbsa"] for c in candidates[:6]]
    variants = {
        "MLB, NBA and NHL count as competition": {c: per_team(metros[c]) for c in top},
        "MLS counts too": {c: per_team(metros[c], mls=True) for c in top},
        "No competition counted, income only": {c: per_team(metros[c], others=False) for c in top},
    }
    merged = dict(variants["MLB, NBA and NHL count as competition"])
    a, s = metros["12420"], metros["41700"]
    merged["12420"] = (float(a["personal_income_2025"]) + float(s["personal_income_2025"])) / (
        1 + int(a["other_big_league_teams"]) + int(s["other_big_league_teams"]) + 1)  # one NFL team for both
    merged.pop("41700", None)
    variants["Austin and San Antonio as one market"] = merged
    robust = {name: {metros[c]["name"]: {"income_per_team_bn": round(v[c] / 1e9, 1), "rank": ranks(v)[c]}
                     for c in v} for name, v in variants.items()}

    # Southern California with a third team: Los Angeles, Riverside, San Diego
    # and Oxnard as one market, against New York, the other two-team market.
    socal_codes = ["31080", "40140", "41740", "37100"]
    socal_income = sum(float(metros[c]["personal_income_2025"]) for c in socal_codes)
    socal_others = sum(int(metros[c]["other_big_league_teams"]) for c in socal_codes)
    second = {t["team"]: {"value_bn": float(t["forbes_value_2026_bn"]),
                          "fitted_bn": round(math.exp(predict(beta, r)), 2)}
              for t, r in zip(teams, x)
              if t["team"] in ("Los Angeles Rams", "Los Angeles Chargers", "New York Giants", "New York Jets")}
    socal = {"income_bn": round(socal_income / 1e9, 1), "other_big_league_teams": socal_others,
             "per_team_with_two_nfl_bn": round(socal_income / (2 + socal_others) / 1e9, 1),
             "per_team_with_three_nfl_bn": round(socal_income / (3 + socal_others) / 1e9, 1),
             "new_york_per_team_bn": round(income_per_big_league_team(metros["35620"]) / 1e9, 1),
             "shared_market_teams": second}

    teams_out = [{"team": t["team"], "cbsa": t["cbsa"], "value_bn": float(t["forbes_value_2026_bn"]),
                  "income_per_nfl_team_bn": round(income_per_nfl_team(m) / 1e9, 1),
                  "fitted_bn": round(math.exp(predict(beta, r)), 2),
                  "held_out_bn": round(math.exp(h), 2)}
                 for t, m, r, h in zip(teams, markets, x, held)]

    results = {
        "n_teams": len(teams),
        "model": {"feature": "log income per NFL team", "intercept": round(beta[0], 4),
                  "slope": round(beta[1], 4),
                  "value_change_when_income_doubles": round(2 ** beta[1] - 1, 4),
                  "in_sample_r2": round(r2(y, [predict(beta, r) for r in x]), 4),
                  "loo_rmse_log": round(sigma, 4),
                  "loo_rmse_log_mean_only": round(rmse(y, mean_only), 4),
                  "loo_r2": round(r2(y, held), 4)},
        "overfitting": over,
        "leak": leak,
        "slope_without_cowboys": round(slope_without, 4),
        "correlation_population_income": round(
            (lambda a, b: sum((p - sum(a) / len(a)) * (q - sum(b) / len(b)) for p, q in zip(a, b)) / math.sqrt(
                sum((p - sum(a) / len(a)) ** 2 for p in a) * sum((q - sum(b) / len(b)) ** 2 for q in b)))(
                [math.log(float(m["pop2025"])) for m in metros.values()],
                [math.log(float(m["personal_income_2025"])) for m in metros.values()]), 4),
        "extrapolation": {"ten_features": ten, "n_open_markets": len(open_markets),
                          "ten_feature_min_bn": round(min(wild), 2), "ten_feature_max_bn": round(max(wild), 2),
                          "one_feature_min_bn": round(min(tame), 2), "one_feature_max_bn": round(max(tame), 2),
                          "ten_feature_outside_league_range": sum(1 for v in wild if v < 8.0 or v > 17.0),
                          "one_feature_outside_league_range": sum(1 for v in tame if v < 8.0 or v > 17.0),
                          "ten_feature": [round(v, 2) for v in wild], "one_feature": [round(v, 2) for v in tame],
                          "ten_feature_top": [{"name": m["name"], "pop2025": int(m["pop2025"]),
                                               "ten_feature_bn": round(w, 2), "one_feature_bn": round(o, 2)}
                                              for w, o, m in sorted(zip(wild, tame, open_markets),
                                                                    key=lambda z: -z[0])[:3]]},
        "college": college,
        "income_growth_top": growth[:6],
        "robustness": robust,
        "socal": socal,
        "nfl_market_income_per_big_league_team_bn": {
            "min": round(floor[0] / 1e9, 1), "median": round(floor[len(floor) // 2] / 1e9, 1),
            "max": round(floor[-1] / 1e9, 1)},
        "home_territory_miles": HOME_TERRITORY_MILES,
        "teams": teams_out,
        "candidates": candidates,
    }
    (DATA / "results.json").write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8")
    m = results["model"]
    print(f"slope {m['slope']} (x2 income -> {m['value_change_when_income_doubles']:+.1%}), "
          f"R2 {m['in_sample_r2']}, LOO R2 {m['loo_r2']}, LOO rmse {m['loo_rmse_log']} "
          f"vs mean-only {m['loo_rmse_log_mean_only']}")
    for o in over:
        print(f"  k={o['k']:2} in-sample R2 {o['in_sample_r2']:.3f}  honest R2 {o['honest_r2']:.3f}")
    for c in candidates[:10]:
        print(f"  {c['income_per_big_league_team_bn']:6.1f} {c['name'][:36]:36} "
              f"value {c['predicted_value_bn']} ({c['predicted_low_bn']}-{c['predicted_high_bn']})")


if __name__ == "__main__":
    main()
