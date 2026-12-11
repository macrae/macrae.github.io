"""tools/publish.py: the one command that sends an edit off the machine.

What matters is what it REFUSES: code riding along with a content edit, and a
publish from a tree whose checks failed. Git and make are stubbed; the
decisions are the production functions.
"""
import importlib.util
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


publish = _load("publish")
new = _load("new")
write = _load("write")

STATUS = """\
 M content/work/mana-map/index.md
 M docs/work/mana-map/index.html
?? docs/work/fambam/
?? docs/work/new-thing/index.html
 D docs/old-essay/index.html
 M docs/gallery/_one/12.html
 M docs/site.css
R  content/a.md -> content/b.md
"""


def test_pages_are_sorted_into_new_changed_and_removed():
    fresh, changed, removed = publish.pages(publish.parse(STATUS))
    assert fresh == ["/work/fambam/  (new folder)", "/work/new-thing/"]
    assert changed == ["/work/mana-map/"]
    assert removed == ["/old-essay/"]


def test_only_content_and_its_rendering_may_be_published():
    assert publish.outside(publish.parse(STATUS)) == []
    dirty = STATUS + " M src/sitegen/render.py\n?? tools/x.py\n"
    assert publish.outside(publish.parse(dirty)) == ["src/sitegen/render.py", "tools/x.py"]


class Git:
    """Stands in for publish.git and records what was asked of it."""

    def __init__(self, branch="main", behind="0", status=STATUS):
        self.answers = {"rev-parse": branch + "\n", "rev-list": behind + "\n", "status": status}
        self.calls = []

    def __call__(self, *args, check=True):
        self.calls.append(args)
        return self.answers.get(args[0], "")

    def did(self, verb):
        return [c for c in self.calls if c[0] == verb]


class Ran:
    def __init__(self, code):
        self.returncode = code


def _run(monkeypatch, git, check=0, answer="y", argv=("publish.py", "a", "fix")):
    monkeypatch.setattr(publish, "git", git)
    publish.main(list(argv), ask=lambda _: answer, run=lambda *_a, **_k: Ran(check))


def test_a_clean_content_edit_is_committed_and_pushed_once(monkeypatch, capsys):
    git = Git()
    _run(monkeypatch, git)
    assert git.did("add") == [("add", "--", "content", "docs")]
    assert git.did("commit") == [("commit", "--quiet", "-m", "a fix")]
    assert git.did("push") == [("push", "origin", "main")]
    assert "/work/new-thing/" in capsys.readouterr().out


@pytest.mark.parametrize("kwargs, run, why", [
    (dict(branch="fambam"), {}, "publishing happens from main"),
    (dict(behind="2"), {}, "behind the remote"),
    ({}, dict(check=2), "nothing was published"),
    (dict(status=STATUS + " M src/sitegen/spec.py\n"), {}, "only\npublishes content"),
    (dict(status=""), {}, "nothing to publish"),
    ({}, dict(answer="n"), "not published"),
    ({}, dict(argv=("publish.py",)), "usage"),
])
def test_it_refuses_and_nothing_leaves_the_machine(monkeypatch, kwargs, run, why):
    """Prove each by removing its guard: the push then happens."""
    git = Git(**kwargs)
    with pytest.raises(SystemExit) as stop:
        _run(monkeypatch, git, **run)
    assert why.replace("\n", " ") in str(stop.value).replace("\n", " ")
    assert not git.did("commit") and not git.did("push")


def test_it_never_forces(monkeypatch):
    source = (ROOT / "tools" / "publish.py").read_text(encoding="utf-8")
    code = source.split('"""', 2)[2]
    assert "--force" not in code and '"-f"' not in code and "reset" not in code


# ----------------------------------------------------------------- new pages

def test_a_new_page_is_staged_and_claims_nothing_about_how_it_was_made():
    text = new.skeleton("chapter", "part-two", "2026-12-11", order=2)
    assert "status: staged" in text and "order: 2" in text
    assert "mark:" not in text and "disclosure:" not in text


# ------------------------------------------------------------- live preview

def test_the_watcher_sees_an_edit_an_addition_and_a_removal():
    before = {"a": 1, "b": 1, "c": 1}
    after = {"a": 1, "b": 2, "d": 1}
    assert write.changed(before, after) == ["b", "c", "d"]
    assert write.changed(before, dict(before)) == []


def test_the_reason_shown_is_the_builds_last_line_not_the_traceback():
    stderr = "Traceback (most recent call last):\n  File x\nsitegen.X: content/a.md: no `status`.\n"
    assert write.reason(stderr) == "sitegen.X: content/a.md: no `status`."
    assert "<body><div" in "<body>" + write.banner("a < b") and "a &lt; b" in write.banner("a < b")
