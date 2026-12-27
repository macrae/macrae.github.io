"""worker/src/admin.js: the browser editor. Run through node, when node is here.

It holds a token that can write to the repository, so the tests are about
what it will NOT do: write outside the closed list of text files, overwrite
an edit made since the page loaded, or accept a post from another site.
"""
import json
import pathlib
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
ADMIN = ROOT / "worker" / "src" / "admin.js"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")

HARNESS = r"""
import { handle, editable, expiry } from %(admin)s;
const calls = [];
const out = {};
const TREE = { tree: [
  { type: "blob", path: "content/work/fambam/index.md" },
  { type: "blob", path: "content/work/fambam/making/index.md" },
  { type: "blob", path: "content/work/fambam/cards/001.webp" },
  { type: "blob", path: "content/posts/kochs-snowflake/index.md" },
  { type: "blob", path: "content/fragments/home.md" },
  { type: "blob", path: "content/site.toml" },
  { type: "blob", path: "src/sitegen/spec.py" },
  { type: "blob", path: "wrangler.toml" },
] };
globalThis.fetch = async (url, init = {}) => {
  calls.push([init.method || "GET", url.replace("https://api.github.com", "")]);
  const json = (o, status = 200) => new Response(JSON.stringify(o), { status });
  if (url.includes("/git/trees/")) return json(TREE);
  if ((init.method || "GET") === "PUT") { out.saved = atob(JSON.parse(init.body).content); out.committer = JSON.parse(init.body).committer; return %(put)s; }
  if (url.includes("/contents/")) return json({ sha: "abc", content: btoa("---\nstatus: staged\n---\nhi") });
  if (url.includes("/jobs")) return json({ jobs: [{ steps: [{ name: "make test", conclusion: "failure" }] }] });
  if (url.includes("/actions/runs")) return json({ workflow_runs: %(runs)s });
  return json({}, 404);
};
const env = { GITHUB_TOKEN: "t", GITHUB_REPO: "o/r" };
const post = (fields, origin) => {
  const body = new URLSearchParams(fields);
  return new Request("https://site.test/admin", { method: "POST", body,
    headers: { "content-type": "application/x-www-form-urlencoded", ...(origin ? { origin } : {}) } });
};
const list = await handle(new Request("https://site.test/admin"), env, "me@x");
out.list = await list.text();
const ok = await handle(post({ path: "content/site.toml", text: "one\r\ntwo\r\n", sha: "abc" }, "https://site.test"), env, "me@x");
out.ok = [ok.status, ok.headers.get("location")];
out.okBody = ok.status === 200 ? await ok.text() : "";
const cross = await handle(post({ path: "content/site.toml", text: "x", sha: "abc" }, "https://evil.test"), env, "me@x");
out.cross = cross.status;
const none = await handle(post({ path: "content/site.toml", text: "x", sha: "abc" }), env, "me@x");
out.none = none.status;
const code = await handle(post({ path: "src/sitegen/spec.py", text: "x", sha: "abc" }, "https://site.test"), env, "me@x");
out.code = code.status;
const read = await handle(new Request("https://site.test/admin?path=wrangler.toml"), env, "me@x");
out.read = read.status;
const done = await handle(new Request("https://site.test/admin?done=" + "a".repeat(40) + "&path=content/site.toml"), env, "me@x");
out.done = await done.text();
out.puts = calls.filter((c) => c[0] === "PUT").map((c) => c[1]);
out.traversal = editable("content/work/../../wrangler.toml");
const NOW = Date.parse("2027-01-01T00:00:00Z");
out.expiry = [expiry(null, NOW), expiry("2027-03-11 08:00:00 UTC", NOW), expiry("2027-01-20 08:00:00 -0800", NOW),
              expiry("2026-12-25 00:00:00 UTC", NOW), expiry("soon", NOW)];
globalThis.fetch = async () => { throw new Error("GitHub is down"); };
const down = await handle(new Request("https://site.test/admin"), env, "me@x");
out.down = [down.status, await down.text()];
console.log(JSON.stringify(out));
"""

SAVED = 'json({ commit: { sha: "a".repeat(40) } })'
CONFLICT = 'json({ message: "conflict" }, 409)'


PAGES_CANCELLED = ('{ id: 1, path: "dynamic/pages/pages-build-deployment", status: "completed", '
                   'conclusion: "cancelled" }')
