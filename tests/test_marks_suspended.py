"""Provenance marks are suspended: nothing is shown, nothing is required,
and nothing that was declared is thrown away.

Sean, 11 December 2026: "remove all the 'Written without AI' or AI tagging
mechanisms ... I will need to think about how to best handle those". One
switch, spec.MARKS_SHOWN. The last test turns it on in-process to show the
machinery behind it still works.
"""
import re

import pytest

from sitegen import chrome, frontmatter, spec

pytestmark = pytest.mark.skipif(spec.MARKS_SHOWN, reason="marks are shown again")

PUBLISHED = "---\ntitle: T\nslug: x\ndate: 2026-01-01\nstatus: published\n"
# A published piece always carries its head (subtitle, abstract).
HEAD = "subtitle: S\nsummary: A.\n"


def test_no_released_page_shows_a_mark(site):
    """Prove it by setting spec.MARKS_SHOWN = True and rebuilding."""
    checked = 0
    for path, body in site.items():
        if not path.endswith(".html"):
            continue
        html = body.decode("utf-8")
        assert 'class="sm-mark"' not in html and "data-mark=" not in html, path
        assert "sm-intro-mark" not in html, path
        assert not re.search(r"<p class=\"sm-meta[^\"]*\">\s*</p>", html), (
            f"{path}: the mark left an empty line behind")
        checked += 1
    assert checked >= 10


def test_no_list_row_or_dateline_carries_a_label(site):
    labels = [re.escape(v) for v in spec.MARK_LABELS.values()]
    checked = 0
    for path in ("index.html", "projects/index.html", "404.html"):
        html = site[path].decode("utf-8")
        for meta in re.findall(r'<(?:p|div) class="sm-(?:meta|dateline)[^"]*">(.*?)</(?:p|div)>',
                               html, flags=re.S):
            for label in labels:
                assert not re.search(label, meta), f"{path}: a dateline still says {label}"
        checked += 1
    assert checked == 3


def test_a_page_publishes_without_declaring_how_it_was_made():
    meta, _ = frontmatter.parse(PUBLISHED + HEAD + "---\nbody\n", "x", kind="piece")
    assert "mark" not in meta and "disclosure" not in meta


def test_what_a_page_already_declares_is_accepted_and_kept(corpus):
    """Nobody's earlier decision is deleted while the scheme is rethought."""
    declared = [e for e in corpus.every_page() if e.meta.get("mark")]
    assert len(declared) >= 1
    meta, _ = frontmatter.parse(
        PUBLISHED + HEAD + "mark: ai-assisted\ndisclosure: [prose]\n---\nbody\n", "x", kind="piece")
    assert meta["mark"] == "ai-assisted" and meta["disclosure"] == ["prose"]


def test_the_switch_restores_the_mark_and_the_requirement(monkeypatch):
    assert chrome.mark("no-ai") == ""
    monkeypatch.setattr(spec, "MARKS_SHOWN", True)
    assert spec.MARK_LABELS["no-ai"] in chrome.mark("no-ai")
    with pytest.raises(frontmatter.FrontMatterError, match="required to publish"):
        frontmatter.parse(PUBLISHED + HEAD + "---\nbody\n", "x", kind="piece")
