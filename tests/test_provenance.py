"""The provenance mark, held to the evidence rather than to good intentions.

Every published item says how it was made, in one mark beside its title. A
claim kept only in prose is one a reader has to take on trust, so these tests
check the declarations against the repository: the gallery's own record of
where each image came from, and Midjourney's download filenames.
"""

import dataclasses
import json
import pathlib
import re

import pytest

from sitegen import chrome, content, frontmatter, render, spec

ROOT = pathlib.Path(__file__).resolve().parent.parent
POSTS = ROOT / "content" / "posts"

BASE = ("---\ntitle: T\nslug: s\ndate: 2026-01-01\nstatus: published\n"
        "summary: S\ncategory: mathematics\ntags: [proof]\n")


def _head(kind):
    """A published piece also needs a subtitle; nothing else may carry one."""
    return "subtitle: S\n" if kind == "piece" else ""


def _published(corpus):
    return [e for e in corpus.all_entries if e.status == "published"]


def _render(corpus, entry):
    return (render.render_essay(corpus, entry) if entry.kind == "essay"
            else render.render_piece(corpus, entry))


# ----------------------------------------------------- the field, and the gate

def test_every_published_page_declares(corpus):
    """Absence must never mean "all human". A page nobody thought about would
    otherwise carry the strongest claim on the site by default."""
    checked = 0
    for entry in _published(corpus):
        assert entry.meta.get("mark") in spec.AUTHORED_MARKS, (
            f"{entry.slug} carries no mark")
        assert isinstance(entry.meta.get("disclosure"), list), (
            f"{entry.slug} declares nothing")
        for value in entry.meta["disclosure"]:
            assert value in spec.DISCLOSURES, f"{entry.slug}: {value!r}"
        checked += 1
    assert checked == len(_published(corpus)) >= 1


@pytest.mark.needs_marks
@pytest.mark.parametrize("kind", ["essay", "piece"])
def test_publishing_without_a_mark_is_refused(kind):
    """The gate, driven through the production parser, on every authored kind."""
    with pytest.raises(frontmatter.FrontMatterError, match="'mark' is required"):
        frontmatter.parse(BASE + _head(kind) + "disclosure: []\n---\nbody\n", kind=kind)
    meta, _ = frontmatter.parse(
        BASE + _head(kind) + "disclosure: []\nmark: no-ai\n---\nbody\n", kind=kind)
    assert meta["mark"] == "no-ai"


@pytest.mark.needs_marks
def test_publishing_without_a_declaration_is_refused():
    with pytest.raises(frontmatter.FrontMatterError, match="disclosure"):
        frontmatter.parse(BASE + "mark: no-ai\n---\nbody\n", kind="essay")
    # An explicit empty list IS an answer, and must be accepted.
    meta, _ = frontmatter.parse(
        BASE + "mark: no-ai\ndisclosure: []\n---\nbody\n", kind="essay")
    assert meta["disclosure"] == []


def test_an_unknown_value_is_refused():
    with pytest.raises(frontmatter.FrontMatterError, match="not in spec.DISCLOSURES"):
        frontmatter.parse(BASE + "mark: no-ai\ndisclosure: [entirely]\n---\nb\n")
    with pytest.raises(frontmatter.FrontMatterError, match="not in spec.MARKS"):
        frontmatter.parse(BASE + "mark: handmade\ndisclosure: []\n---\nb\n")


@pytest.mark.parametrize("mark, disclosure, why", [
    ("no-ai",       "[prose]",         "lists `prose`"),
    ("typewritten", "[prose, images]", "lists `prose`"),
    ("ai-assisted", "[]",              "does not"),
    ("ai-assisted", "[summary, code]", "does not"),
])
def test_a_mark_that_disagrees_with_its_evidence_is_refused(mark, disclosure, why):
    """THE MARK IS THE CLAIM AND `disclosure` IS THE RECORD. A page may not
    claim more than its record (`no-ai` over model-drafted prose) nor confess
    less (`ai-assisted` with nothing listed as assisted)."""
    with pytest.raises(frontmatter.FrontMatterError, match=why):
        frontmatter.parse(
            BASE + f"mark: {mark}\ndisclosure: {disclosure}\n---\nb\n")


