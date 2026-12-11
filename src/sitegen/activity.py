"""The landing page's "recently updated" list.

Read from content/activity/activity.json, which tools/activity.py writes by
hand-run. THE BUILD NEVER COMPUTES "RECENT": that would need a clock and
another repository's history, and either one ends the byte-identical rebuild.
So the file carries its own `as_of` date, the page prints it, and a list
nobody has refreshed says so on its face instead of quietly going stale.

THE MEASURE IS DAYS WORKED PER WEEK, 0 TO 7, the same scale on every row. See
tools/activity.py for why it is not a commit count.
"""

import json
from pathlib import Path

from . import spec, words
from .chrome import esc

PATH = Path(__file__).resolve().parent.parent.parent / "content" / "activity" / "activity.json"
LIMIT = 5

# The word-sized graphic: one bar per week, oldest on the left.
BAR, GAP, UNIT = 4, 2, 2          # px: bar width, gap, height of one day
DAYS_IN_WEEK = 7


def load(path=PATH):
    if not Path(path).exists():
        return None
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    for item in data["items"]:
        if len(item["weekly"]) != data["weeks"]:
            raise ValueError(f"activity.json: {item['slug']} has "
                             f"{len(item['weekly'])} weeks, not {data['weeks']}")
        if not all(0 <= v <= DAYS_IN_WEEK for v in item["weekly"]):
            raise ValueError(f"activity.json: {item['slug']} has a week with "
                             "more than seven days in it")
        if item["days"] != sum(item["weekly"]):
            raise ValueError(f"activity.json: {item['slug']}: `days` is not "
                             "the sum of `weekly`")
    return data


def rows(corpus, data, gallery_live=True, limit=LIMIT):
    """[(title, url, item)], most recently changed first.

    ONLY WHAT IS RELEASED. The file is written from the whole working tree, so
    it knows about staged work; a row for a piece nobody can open would
    announce it. Anything the corpus does not hold as published is dropped
    here, silently.
    """
    out = []
    for item in (data or {}).get("items", ()):
        if item["days"] <= 0:
            continue
        if item["kind"] == "gallery":
            if gallery_live:
                out.append((spec.GALLERY_NAME, spec.url_for("gallery"), item))
            continue
        entry = corpus.find(item["slug"])
        if entry is None or not entry.published:
            continue
        if entry.kind != {"piece": "piece", "essay": "essay"}[item["kind"]]:
            continue
        out.append((entry.title, entry.url, item))
    # Total order: the newest change, then the most days, then the address.
    out.sort(key=lambda r: (r[2]["latest"], r[2]["days"], r[1]), reverse=True)
    return out[:limit]


def sparkline(weekly):
    """Twelve bars, one per week, each 0..7 days tall, on a FIXED scale.

    Bars and not a line: these are counts of days in separate weeks, and a
    week with nothing in it should look like nothing. Every bar starts at the
    baseline and a day is the same height in every row, so two rows can be
    compared by eye. No axis, no labels: the figure beside it carries the
    number, and the caption above the list carries the units.
    """
    n = len(weekly)
    width = n * BAR + (n - 1) * GAP
    height = DAYS_IN_WEEK * UNIT
    bars = "".join(
        f'<rect x="{i * (BAR + GAP)}" y="{height - v * UNIT}" '
        f'width="{BAR}" height="{v * UNIT}"/>'
        for i, v in enumerate(weekly) if v)
    return (f'<svg class="sm-spark" width="{width}" height="{height + 1}" '
            f'viewBox="0 0 {width} {height + 1}" aria-hidden="true" '
            f'focusable="false">'
            f'<line class="sm-spark-base" x1="0" x2="{width}" '
            f'y1="{height + 0.5}" y2="{height + 0.5}"/>{bars}</svg>')


def render(corpus, data, human_date, gallery_live=True):
    """The section, or "" when nothing released has moved. An empty "Recently
    updated" heading is a page published to fill space."""
    listed = rows(corpus, data, gallery_live)
    if not listed:
        return ""
    weeks = data["weeks"]
    body = "".join(
        f'<tr><th scope="row"><a href="{esc(url)}">{esc(title)}</a></th>'
        f'<td class="sm-recent-spark">{sparkline(item["weekly"])}</td>'
        f'<td class="sm-recent-n">{item["days"]} '
        f'{words.get("landing.day") if item["days"] == 1 else words.get("landing.days")}</td>'
        f'<td class="sm-recent-when"><time datetime="{esc(item["latest"])}">'
        f'{esc(human_date(item["latest"]))}</time></td></tr>'
        for title, url, item in listed)
    return (
        f'<h2 class="sm-section-head">{words.get("landing.recent_heading")}</h2>'
        f'<table class="sm-recent">'
        # The caption is the chart's subtitle: the unit, the window, the date.
        + "<caption>" + words.get(
            "landing.recent_caption", weeks=weeks,
            date=f'<time datetime="{esc(data["as_of"])}">'
                 f'{esc(human_date(data["as_of"]))}</time>') + "</caption>"
        +
        f'<tbody>{body}</tbody></table>')
