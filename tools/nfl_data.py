"""The Next NFL City: assemble the public data. Hand-run, and NETWORKED.

Downloads public files once into archive/nfl/ (gitignored) and writes one
table per US metropolitan area to the essay's data/ folder:

    .venv/bin/python tools/nfl_data.py

Nothing here is part of `make site`. Every source is public:

  Census population estimates, Vintage 2025, by metro (and the counties in each)
  Census ACS 2024 1-year, table-based summary file: B19001 (household income)
    and B19013 (median household income), by metro
  BEA CAINC1 and CAGDP1, 2025, by county: personal income and GDP, summed
    into metros with the Census county list
  Census 2024 Gazetteer of places: the point of each metro's first-named city
    and of each stadium's town, for distances
  Forbes, "The NFL's most valuable teams 2026" (9 September 2026): the 32
    franchise values, typed below with the page they came from
  The teams of the other four leagues in each metro, typed below as of the
    2026 seasons

Only public data, and nothing derived from the franchise values themselves.
"""
import csv
import io
import json
import math
import pathlib
import sys
import urllib.request
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "archive" / "nfl"
OUT = ROOT / "content" / "posts" / "the-next-nfl-city" / "data"
AGENT = {"User-Agent": "data-analysis-script"}

SOURCES = {
    "popest.csv": "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/metro/totals/cbsa-est2025-alldata.csv",
    "acs_b19001.dat": "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/1YRData/acsdt1y2024-b19001.dat",
    "acs_b19013.dat": "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/1YRData/acsdt1y2024-b19013.dat",
    "acs_b14001.dat": "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/1YRData/acsdt1y2024-b14001.dat",
    "CAINC1.zip": "https://apps.bea.gov/regional/zip/CAINC1.zip",
    "CAGDP1.zip": "https://apps.bea.gov/regional/zip/CAGDP1.zip",
    "places.zip": "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_place_national.zip",
}

# Forbes 2026 estimated revenue for the 2025 season, $ millions, same page.
# Kept to show a LEAKY feature: Forbes values a team largely from its revenue.
REVENUE = {
    "Dallas Cowboys": 1278, "Los Angeles Rams": 898, "New York Giants": 769,
    "New England Patriots": 784, "San Francisco 49ers": 752, "Miami Dolphins": 810,
    "New York Jets": 716, "Las Vegas Raiders": 887, "Philadelphia Eagles": 713,
    "Atlanta Falcons": 805, "Washington Commanders": 694, "Chicago Bears": 656,
    "Houston Texans": 722, "Seattle Seahawks": 659, "Denver Broncos": 695,
    "Tampa Bay Buccaneers": 657, "Cleveland Browns": 720, "Kansas City Chiefs": 644,
    "Pittsburgh Steelers": 653, "Green Bay Packers": 753, "Tennessee Titans": 607,
    "Los Angeles Chargers": 623, "Minnesota Vikings": 640, "Baltimore Ravens": 656,
    "Buffalo Bills": 617, "Carolina Panthers": 646, "Indianapolis Colts": 626,
    "Arizona Cardinals": 600, "Jacksonville Jaguars": 591, "Detroit Lions": 617,
    "New Orleans Saints": 642, "Cincinnati Bengals": 613,
}

FORBES_URL = "https://www.forbes.com/sites/justinteitelbaum/2026/09/09/the-nfls-most-valuable-teams-2026/"

# (team, metro CBSA code, Forbes 2026 value in $ billions). The 49ers play in
# Santa Clara (the San Jose metro) and are counted with San Francisco, whose
# name they carry; both metros are inside the team's 75-mile home territory.
TEAMS = [
    ("Dallas Cowboys", "19100", 17.0), ("Los Angeles Rams", "31080", 13.5),
    ("New York Giants", "35620", 12.0), ("New England Patriots", "14460", 10.6),
    ("San Francisco 49ers", "41860", 10.5), ("Miami Dolphins", "33100", 10.4),
    ("New York Jets", "35620", 10.35), ("Las Vegas Raiders", "29820", 10.3),
    ("Philadelphia Eagles", "37980", 10.25), ("Atlanta Falcons", "12060", 10.1),
    ("Washington Commanders", "47900", 9.8), ("Chicago Bears", "16980", 9.7),
    ("Houston Texans", "26420", 9.65), ("Seattle Seahawks", "42660", 9.6),
    ("Denver Broncos", "19740", 9.4), ("Tampa Bay Buccaneers", "45300", 9.1),
    ("Cleveland Browns", "17410", 9.0), ("Kansas City Chiefs", "28140", 8.8),
    ("Pittsburgh Steelers", "38300", 8.7), ("Green Bay Packers", "24580", 8.6),
    ("Tennessee Titans", "34980", 8.5), ("Los Angeles Chargers", "31080", 8.3),
    ("Minnesota Vikings", "33460", 8.25), ("Baltimore Ravens", "12580", 8.2),
    ("Buffalo Bills", "15380", 8.15), ("Carolina Panthers", "16740", 8.1),
    ("Indianapolis Colts", "26900", 8.08), ("Arizona Cardinals", "38060", 8.06),
    ("Jacksonville Jaguars", "27260", 8.05), ("Detroit Lions", "19820", 8.04),
    ("New Orleans Saints", "35380", 8.02), ("Cincinnati Bengals", "17140", 8.0),
]

