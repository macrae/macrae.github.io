"""worker/src/words.js and the editor built on it: a page as its words.

The browser editor shows a file's sentences in boxes of their own and writes
back only the ones that changed. Everything here is about what that must
never do: alter a byte it did not show, offer a drawn chart or a generated
card grid as words, or write over a file that moved on.
"""
import json
import pathlib
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "worker" / "src"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")

FILE = """---
title: "Old title"
slug: thing
status: staged
summary: "One line: with a colon."
tags: [a, b]
---
First paragraph,
on two lines.

## A heading

<figure>
<!-- koch:height -->
<svg viewBox="0 0 1 1" role="img" aria-label="A triangle."><text>label in a chart</text></svg>
<figcaption>The caption.</figcaption>
</figure>

<!-- cards:Custom:start -->
<div><figure><figcaption>generated caption</figcaption></figure></div>

not words: between the markers
<!-- cards:Custom:end -->

```
code, not words
```

$$x = 1$$

Last paragraph."""

ROUNDTRIP = r"""
import { parse, apply } from %(words)s;
import { editable } from %(admin)s;
import fs from "node:fs"; import path from "node:path";
const root = %(root)s; const out = { checked: 0, bad: [], offered: [] };
const walk = (d) => { for (const e of fs.readdirSync(path.join(root, d), { withFileTypes: true })) {
  const p = `${d}/${e.name}`;
  if (e.isDirectory()) { walk(p); continue; }
  if (!editable(p)) continue;
  const text = fs.readFileSync(path.join(root, p), "utf8");
  const parts = parse(p, text);
  const edits = parts.filter((x) => x.edit);
  // What a browser sends back for an untouched form: CRLF, and a stray newline.
  const same = new Map(edits.map((x) => [x.index, x.value.replace(/\n/g, "\r\n") + "\r\n"]));
  if (parts.map((x) => x.raw).join("") !== text || apply(parts, same) !== text) out.bad.push(p);
  for (const x of edits) if (/<svg|:start -->/.test(x.value) || (x.kind === "block" && /^\s*<|^\$\$/.test(x.value)))
    out.offered.push([p, x.value.slice(0, 60)]);
  if (edits.length) out.checked++;
} };
walk("content");
console.log(JSON.stringify(out));
"""

HARNESS = r"""
import { handle } from %(admin)s;
import { parse } from %(words)s;
const FILE = %(file)s;
const out = { puts: [] };
let current = FILE;
globalThis.fetch = async (url, init = {}) => {
  const json = (o, status = 200) => new Response(JSON.stringify(o), { status });
  if (url.includes("/git/trees/")) return json({ tree: [
    { type: "blob", path: "content/work/thing/index.md" }, { type: "blob", path: "content/fragments/work.md" } ] });
  if ((init.method || "GET") === "PUT") { out.puts.push(atob(JSON.parse(init.body).content)); return json({ commit: { sha: "a".repeat(40) } }); }
  if (url.includes("/contents/content/fragments/")) return json({ sha: "frag", content: btoa("---\nmark: no-ai\n---\nOpening words.\n") });
  if (url.includes("/contents/")) return json({ sha: current === FILE ? "abc" : "moved", content: btoa(current) });
  return json({}, 404);
};
const env = { GITHUB_TOKEN: "t", GITHUB_REPO: "o/r" };
const get = async (q) => { const r = await handle(new Request("https://site.test/admin" + q), env, "me@x");
  return [r.status, r.headers.get("location"), await r.text()]; };
const post = async (fields) => { const r = await handle(new Request("https://site.test/admin", { method: "POST",
  body: new URLSearchParams({ mode: "words", path: "content/work/thing/index.md", sha: "abc", ...fields }),
  headers: { "content-type": "application/x-www-form-urlencoded", origin: "https://site.test" } }), env, "me@x");
  return [r.status, r.headers.get("location"), await r.text()]; };
const parts = parse("content/work/thing/index.md", FILE).filter((p) => p.edit);
out.parts = parts.map((p) => [p.kind, p.value]);
const at = (value) => "v" + parts.find((p) => p.value === value).index;
out.form = (await get("?path=content/work/thing/index.md"))[2];
out.edit = await post({ [at("Old title")]: 'A "new" title', [at("A heading")]: "A better heading",
  [at("The caption.")]: "A new caption.", [at("First paragraph,\non two lines.")]: "First paragraph,\r\nrewritten.\r\n",
  [at("staged")]: "published", [at("One line: with a colon.")]: "One line: with a colon." });
out.unchanged = await post({ [at("Old title")]: "Old title" });
out.badStatus = await post({ [at("staged")]: "live" });
out.before = out.puts.length;
current = FILE.replace("Last paragraph.", "Someone else's ending.");
out.stale = await post({ [at("Old title")]: "My unsaved title" });
out.after = out.puts.length;
current = FILE;
out.find = await get("?q=REWRITTEN");
out.findCaption = await get("?q=the+caption");
out.findChart = await get("?q=label+in+a+chart");
out.page = await get("?page=https://seanmacrae.com/projects/thing");
out.pageFragment = await get("?page=/projects/");
out.pageNone = await get("?page=/nowhere/");
out.raw = (await get("?path=content/work/thing/index.md&raw=1"))[2];
console.log(JSON.stringify(out));
"""


