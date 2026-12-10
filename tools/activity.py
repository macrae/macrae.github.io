#!/usr/bin/env python3
"""What has been worked on lately -> content/activity/activity.json.

HAND-RUN (`make activity`). `make site` must not read a clock or another
repository, so the landing page's "recently updated" list is drawn from a
committed file, and this is the only thing that writes it.

THE MEASURE IS DAYS, NOT COMMITS. For each piece: on which days in the last
twelve weeks did anything change? A commit count compares nothing -- one
repository is committed to forty times in an afternoon by an agent, another
once a week by hand -- and it would put every row on a different scale. Days
worked per week runs from 0 to 7 for everybody.

Where the days come from:

  a piece      content/work/<slug>/ in this repository (and its old home,
               content/projects/<slug>/), PLUS the repository named for it in
               content/activity/sources.json, if any -- Mana Map is built
               somewhere else
  an essay     content/posts/<slug>/
  the gallery  content/gallery/index.json and the theme files

A COMMIT THAT TOUCHES MANY ENTRIES IS WORK ON NONE OF THEM. The migration
commits, the audit and the restructure each edited every essay at once; counted
naively they make twelve essays "recently updated" on the same three days.
More than BULK entries in one commit and it is skipped for essays and pieces.

content/activity/redate.txt corrects commits whose date is not the day the
work was done. Stdlib only; needs `git` on the path.
"""

import argparse
import datetime
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
OUT = CONTENT / "activity" / "activity.json"
SOURCES = CONTENT / "activity" / "sources.json"
REDATE = CONTENT / "activity" / "redate.txt"
WEEKS = 12
BULK = 3
GALLERY_PATHS = ["content/gallery/index.json", "content/gallery/themes.json",
                 "content/gallery/facets.json"]


def redates():
    """{hash prefix: "skip" | "YYYY-MM-DD"}."""
    out = {}
    if not REDATE.exists():
        return out
    for line in REDATE.read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        commit, what = line.split()
        if what != "skip":
            datetime.date.fromisoformat(what)        # fail loudly on a typo
        out[commit] = what
    return out


def days(repo, since, paths=(), fix=None):
    """The set of dates on which `repo` (limited to `paths`) changed."""
    cmd = ["git", "-C", str(repo), "log", "--no-merges",
           "--format=%H %ad", "--date=short", "--"] + list(paths)
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit(f"{repo}: git log failed: {res.stderr.strip()}")
    found = set()
    for line in res.stdout.splitlines():
        commit, day = line.split()
        for prefix, what in (fix or {}).items():
            if commit.startswith(prefix):
                day = what
        if day == "skip":
            continue
        day = datetime.date.fromisoformat(day)
        if day > since:
            found.add(day)
    return found


def entry_days(since, fix):
    """{("essay"|"piece", slug): {dates}} for this repository, one pass over
    the log, with bulk commits left out."""
    res = subprocess.run(
        ["git", "-C", str(ROOT), "log", "--no-merges", "--name-only",
         "--format=@%H %ad", "--date=short", "--",
         "content/posts", "content/work", "content/projects"],
        capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit(f"git log failed: {res.stderr.strip()}")
    commits, current = [], None
    for line in res.stdout.splitlines():
        if line.startswith("@"):
            commit, day = line[1:].split()
            current = [commit, day, set()]
            commits.append(current)
        elif line.strip():
            parts = line.split("/")
            if len(parts) >= 3:
                kind = "essay" if parts[1] == "posts" else "piece"
                current[2].add((kind, parts[2]))
    out = {}
    for commit, day, touched in commits:
        for prefix, what in fix.items():
            if commit.startswith(prefix):
                day = what
        if day == "skip" or len(touched) > BULK:
            continue
        day = datetime.date.fromisoformat(day)
        if day > since:
            for key in touched:
                out.setdefault(key, set()).add(day)
    return out


def weekly(found, as_of, weeks=WEEKS):
    """Days worked in each of the `weeks` seven-day spans ending on `as_of`,
    OLDEST FIRST. Each figure is 0..7."""
    out = [0] * weeks
    for day in found:
        back = (as_of - day).days // 7
        if 0 <= back < weeks:
            out[weeks - 1 - back] += 1
    return out


def collect(as_of, weeks=WEEKS):
    since = as_of - datetime.timedelta(days=7 * weeks)
    fix = redates()
    sources = json.loads(SOURCES.read_text(encoding="utf-8")) if SOURCES.exists() else {}
    items = []

    def add(kind, slug, found):
        found = {d for d in found if d <= as_of}
        if not found:
            return
        w = weekly(found, as_of, weeks)
        items.append({"kind": kind, "slug": slug, "weekly": w, "days": sum(w),
                      "latest": max(found).isoformat()})

    local = entry_days(since, fix)
    for directory in sorted(p for p in (CONTENT / "work").iterdir() if p.is_dir()):
        slug = directory.name
        found = set(local.get(("piece", slug), ()))
        if slug in sources:
            other = (ROOT / sources[slug]).resolve()
            if not (other / ".git").exists():
                sys.exit(f"sources.json: {slug} -> {sources[slug]} is not a git "
                         "repository on this machine")
            found |= days(other, since)
        add("piece", slug, found)
    for slug in sources:
        if not (CONTENT / "work" / slug).is_dir():
            sys.exit(f"sources.json names {slug!r}, which is not a piece")
    for directory in sorted(p for p in (CONTENT / "posts").iterdir() if p.is_dir()):
        add("essay", directory.name, local.get(("essay", directory.name), set()))
    add("gallery", "gallery", days(ROOT, since, GALLERY_PATHS, fix))
    return {"as_of": as_of.isoformat(), "weeks": weeks,
            "items": sorted(items, key=lambda i: (i["kind"], i["slug"]))}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--as-of", default=None, help="YYYY-MM-DD (default: today)")
    ap.add_argument("--print", action="store_true", help="do not write the file")
    args = ap.parse_args(argv)
    as_of = (datetime.date.fromisoformat(args.as_of) if args.as_of
             else datetime.date.today())
    data = collect(as_of)
    text = json.dumps(data, indent=1) + "\n"
    if args.print:
        print(text, end="")
        return 0
    OUT.write_text(text, encoding="utf-8")
    print(f"{len(data['items'])} items with changes in the {data['weeks']} weeks "
          f"to {data['as_of']} -> {OUT.relative_to(ROOT)}")
    for item in data["items"]:
        print(f"  {item['days']:3d} days  latest {item['latest']}  "
              f"{item['kind']:7s} {item['slug']}  {item['weekly']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