# US teams of MLB, the NBA and the NHL in 2026, by metro (Toronto and the
# other Canadian clubs are outside the study). The Athletics play in
# Sacramento from 2025 until their Las Vegas ballpark opens.
OTHER_LEAGUES = {
    "MLB": ["38060", "12060", "12580", "14460", "16980", "16980", "17140", "17410",
            "19740", "19820", "26420", "28140", "31080", "31080", "33100", "33340",
            "33460", "35620", "35620", "40900", "37980", "38300", "41740", "41860",
            "42660", "41180", "45300", "19100", "47900"],
    "NBA": ["12060", "14460", "35620", "35620", "16740", "16980", "17410", "19100",
            "19740", "19820", "41860", "26420", "26900", "31080", "31080", "32820",
            "33100", "33340", "33460", "35380", "36420", "36740", "37980", "38060",
            "38900", "40900", "41700", "41620", "47900"],
    "NHL": ["31080", "31080", "14460", "15380", "39580", "18140", "16980", "19740",
            "19100", "19820", "33100", "33460", "34980", "35620", "35620", "35620",
            "37980", "38300", "41940", "42660", "41180", "45300", "41620", "29820",
            "47900"],
}
LEAGUE_SIZES = {"MLB": 29, "NBA": 29, "NHL": 25}   # US clubs only

# MLS in 2026, US clubs (27; Toronto, Vancouver and Montreal are outside).
# Counted separately: whether soccer competes for the same money is a
# judgment, so the analysis is run both ways.
MLS = ["12060", "12420", "16740", "16980", "17140", "19740", "18140", "47900",
       "19100", "26420", "33100", "31080", "31080", "33460", "34980", "14460",
       "35620", "35620", "36740", "37980", "38900", "41620", "41740", "41940",
       "42660", "28140", "41180"]

# Where each team plays: (state, the Census place's name as the Gazetteer
# spells it). Keyed by team.
STADIUMS = {
    "Dallas Cowboys": ("TX", "Arlington city"), "Los Angeles Rams": ("CA", "Inglewood city"),
    "New York Giants": ("NJ", "East Rutherford borough"), "New York Jets": ("NJ", "East Rutherford borough"),
    "New England Patriots": ("MA", "Foxborough CDP"), "San Francisco 49ers": ("CA", "Santa Clara city"),
    "Miami Dolphins": ("FL", "Miami Gardens city"), "Las Vegas Raiders": ("NV", "Paradise CDP"),
    "Philadelphia Eagles": ("PA", "Philadelphia city"), "Atlanta Falcons": ("GA", "Atlanta city"),
    "Washington Commanders": ("MD", "Landover CDP"), "Chicago Bears": ("IL", "Chicago city"),
    "Houston Texans": ("TX", "Houston city"), "Seattle Seahawks": ("WA", "Seattle city"),
    "Denver Broncos": ("CO", "Denver city"), "Tampa Bay Buccaneers": ("FL", "Tampa city"),
    "Cleveland Browns": ("OH", "Cleveland city"), "Kansas City Chiefs": ("MO", "Kansas City city"),
    "Pittsburgh Steelers": ("PA", "Pittsburgh city"), "Green Bay Packers": ("WI", "Green Bay city"),
    "Tennessee Titans": ("TN", "Nashville-Davidson metropolitan government (balance)"),
    "Los Angeles Chargers": ("CA", "Inglewood city"), "Minnesota Vikings": ("MN", "Minneapolis city"),
    "Baltimore Ravens": ("MD", "Baltimore city"), "Buffalo Bills": ("NY", "Orchard Park village"),
    "Carolina Panthers": ("NC", "Charlotte city"), "Indianapolis Colts": ("IN", "Indianapolis city (balance)"),
    "Arizona Cardinals": ("AZ", "Glendale city"), "Jacksonville Jaguars": ("FL", "Jacksonville city"),
    "Detroit Lions": ("MI", "Detroit city"), "New Orleans Saints": ("LA", "New Orleans city"),
    "Cincinnati Bengals": ("OH", "Cincinnati city"),
}