@pytest.mark.parametrize("mark, disclosure", [
    ("no-ai", "[]"), ("no-ai", "[summary, images]"), ("typewritten", "[]"),
    ("ai-assisted", "[prose]"), ("ai-assisted", "[prose, code]"),
])
def test_a_mark_that_agrees_with_its_evidence_is_accepted(mark, disclosure):
    meta, _ = frontmatter.parse(
        BASE + f"mark: {mark}\ndisclosure: {disclosure}\n---\nb\n")
    assert meta["mark"] == mark


def test_an_authored_page_cannot_be_marked_ai_generated():
    """That mark promises the prompt is shown and the tool named. Front matter
    has nowhere to hold either, so the promise could not be kept."""
    with pytest.raises(frontmatter.FrontMatterError, match="cannot be marked"):
        frontmatter.parse(BASE + "mark: ai-generated\ndisclosure: []\n---\nb\n")


# ------------------------------------------- the declaration, held to evidence

def test_an_essay_holding_midjourney_downloads_declares_images(corpus):
    """Midjourney names a download `<user>_<prompt>_<uuid>`, so the filename
    is evidence on its own, which is how `forecazol` was found."""
    checked = 0
    for d in sorted(POSTS.iterdir()):
        if not d.is_dir():
            continue
        if not any(f.name.startswith("sdotmac_")
                   for sub in ("media", "fig") if (d / sub).is_dir()
                   for f in (d / sub).iterdir()):
            continue
        # Read from the file, not the corpus: an ARCHIVED essay is in no
        # corpus, and its declaration must still be true.
        meta, _ = frontmatter.load(d / "index.md")
        assert "images" in meta.get("disclosure", []), (
            f"{d.name} holds Midjourney downloads but does not declare `images`")
        checked += 1
    assert checked >= 1, "no essay with Midjourney filenames was found"


# ------------------------------------------------------------- what is rendered

@pytest.mark.needs_marks
def test_the_mark_sits_with_the_title_on_every_authored_page(corpus):
    """In the line directly under the <h1>, not at the foot of the article
    where it used to be a note after the tags."""
    checked = 0
    for entry in _published(corpus):
        html = _render(corpus, entry)
        m = re.search(r'</h1><p class="sm-dateline">(.*?)</p>', html, re.S)
        assert m, f"{entry.slug}: nothing directly under the title"
        assert f'data-mark="{entry.meta["mark"]}"' in m.group(1), (
            f"{entry.slug}: the line under the title does not carry its mark")
        assert spec.MARK_LABELS[entry.meta["mark"]] in m.group(1)
        assert html.count('class="sm-mark"') == 1, (
            f"{entry.slug}: the mark is on the page more than once")
        checked += 1
    assert checked == len(_published(corpus)) >= 1


@pytest.mark.needs_marks
def test_a_mark_qualifies_only_what_a_reader_can_see():
    """Generated images and assisted code are on the page, so the mark says so.
    A flagged summary is hidden and `prose` IS the mark; neither adds words."""
    html = chrome.mark("no-ai", ["summary", "images", "code"])
    assert "Written without AI, images AI-generated, code AI-assisted" in html
    assert "summary" not in html.lower()
    assert chrome.mark("ai-assisted", ["prose"]).count(",") == 0


@pytest.mark.needs_marks
def test_the_mark_links_to_the_standing_piece_once_it_exists(corpus, monkeypatch):
    """Plain text until Sean has written that piece; a link from then on."""
    if spec.PROVENANCE_PIECE is None:
        assert "<a " not in chrome.mark("no-ai")
    else:
        piece = corpus.find(spec.PROVENANCE_PIECE)
        assert piece is not None and piece.kind == "piece" and piece.published, (
            f"spec.PROVENANCE_PIECE names {spec.PROVENANCE_PIECE!r}, which is "
            "not a published piece -- every mark on the site links to it")
    monkeypatch.setattr(spec, "PROVENANCE_PIECE", "how-this-site-uses-ai")
    assert 'href="/pieces/how-this-site-uses-ai/"' in chrome.mark("no-ai")


# ------------------------------------------------- a model-drafted summary

def _flagged(corpus):
    return [e for e in corpus.all_entries
            if e.published and "summary" in e.meta.get("disclosure", ())
            and e.meta.get("summary")]