def _node(script, **names):
    names = {k: json.dumps(v) for k, v in names.items()}
    run = subprocess.run(["node", "--input-type=module", "-e", script % names],
                         capture_output=True, text=True, cwd=ROOT)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout.strip().splitlines()[-1])


@pytest.fixture(scope="module")
def out():
    return _node(HARNESS, admin=(SRC / "admin.js").as_uri(), words=(SRC / "words.js").as_uri(), file=FILE)


def test_every_page_survives_being_cut_up_and_put_back():
    """The parts, joined, are the file; and an untouched form, as a browser
    posts it, writes the file back byte for byte. Over every editable file."""
    got = _node(ROUNDTRIP, admin=(SRC / "admin.js").as_uri(), words=(SRC / "words.js").as_uri(), root=str(ROOT))
    assert got["checked"] >= 15, "the walk found too few pages to mean anything"
    assert got["bad"] == []
    assert got["offered"] == [], "markup offered as words"


def test_only_the_words_are_offered(out):
    assert out["parts"] == [
        ["field", "Old title"], ["status", "staged"], ["field", "One line: with a colon."],
        ["block", "First paragraph,\non two lines."], ["heading", "A heading"],
        ["caption", "The caption."], ["block", "Last paragraph."]]
    for hidden in ("label in a chart", "generated caption", "between the markers", "code, not words",
                   "x = 1", "tags:", "slug:"):
        assert hidden not in out["form"], f"{hidden!r} is in the words editor"
    assert "Chart: A triangle." in out["form"], "a figure's place is not marked"
    assert "label in a chart" in out["raw"], "the whole file is no longer reachable"


def test_an_edit_changes_the_edited_words_and_nothing_else(out):
    status, location, _ = out["edit"]
    assert status == 303 and "/admin?done=" in location
    expected = (FILE.replace('"Old title"', '"A "new" title"').replace("## A heading", "## A better heading")
                .replace("The caption.", "A new caption.").replace("on two lines.", "rewritten.")
                .replace("status: staged", "status: published"))
    assert out["puts"][0] == expected


def test_an_untouched_form_saves_nothing(out):
    assert out["unchanged"][0] == 200 and "Nothing changed" in out["unchanged"][2]
    assert "Nothing changed" in out["badStatus"][2], "a status outside the list was written"
    assert out["before"] == 1, "a save with no change reached GitHub"


def test_words_are_never_laid_over_a_file_that_moved_on(out):
    """The boxes carry positions in the version they were cut from. Prove it
    by dropping the sha comparison: the title lands on someone else's file."""
    status, _, body = out["stale"]
    assert out["after"] == out["before"], "a stale save reached GitHub"
    assert status == 200 and "changed since you opened it" in body
    assert "Yours, not saved" in body and "My unsaved title" in body
    assert "Someone else&#39;s ending." in body, "the current version is not what is offered back"


def test_find_goes_to_the_box_that_holds_the_words(out):
    # The mock holds the original file again, so the edit above is not in it.
    assert "0 places" in out["find"][2]
    body = out["findCaption"][2]
    assert "1 place" in body and "<mark>The caption</mark>" in body
    assert 'href="/admin?path=content%2Fwork%2Fthing%2Findex.md#s5"' in body
    assert 'id="s5"' in out["form"]
    assert "Only inside a figure" in out["findChart"][2] and "raw=1" in out["findChart"][2]


def test_a_page_address_opens_its_editor(out):
    assert out["page"][:2] == [302, "https://site.test/admin?path=content%2Fwork%2Fthing%2Findex.md"]
    assert out["pageFragment"][:2] == [302, "https://site.test/admin?path=content%2Ffragments%2Fwork.md"]
    assert out["pageNone"][0] == 200 and "No page to edit at /nowhere/" in out["pageNone"][2]