HOME_TERRITORY_MILES = 75   # NFL constitution: a club's home territory


def fetch(name):
    path = RAW / name
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(SOURCES[name], headers=AGENT)
        with urllib.request.urlopen(req, timeout=120) as r:
            path.write_bytes(r.read())
    return path


def metros_and_counties():
    rows = list(csv.DictReader(io.StringIO(fetch("popest.csv").read_bytes().decode("latin-1"))))
    metros, county_to_cbsa, va_names = {}, {}, {}
    for r in rows:
        if r["LSAD"] == "Metropolitan Statistical Area":
            p20, p25 = int(r["POPESTIMATE2020"]), int(r["POPESTIMATE2025"])
            metros[r["CBSA"]] = {"cbsa": r["CBSA"], "name": r["NAME"], "pop2025": p25,
                                 "growth_2020_2025": round(p25 / p20 - 1, 4)}
        elif r["LSAD"] in ("County or equivalent",) and r["STCOU"]:
            county_to_cbsa[r["STCOU"]] = r["CBSA"]
            if r["STCOU"].startswith("51"):
                va_names[r["NAME"].split(",")[0].lower()] = r["STCOU"]
    return metros, county_to_cbsa, va_names


def bea_by_metro(zipname, prefix, line, county_to_cbsa, va_names, year="2025"):  # noqa: C901
    """Sum one BEA county series into metros. BEA folds some Virginia
    independent cities into a county ("Fairfax, Fairfax City + Falls Church");
    such an area counts toward the metro of the county it is named after."""
    with zipfile.ZipFile(fetch(zipname)) as z:
        name = next(n for n in z.namelist() if n.startswith(prefix + "__ALL_AREAS"))
        text = z.read(name).decode("latin-1")
    out, unplaced = {}, []
    for r in csv.DictReader(io.StringIO(text)):
        fips = (r["GeoFIPS"] or "").strip().strip('"').strip()
        if (r.get("LineCode") or "").strip() != line or len(fips) != 5 or fips.endswith("000"):
            continue
        value = (r.get(year) or "").strip()
        if not value.replace(".", "").isdigit():
            continue
        cbsa = county_to_cbsa.get(fips)
        if cbsa is None and fips.startswith("519"):
            head = r["GeoName"].split(",")[0].strip().lower()
            for suffix in (" county", " city"):
                if head + suffix in va_names:
                    cbsa = county_to_cbsa.get(va_names[head + suffix])
                    break
        if cbsa is None:
            unplaced.append(r["GeoName"])
            continue
        out[cbsa] = out.get(cbsa, 0) + float(value) * 1000   # thousands of dollars
    return out


def acs(table):
    lines = fetch(f"acs_{table}.dat").read_text(encoding="latin-1").splitlines()
    head = lines[0].split("|")
    out = {}
    for line in lines[1:]:
        cells = dict(zip(head, line.split("|")))
        if cells["GEO_ID"].startswith("310M700US"):
            out[cells["GEO_ID"][-5:]] = cells
    return out


def places():
    """{(state, name): (lat, lon, land area)} for every Census place."""
    with zipfile.ZipFile(fetch("places.zip")) as z:
        text = z.read(z.namelist()[0]).decode("latin-1")
    out = {}
    for r in csv.DictReader(io.StringIO(text), delimiter="\t"):
        r = {k.strip(): v.strip() for k, v in r.items()}
        out[(r["USPS"], r["NAME"])] = (float(r["INTPTLAT"]), float(r["INTPTLONG"]), float(r["ALAND"]))
    return out