SITE = '{ id: 2, path: ".github/workflows/site.yml", status: "%s", conclusion: %s }'


def _run(put=SAVED, runs="[]"):
    script = HARNESS % {"admin": json.dumps(ADMIN.as_uri()), "put": put, "runs": runs}
    run = subprocess.run(["node", "--input-type=module", "-e", script],
                         capture_output=True, text=True, cwd=ROOT)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout.strip().splitlines()[-1])


def test_the_list_is_the_words_and_nothing_else():
    out = _run()
    for shown in ("work/fambam", "work/fambam/making", "posts/kochs-snowflake",
                  "fragments/home.md", "site.toml"):
        assert shown in out["list"], shown
    for hidden in ("spec.py", "wrangler.toml", "001.webp"):
        assert hidden not in out["list"], f"{hidden} is offered for editing"


def test_it_writes_only_to_the_closed_list():
    """Prove it by making `editable` return a value for any path."""
    out = _run()
    assert out["ok"][0] == 303 and "/admin?done=" + "a" * 40 in out["ok"][1]
    assert out["code"] == 400 and out["read"] == 400 and out["traversal"] is None
    assert out["puts"] == ["/repos/o/r/contents/content/site.toml"], (
        "a save reached GitHub for a path outside the list")


def test_a_post_from_another_site_is_refused():
    out = _run()
    assert out["cross"] == 403 and out["none"] == 403


def test_a_stale_edit_is_shown_back_and_never_forced():
    out = _run(put=CONFLICT)
    assert out["ok"][0] == 200, "a conflict must come back as a page, not a redirect"
    assert "changed since you opened it" in out["okBody"]
    assert "Yours, not saved" in out["okBody"], "the unsaved text was thrown away"
    source = ADMIN.read_text(encoding="utf-8")
    assert "force" not in source.split("*/", 1)[1].lower()


def test_the_verdict_is_this_sites_workflow_and_not_githubs_pages_run():
    """The first real browser edit was reported "refused" while it was live:
    GitHub's own Pages run for the commit had been cancelled, and it was first
    in the list. Prove it by taking workflow_runs[0] again."""
    live = _run(runs=f"[{PAGES_CANCELLED}, {SITE % ('completed', '\"success\"')}]")["done"]
    assert "<b>live</b>" in live and "refused" not in live
    refused = _run(runs=f"[{SITE % ('completed', '\"failure\"')}, {PAGES_CANCELLED}]")["done"]
    assert "<b>refused</b>" in refused and "Failed at: make test" in refused
    running = _run(runs=f"[{PAGES_CANCELLED}, {SITE % ('in_progress', 'null')}]")["done"]
    assert "<b>running</b>" in running and 'http-equiv="refresh"' in running
    waiting = _run(runs=f"[{PAGES_CANCELLED}]")["done"]
    assert "<b>waiting</b>" in waiting


def test_a_save_keeps_the_repositorys_line_endings():
    """A form posts CRLF. Prove it by saving form.get("text") unchanged."""
    assert _run()["saved"] == "one\ntwo\n"


def test_a_browser_edit_never_publishes_the_address_that_made_it():
    """The repository is public and the committer was the Access email. Prove
    it by passing `email` to the committer again."""
    out = _run()
    assert out["committer"] == {"name": "seanmacrae.com admin", "email": "noreply@seanmacrae.com"}
    assert "me@x" not in json.dumps(out["committer"])


def test_the_list_says_when_the_token_runs_out():
    """The token behind /admin expires, and the first sign was a failed save.
    GitHub reports the date on every answer; the list page repeats it and
    turns it into a warning inside thirty days."""
    none, far, near, gone, odd = _run()["expiry"]
    assert none is None
    assert far == {"text": "The publishing token expires on 2027-03-11, in 69 days.", "soon": False}
    assert near["soon"] and "2027-01-20" in near["text"] and "in 19 days" in near["text"]
    assert gone["soon"] and "expired on 2026-12-25" in gone["text"]
    assert odd["soon"] and "soon" in odd["text"], "an unreadable date must still be shown"


def test_github_being_down_is_a_page_and_not_a_crash():
    status, body = _run()["down"]
    assert status == 502 and "GitHub is down" in body
