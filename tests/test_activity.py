"""The landing page's "recently updated" list, and the tool that feeds it.

The list is a claim about what is being worked on, drawn as a small chart. So
it is held the way a chart should be: the numbers reconcile with the data, the
scale is the same on every row, and nothing unreleased is announced.
"""

import dataclasses
import datetime
import importlib.util
import pathlib
import re
import subprocess

import pytest

from sitegen import activity, content, render, spec

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _tool():
    path = ROOT / "tools" / "activity.py"
    mod_spec = importlib.util.spec_from_file_location("activity_tool", path)
    mod = importlib.util.module_from_spec(mod_spec)
    mod_spec.loader.exec_module(mod)
    return mod


def _item(slug, weekly, latest, kind="essay"):
    return {"kind": kind, "slug": slug, "weekly": weekly, "days": sum(weekly),
            "latest": latest}


def _data(*items):
    return {"as_of": "2026-12-10", "weeks": 12, "items": list(items)}


W = [0] * 12


# ------------------------------------------------------------ the committed file

def test_the_committed_file_is_well_formed():
    data = activity.load()
    assert data is not None, "content/activity/activity.json is missing: `make activity`"
    datetime.date.fromisoformat(data["as_of"])
    checked = 0
    for item in data["items"]:
        assert item["kind"] in ("piece", "essay")
        assert item["latest"] <= data["as_of"], f"{item['slug']} changed in the future"
        checked += 1
    assert checked == len(data["items"])


@pytest.mark.parametrize("bad, why", [
    ({"weekly": [0] * 11}, "weeks"),
    ({"weekly": [8] + [0] * 11, "days": 8}, "seven days"),
    ({"days": 99}, "sum"),
])
def test_a_file_that_does_not_add_up_is_refused(tmp_path, bad, why):
    """A week has seven days and a total is the sum of its parts. A hand-edit
    that breaks either would draw a bar taller than the scale allows."""
    import json
    item = {**_item("x", [1] + [0] * 11, "2026-12-01"), **bad}
    path = tmp_path / "activity.json"
    path.write_text(json.dumps(_data(item)), encoding="utf-8")
    with pytest.raises(ValueError, match=why):
        activity.load(path)


# ------------------------------------------------------------------ what is listed

def test_only_released_work_is_listed(corpus, released):
    """The file is written from the working tree, so it knows about staged
    work. A row for a piece nobody can open would announce it."""
    essay = released.essays[0]
    hidden = [e for e in corpus.all_entries if not e.published]
    items = [_item(essay.slug, [1] + [0] * 11, "2026-09-20"),
             _item("no-such-thing", [1] + [0] * 11, "2026-12-09")]
    if hidden:
        items.append(_item(hidden[0].slug, [0] * 11 + [3], "2026-12-10",
                           kind="piece" if hidden[0].kind == "piece" else "essay"))
    got = activity.rows(released, _data(*items))
    assert [url for _, url, _ in got] == [essay.url]


def test_a_slug_is_not_matched_across_kinds(released):
    """An essay and a piece could share a name one day. A row must be the thing
    the tool measured."""
    essay = released.essays[0]
    got = activity.rows(released, _data(
        _item(essay.slug, [1] + [0] * 11, "2026-12-01", kind="piece")))
    assert got == []


def test_the_newest_change_leads_and_the_order_is_total(released):
    a, b, c = released.essays[:3]
    data = _data(_item(a.slug, [0] * 11 + [1], "2026-12-01"),
                 _item(b.slug, [0] * 11 + [2], "2026-12-08"),
                 _item(c.slug, [0] * 11 + [5], "2026-12-01"))
    order = [url for _, url, _ in activity.rows(released, data)]
    assert order == [b.url, c.url, a.url], "latest first, then most days"
    assert order == [url for _, url, _ in activity.rows(
        released, _data(*reversed(data["items"])))], "depends on file order"


