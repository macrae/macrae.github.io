"""Read and write content/gallery/index.json without losing concurrent edits.

STDLIB ONLY, so gallery_themes.py can use it without pulling in PIL.

WHY THIS EXISTS. The curation server (tools/curate.py) writes index.json every
time the author clicks the X on a tile, and it runs for hours while they work
through the archive. The tools here read the whole file, compute for minutes,
and write the whole file back. A thumbnail regeneration takes about four
minutes, so any image archived during those four minutes was silently restored
to `staged` by the write at the end -- the author's click simply vanished, with
nothing on screen to say so.

That is the same class of bug the WordPress converter had, where re-running it
reverted three published posts to `staged` and lost their summaries. The fix is
the same: a tool writes back ONLY THE FIELDS IT OWNS, merged into a fresh read,
rather than a whole-file snapshot taken before it started thinking.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "content" / "gallery" / "index.json"


def read(path=INDEX):
    return json.loads(path.read_text(encoding="utf-8"))


def write_fields(updates, fields, path=INDEX):
    """Merge `fields` of `updates` (id -> record) into a FRESH read of the index.

    `updates` is what the tool computed; `fields` is the closed set of keys it
    is allowed to write. Everything else on disk wins, including any record the
    tool never saw. Returns (written, skipped_ids, concurrent) where
    `concurrent` is the number of records that changed under the tool while it
    worked -- worth printing, because a silent merge is how you stop noticing
    that two things are writing the same file.
    """
    data = read(path)
    fields = tuple(fields)
    written, concurrent = 0, 0
    seen = set()
    for rec in data.get("images", []):
        rid = rec.get("id")
        seen.add(rid)
        new = updates.get(rid)
        if new is None:
            continue
        # A record whose status moved under us is still updated -- the tool's
        # fields and the curator's `status` do not overlap -- but it is counted
        # so the run can say so out loud.
        if new.get("_status_seen") not in (None, rec.get("status")):
            concurrent += 1
        for key in fields:
            if key in new:
                rec[key] = new[key]
        written += 1
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                    encoding="utf-8")
    return written, sorted(set(updates) - seen), concurrent
