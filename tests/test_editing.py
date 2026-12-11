"""The editing workflow's promises, held to the files that make them.

EDITING.md is the one page Sean reads instead of asking. A guide that names a
command or a file that is not there is worse than no guide, so it is tested
like code. The CI workflow's ordering is tested here too: it is what makes
"a refused edit never goes live" true.
"""
import functools
import http.server
import importlib.util
import pathlib
import re
import threading
import urllib.request

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GUIDE = (ROOT / "EDITING.md").read_text(encoding="utf-8")
MAKEFILE = (ROOT / "Makefile").read_text(encoding="utf-8")
WORKFLOW = (ROOT / ".github" / "workflows" / "site.yml").read_text(encoding="utf-8")


def _tool(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ the guide

def test_every_command_the_guide_names_exists():
    targets = set(re.findall(r"^([a-z][a-z-]*):", MAKEFILE, flags=re.M))
    named = set(re.findall(r"\bmake ([a-z][a-z-]*)", GUIDE))
    assert named - targets == set(), "EDITING.md names a make target that does not exist"
    assert {"write", "publish", "new"} <= named


def test_every_file_the_guide_points_at_exists():
    # The Musings words are optional and the guide says so; the file is
    # Sean's to create.
    optional = {"content/fragments/musings.md"}
    assert all(f"`{p}` (optional" in GUIDE for p in optional)
    checked = 0
    for path in set(re.findall(r"`((?:content|src|tools)/[^`<>…*]+)`", GUIDE)) - optional:
        assert (ROOT / path).exists(), f"EDITING.md points at {path}, which is not there"
        checked += 1
    assert checked >= 3


@pytest.mark.needs_marks
def test_the_guide_lists_the_marks_an_author_may_choose():
    from sitegen import spec
    for mark in spec.AUTHORED_MARKS:
        assert f"`{mark}`" in GUIDE, f"EDITING.md does not explain {mark}"
    for status in ("staged", "published", "archived"):
        assert f"`{status}`" in GUIDE


@pytest.mark.needs_marks
def test_the_guide_says_first_that_the_mark_is_the_authors():
    head = GUIDE.split("## Where the words are")[0]
    assert "mark" in head and "yours" in head.lower()


# ------------------------------------------------------------------------ CI

def _step(name):
    at = WORKFLOW.find(name)
    assert at >= 0, f"the workflow has no step containing {name!r}"
    return at


def test_ci_commits_the_rendering_only_after_every_check():
    """Committed BEFORE the checks, a page that fails validation would already
    be on main, and the mirror serves main."""
    commit = _step("Commit the rendering (main only)")
    assert _step("make validate") < commit
    assert _step("make test") < commit
    assert _step("make site") < commit


def test_ci_keeps_the_strict_gate_off_main_and_deploys_the_commit_it_built():
    gate = WORKFLOW[_step("docs/ must match what content/ renders to"):]
    assert "github.ref != 'refs/heads/main'" in gate.split("run:")[0]
    deploy = WORKFLOW[_step("\n  deploy:"):]
    assert "needs: build" in deploy and "ref: ${{ needs.build.outputs.sha }}" in deploy
    assert "--force" not in WORKFLOW and "push -f" not in WORKFLOW
    # Only the job that commits may write; the workflow's default stays read.
    assert WORKFLOW.count("contents: write") == 1
    assert re.search(r"^permissions:\n  contents: read", WORKFLOW, flags=re.M)


# ------------------------------------------------------------------ new pages

def test_a_new_page_lands_where_the_build_looks_for_it(tmp_path, monkeypatch):
    new = _tool("new")
    monkeypatch.setattr(new, "CONTENT", tmp_path)
    assert new.target("piece", "a-thing", None) == tmp_path / "work/a-thing/index.md"
    assert new.target("essay", "an-essay", None) == tmp_path / "posts/an-essay/index.md"
    with pytest.raises(SystemExit, match="existing piece"):
        new.target("chapter", "one", "no-such-piece")
    (tmp_path / "work/a-thing/one").mkdir(parents=True)
    (tmp_path / "work/a-thing/index.md").write_text("---\n---\n")
    (tmp_path / "work/a-thing/one/index.md").write_text("---\norder: 4\n---\n")
    assert new.target("chapter", "two", "a-thing") == tmp_path / "work/a-thing/two/index.md"
    assert new.next_order("a-thing") == 5


def test_a_new_page_parses_as_staged():
    from sitegen import frontmatter
    new = _tool("new")
    for kind, parser_kind, order in (("piece", "piece", None), ("essay", "essay", None),
                                     ("chapter", "piece_page", 3)):
        text = new.skeleton(kind, "a-thing", "2026-12-11", order)
        meta, body = frontmatter.parse(text, "x", kind=parser_kind)
        assert meta["status"] == "staged" and "mark" not in meta and body.strip()


# -------------------------------------------------------------- live preview

def test_a_refused_build_shows_on_the_page_and_the_last_good_page_stays(tmp_path):
    write = _tool("write")
    (tmp_path / "index.html").write_text("<html><body><p>last good</p></body></html>")
    (tmp_path / "a.css").write_text("p{}")
    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(write.Handler, directory=str(tmp_path)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        write.state["error"] = ""
        clean = urllib.request.urlopen(base + "/").read().decode()
        assert "Not rebuilt" not in clean and "last good" in clean
        write.state["error"] = "content/x.md: no `status`"
        broken = urllib.request.urlopen(base + "/").read().decode()
        assert "Not rebuilt" in broken and "no `status`" in broken and "last good" in broken
        assert urllib.request.urlopen(base + "/a.css").read() == b"p{}"
    finally:
        write.state["error"] = ""
        server.shutdown()


def test_the_guide_says_marks_are_off_while_they_are():
    from sitegen import spec
    if spec.MARKS_SHOWN:
        pytest.skip("marks are shown again")
    head = GUIDE.split("## Where the words are")[0]
    assert "switched off" in head and "MARKS_SHOWN" in head