def test_the_list_is_short_and_absent_when_nothing_moved(released):
    many = [_item(e.slug, [0] * 11 + [1], "2026-12-01") for e in released.essays]
    assert len(many) >= 2
    short = len(many) - 1
    assert len(activity.rows(released, _data(*many), limit=short)) == short
    assert 1 <= activity.LIMIT <= 10, "the list is meant to be short"
    # Nothing released has moved: no heading, no empty table.
    assert activity.render(released, _data(), render.human_date) == ""
    assert activity.render(released, None, render.human_date) == ""
    assert activity.render(released, _data(_item("nope", [1] + [0] * 11, "2026-12-01")),
                           render.human_date) == ""


def test_a_row_of_a_kind_that_no_longer_exists_is_dropped(released):
    """An old activity.json still names the gallery; it must not crash the
    page or print a row."""
    data = _data(_item("gallery", [1] + [0] * 11, "2026-10-19", kind="gallery"))
    assert activity.rows(released, data) == []


# ------------------------------------------------------------------ the graphic

def _bars(svg):
    return [(int(x), int(y), int(h)) for x, y, h in re.findall(
        r'<rect x="(\d+)" y="(\d+)" width="\d+" height="(\d+)"/>', svg)]


def test_a_day_is_the_same_height_in_every_row():
    """ONE FIXED SCALE. A busy piece and a quiet one are compared by eye, so a
    bar's height may depend on its own value and on nothing else."""
    busy = _bars(activity.sparkline([7] * 12))
    quiet = _bars(activity.sparkline([1] + [0] * 10 + [1]))
    assert {h for _, _, h in busy} == {7 * activity.UNIT}
    assert {h for _, _, h in quiet} == {1 * activity.UNIT}
    # Lie factor 1: height is proportional to days, for every value.
    for days in range(1, 8):
        (_, _, h), = _bars(activity.sparkline([days] + [0] * 11))
        assert h == days * activity.UNIT


def test_every_bar_stands_on_the_baseline_and_an_empty_week_has_none():
    weekly = [0, 3, 0, 7, 1, 0, 0, 2, 0, 0, 5, 0]
    bars = _bars(activity.sparkline(weekly))
    assert len(bars) == sum(1 for v in weekly if v), "an empty week drew a bar"
    floor = activity.DAYS_IN_WEEK * activity.UNIT
    for x, y, h in bars:
        assert y + h == floor, "a bar floats above the baseline"
    # Oldest week on the left: positions follow the order of the data.
    xs = [x for x, _, _ in bars]
    assert xs == [i * (activity.BAR + activity.GAP) for i, v in enumerate(weekly) if v]


def test_the_row_reconciles_with_the_data_and_says_its_units(released):
    """The figure printed beside the bars is the sum the bars draw, and the
    caption carries what a chart's subtitle must: the unit, the window, the
    date it was true."""
    if len(released.essays) < spec.RECENT_ROWS_MIN:
        pytest.skip("too few released essays to fill the table")
    essay, *others = released.essays[:spec.RECENT_ROWS_MIN]
    weekly = [0, 0, 1, 0, 0, 2, 0, 0, 0, 3, 0, 1]
    filler = [_item(e.slug, [1] + [0] * 11, "2026-09-01") for e in others]
    html = activity.render(released, _data(_item(essay.slug, weekly, "2026-12-09"), *filler),
                           render.human_date)
    rows = html.split("<tbody>")[1].split("<tr>")
    row = next(r for r in rows if f'<a href="{essay.url}">' in r)
    assert f"{sum(weekly)} days" in row
    assert sum(h for _, _, h in _bars(row)) == sum(weekly) * activity.UNIT
    assert "9 December 2026" in row
    caption = html.split("<caption>")[1].split("</caption>")[0]
    assert "Days with changes" in caption and "12 weeks" in caption
    assert "10 December 2026" in caption
    assert ">1 day<" in html, "no naive pluralisation"