def test_a_model_drafted_summary_is_shown_nowhere(released, site):
    """THE LOAD-BEARING ONE. The migrated essays carry `mark: no-ai` and a
    summary a model drafted. Shown as the lede, in a list, or in a <meta> tag,
    that sentence would make the mark false. So it must be in NO file the
    build writes -- searched as bytes, in both its raw and its escaped form,
    because a description lands in an attribute and a lede in text."""
    flagged = _flagged(released)
    needles = []
    for entry in flagged:
        text = entry.meta["summary"]
        needles += [(entry.slug, text.encode("utf-8")),
                    (entry.slug, chrome.esc(text).encode("utf-8"))]
    searched = 0
    for path, blob in site.items():
        if not path.endswith((".html", ".xml", ".txt", ".json")):
            continue
        for slug, needle in needles:
            assert needle not in blob, (
                f"{path} shows the model-drafted summary of {slug}")
        searched += 1
    assert flagged, ("no essay is flagged `summary` any more -- if they were "
                     "all rewritten by hand, delete this guard; if the flag "
                     "was dropped without rewriting, the mark is now false")
    assert searched >= len(released.all_entries)


def test_a_summary_its_author_wrote_is_shown(corpus):
    """The other half: taking the flag off is all it takes to bring one back."""
    entry = corpus.essays[0]
    own = dataclasses.replace(entry, meta={
        **entry.meta, "summary": "A sentence its author wrote.", "disclosure": []})
    assert render.shown_summary(own) == "A sentence its author wrote."
    html = render.render_essay(corpus, own)
    assert '<p class="sm-lede">A sentence its author wrote.</p>' in html
    assert 'name="description" content="A sentence its author wrote."' in html
    assert "A sentence its author wrote." in render._entry_row(own)

    flagged = dataclasses.replace(own, meta={**own.meta, "disclosure": ["summary"]})
    assert render.shown_summary(flagged) == ""
    assert "sm-lede" not in render.render_essay(corpus, flagged)


# ------------------------------------------------- the landing page's own claim

@pytest.mark.needs_marks
def test_the_landing_page_marks_its_introduction(corpus):
    home = corpus.fragments["home"]
    assert home.meta.get("mark") in spec.AUTHORED_MARKS
    html = render.render_home(corpus)
    intro = html.index('class="sm-prose sm-intro"')
    mark = html.index(f'data-mark="{home.meta["mark"]}"')
    after = html.index("</main>")
    assert intro < mark < after, "the mark is not with the introduction"


def test_a_fragment_that_declares_nothing_gets_no_mark(corpus):
    """Silence must not be promoted into a claim."""
    quiet = content.Fragment(meta={}, body="hello")
    stripped = dataclasses.replace(corpus, fragments={"home": quiet})
    html = render.render_home(stripped)
    assert "hello" in html
    # The pieces listed under the introduction carry their own marks; the
    # claim here is about the introduction, which ends where they begin.
    intro = html.split('class="sm-featured"')[0]
    assert intro != html, "no list of work follows the introduction"
    assert "sm-intro-mark" not in intro and "data-mark" not in intro


def test_a_fragment_may_declare_only_its_provenance_and_its_slots():
    """A fragment is a block inside a generated page, not a page. Letting it set
    `title` or `noindex` would make it pretend otherwise."""
    keys = content.FRAGMENT_KEYS
    assert keys == {"disclosure", "mark", "featured", "portrait", "portrait_alt",
                    "banner", "banner_alt", "banner_focus", "emblem", "intro"}
    with pytest.raises(frontmatter.FrontMatterError, match="may only declare"):
        frontmatter.parse_keys("---\ntitle: Nope\n---\nbody\n", "f", keys)
    meta, body = frontmatter.parse_keys(
        "---\ndisclosure: []\nmark: no-ai\n---\nb\n", "f", keys)
    assert meta["disclosure"] == [] and meta["mark"] == "no-ai" and body.strip() == "b"

    # No front matter at all is legal, and declares nothing.
    meta, body = frontmatter.parse_keys("plain text\n", "f", keys)
    assert meta == {} and body == "plain text\n"


def test_a_fragment_cannot_be_marked_ai_generated(tmp_path):
    path = tmp_path / "home.md"
    path.write_text("---\nmark: ai-generated\n---\nhi\n", encoding="utf-8")
    with pytest.raises(content.ContentError, match="not one an authored block"):
        content._fragment(path)