def first_city(metro_name, every_place):
    """The point of the city a metro is named after first: "San Antonio-New
    Braunfels, TX" -> San Antonio, TX. Of the places whose name starts with
    that city's name, the largest (a consolidated city's "balance" included)."""
    city = metro_name.split(",")[0].split("-")[0].split("/")[0].strip()
    state = metro_name.split(",")[1].strip().split("-")[0]
    hits = [v for (st, name), v in every_place.items()
            if st == state and (name == city or name.startswith((city + " ", city + "-")))]
    if not hits:
        raise SystemExit(f"no Census place for {city}, {state} ({metro_name})")
    lat, lon, _ = max(hits, key=lambda v: v[2])
    return lat, lon


def miles(a, b):
    (la1, lo1), (la2, lo2) = [(math.radians(x), math.radians(y)) for x, y in (a, b)]
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 3958.8 * 2 * math.asin(math.sqrt(h))


def main():
    metros, county_to_cbsa, va_names = metros_and_counties()
    income = bea_by_metro("CAINC1.zip", "CAINC1", "1", county_to_cbsa, va_names)
    income_2020 = bea_by_metro("CAINC1.zip", "CAINC1", "1", county_to_cbsa, va_names, "2020")
    gdp = bea_by_metro("CAGDP1.zip", "CAGDP1", "3", county_to_cbsa, va_names)
    b19001, b19013, b14001 = acs("b19001"), acs("b19013"), acs("b14001")
    assert len(MLS) == 27
    mls = {}
    for c in MLS:
        assert c in metros, c
        mls[c] = mls.get(c, 0) + 1
    every_place = places()
    nfl = {}
    for _, cbsa, _ in TEAMS:
        nfl[cbsa] = nfl.get(cbsa, 0) + 1
    others = {}
    for league, codes in OTHER_LEAGUES.items():
        assert len(codes) == LEAGUE_SIZES[league], league
        for c in codes:
            others[c] = others.get(c, 0) + 1
    for c in list(nfl) + list(others):
        assert c in metros, f"{c} is not a metro in the Vintage 2025 list"
    stadiums = {}
    for team, _, _ in TEAMS:
        st, name = STADIUMS[team]
        if (st, name) not in every_place:
            raise SystemExit(f"no Census place {name}, {st} for {team}")
        stadiums[team] = every_place[(st, name)][:2]

    rows = []
    for cbsa, m in sorted(metros.items()):
        if cbsa not in income:
            continue
        here = first_city(m["name"], every_place)
        team, near = min(((t, miles(here, p)) for t, p in stadiums.items()), key=lambda x: x[1])
        hh = b19001.get(cbsa)
        households = int(hh["B19001_E001"]) if hh else None
        rich = int(hh["B19001_E017"]) if hh else None
        med = b19013.get(cbsa, {}).get("B19013_E001")
        m.update({
            "personal_income_2025": round(income[cbsa]),
            # None where 2020 counties no longer match (Connecticut's planning regions)
            "personal_income_2020": round(income_2020[cbsa]) if cbsa in income_2020 else None,
            "gdp_2025": round(gdp.get(cbsa, 0)) or None,
            "households_2024": households,
            "households_200k_2024": rich,
            "median_household_income_2024": int(med) if med and med.isdigit() else None,
            "college_students_2024": (int(b14001[cbsa]["B14001_E008"]) + int(b14001[cbsa]["B14001_E009"]))
                                     if cbsa in b14001 else None,
            "enrollment_universe_2024": int(b14001[cbsa]["B14001_E001"]) if cbsa in b14001 else None,
            "nfl_teams": nfl.get(cbsa, 0),
            "other_big_league_teams": others.get(cbsa, 0),
            "mls_teams": mls.get(cbsa, 0),
            "nearest_nfl_team": team,
            "miles_to_nearest_nfl_stadium": round(near, 1),
            "lat": round(here[0], 4), "lon": round(here[1], 4),
        })
        rows.append(m)

    OUT.mkdir(parents=True, exist_ok=True)
    cols = list(rows[0].keys())
    with open(OUT / "metros.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with open(OUT / "teams.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["team", "cbsa", "forbes_value_2026_bn", "forbes_revenue_2025_m"])
        w.writerows([t + (REVENUE[t[0]],) for t in TEAMS])
    (OUT / "sources.json").write_text(json.dumps(
        {"files": SOURCES, "forbes": FORBES_URL,
         "home_territory_miles": HOME_TERRITORY_MILES}, indent=2) + "\n", encoding="utf-8")
    print(f"{len(rows)} metros, {len(TEAMS)} teams -> {OUT}")


if __name__ == "__main__":
    main()