def test_a_thin_table_is_not_shown(released):
    """Fewer rows than spec.RECENT_ROWS_MIN read as a site nobody works on
    (Sean, 15 December 2026): the section is left out, heading and all."""
    items = [_item(e.slug, [1] + [0] * 11, "2026-12-01")
             for e in released.essays[:spec.RECENT_ROWS_MIN - 1]]
    assert items, "no released essay to list"
    assert activity.render(released, _data(*items), render.human_date) == ""


def test_the_landing_page_carries_the_list_under_the_featured_work(released, site):
    data = activity.load()
    if len(activity.rows(released, data, True)) < spec.RECENT_ROWS_MIN:
        pytest.skip("too little released work has moved in the window")
    html = site["index.html"].decode("utf-8")
    assert html.index('class="sm-featured"') < html.index('class="sm-recent"')
    for _, url, _ in activity.rows(released, data, True):
        assert f'<a href="{url}">' in html.split('class="sm-recent"')[1]


def test_the_build_never_reads_a_clock():
    """`as_of` comes from the file. A build that asked what day it is would
    stop rebuilding to the same bytes at midnight."""
    source = (ROOT / "src" / "sitegen" / "activity.py").read_text(encoding="utf-8")
    for banned in ("import datetime", "import time", "import subprocess", ".today()"):
        assert banned not in source, f"sitegen/activity.py uses {banned!r}"


# ------------------------------------------------------------------ the tool

def test_weeks_are_seven_day_spans_ending_on_the_day_asked():
    tool = _tool()
    as_of = datetime.date(2026, 12, 10)
    day = lambda back: as_of - datetime.timedelta(days=back)
    got = tool.weekly({day(0), day(6), day(7), day(83), day(84), day(400)}, as_of)
    assert len(got) == 12
    assert got[-1] == 2, "today and six days ago are the newest week"
    assert got[-2] == 1, "seven days ago is the week before"
    assert got[0] == 1, "day 83 is the oldest week; day 84 is outside"
    assert sum(got) == 4
    assert max(tool.weekly({day(n) for n in range(84)}, as_of)) == 7


def _git(repo, *args, date=None):
    env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
           "HOME": str(repo), "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"}
    if date:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = f"{date}T12:00:00"
    subprocess.run(["git", "-C", str(repo), *args], check=True, env=env,
                   capture_output=True)


def test_a_commit_across_many_entries_counts_for_none_of_them(tmp_path, monkeypatch):
    """The migration and the restructure each touched every essay at once.
    Counted naively, twelve essays were "recently updated" on the same day."""
    tool = _tool()
    repo = tmp_path / "site"
    slugs = ["a", "b", "c", "d", "e"]
    for s in slugs:
        (repo / "content" / "posts" / s).mkdir(parents=True)
        (repo / "content" / "posts" / s / "index.md").write_text("1", encoding="utf-8")
    (repo / "content" / "work").mkdir()
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "bulk: all five", date="2026-12-01")
    (repo / "content" / "posts" / "a" / "index.md").write_text("2", encoding="utf-8")
    _git(repo, "commit", "-qam", "one essay", date="2026-12-05")
    (repo / "content" / "posts" / "b" / "index.md").write_text("2", encoding="utf-8")
    _git(repo, "commit", "-qam", "to be re-dated", date="2026-12-06")
    monkeypatch.setattr(tool, "ROOT", repo)
    since = datetime.date(2026, 9, 1)

    got = tool.entry_days(since, {})
    assert got == {("essay", "a"): {datetime.date(2026, 12, 5)},
                   ("essay", "b"): {datetime.date(2026, 12, 6)}}
    assert len(slugs) > tool.BULK

    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()
    assert tool.entry_days(since, {head[:7]: "skip"}).keys() == {("essay", "a")}
    moved = tool.entry_days(since, {head[:7]: "2026-11-20"})
    assert moved[("essay", "b")] == {datetime.date(2026, 11, 20)}
