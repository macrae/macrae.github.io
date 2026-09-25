"""The AI disclosure, held to the evidence rather than to good intentions.

The About page promises that the essays are typed by hand and the generated work
is labelled. A promise kept only in prose is one a reader has to take on trust,
so these tests check the declarations against the repository: the gallery's own
record of where each image came from, and Midjourney's download filenames.
"""

import json
import pathlib
import re

import pytest

from sitegen import content, frontmatter, gallery, render, spec

ROOT = pathlib.Path(__file__).resolve().parent.parent
POSTS = ROOT / "content" / "posts"


def _authored(corpus):
    return list(corpus.essays) + list(corpus.projects) + (
        [corpus.about] if corpus.about else [])


# ----------------------------------------------------- the field, and the gate

def test_every_published_page_declares(corpus):
    """Absence must never mean "all human". A page nobody thought about would
    otherwise carry the strongest claim on the site by default."""
    checked = 0
    for entry in _authored(corpus):
        if entry.status != "published":
            continue
        assert "disclosure" in entry.meta, f"{entry.slug} declares nothing"
        assert isinstance(entry.meta["disclosure"], list)
        for value in entry.meta["disclosure"]:
            assert value in spec.DISCLOSURES, f"{entry.slug}: {value!r}"
        checked += 1
    assert checked >= 12, f"only {checked} published pages checked"


def test_publishing_without_a_declaration_is_refused():
    """The gate, driven through the production parser."""
    base = ("---\ntitle: T\nslug: s\ndate: 2026-01-01\nstatus: published\n"
            "summary: S\ncategory: mathematics\ntags: [proof]\n")
    with pytest.raises(frontmatter.FrontMatterError, match="disclosure"):
        frontmatter.parse(base + "---\nbody\n", kind="essay")
    # An explicit empty list IS an answer, and must be accepted.
    meta, _ = frontmatter.parse(base + "disclosure: []\n---\nbody\n", kind="essay")
    assert meta["disclosure"] == []


def test_an_unknown_disclosure_value_is_refused():
    base = ("---\ntitle: T\nslug: s\ndate: 2026-01-01\nstatus: published\n"
            "summary: S\ncategory: mathematics\ntags: [proof]\n"
            "disclosure: [entirely]\n---\nbody\n")
    with pytest.raises(frontmatter.FrontMatterError, match="not in spec.DISCLOSURES"):
        frontmatter.parse(base, kind="essay")


# ------------------------------------------- the declaration, held to evidence

def test_an_essay_whose_media_fed_the_gallery_declares_images(corpus):
    """THE LOAD-BEARING TEST. content/gallery/index.json records the file each
    image was ingested FROM, so the repository already knows which essays hold
    generated work. An essay that contributed to the gallery and does not say so
    is the exact failure the disclosure exists to prevent, and nobody would ever
    notice it by reading."""
    index = json.loads((ROOT / "content" / "gallery" / "index.json").read_text())
    rows = list(index.values()) if all(isinstance(v, dict) for v in index.values()) \
        else index["images"]
    by_slug = {}
    for row in rows:
        m = re.match(r"content/posts/([^/]+)/", row.get("source") or "")
        if m:
            by_slug.setdefault(m.group(1), 0)
            by_slug[m.group(1)] += 1
    assert by_slug, "no gallery image records an essay source — has the schema changed?"

    entries = {e.slug: e for e in corpus.essays}
    checked = 0
    for slug, count in by_slug.items():
        entry = entries.get(slug)
        if entry is None:
            continue
        assert "images" in entry.meta.get("disclosure", []), (
            f"{slug} contributed {count} image(s) to the gallery but does not "
            f"declare `images`")
        checked += 1
    assert checked >= 1, "no essay was actually checked"


def test_an_essay_holding_midjourney_downloads_declares_images(corpus):
    """A second, independent channel. Midjourney names a download
    `<user>_<prompt>_<uuid>`, so the filename is evidence on its own — it catches
    an essay whose images were never ingested into the gallery at all, which is
    how `forecazol` was found."""
    entries = {e.slug: e for e in corpus.essays}
    checked = 0
    for d in sorted(POSTS.iterdir()):
        if not d.is_dir():
            continue
        if not any(f.name.startswith("sdotmac_")
                   for sub in ("media", "fig") if (d / sub).is_dir()
                   for f in (d / sub).iterdir()):
            continue
        entry = entries.get(d.name)
        assert entry is not None, d.name
        assert "images" in entry.meta.get("disclosure", []), (
            f"{d.name} holds Midjourney downloads but does not declare `images`")
        checked += 1
    assert checked >= 1, "no essay with Midjourney filenames was found"


# ------------------------------------------------------------- what is rendered

def test_the_note_renders_on_every_authored_page(corpus):
    checked = 0
    for entry in _authored(corpus):
        if entry.status != "published":
            continue
        html = (render.render_essay(corpus, entry) if entry.kind == "essay"
                else render.render_about(corpus) if entry.kind == "about"
                else render.render_project(corpus, entry))
        assert 'class="sm-disclosure"' in html, f"{entry.slug} renders no note"
        assert spec.DISCLOSURE_ANCHOR in html, f"{entry.slug}: note does not link out"
        checked += 1
    assert checked >= 12


def test_an_empty_declaration_renders_the_claim(corpus):
    """`disclosure: []` must produce the strongest sentence on the site, not
    silence. Silence is indistinguishable from nobody having decided."""
    entry = next(e for e in corpus.essays)
    stub = type(entry)(slug="x", kind="essay", body="b", directory=entry.directory,
                       meta={**entry.meta, "disclosure": []})
    html = render._disclosure(stub)
    assert spec.DISCLOSURE_NONE in html


def test_the_about_page_carries_the_anchor_every_note_links_to(corpus):
    """A cross-page fragment is not something the link checker can verify -- the
    gallery's `#c:` and `#theme:` fragments are JavaScript filter keys, so a
    blanket rule would fire on all of them. Renaming the About heading would
    otherwise break the link on every page, silently."""
    from sitegen import build
    html = build.plan(corpus)["about/index.html"].decode("utf-8")
    assert f'id="{spec.DISCLOSURE_ANCHOR}"' in html, (
        f"no id={spec.DISCLOSURE_ANCHOR!r} on the About page — the heading was "
        f"renamed and every disclosure note now links into nothing")


def test_the_gallery_states_its_provenance_from_the_records(corpus):
    """Derived, not asserted. If a non-generative collection is ever added, the
    sentence must stop claiming everything was machine-generated."""
    images = gallery.load()
    assert "Midjourney" in gallery._provenance(images)

    mixed = [dict(images[0], collection="photographs")] + list(images[1:])
    text = gallery._provenance(mixed)
    assert "Every image here" not in text, (
        "a photograph is in the collection and the page still says everything "
        "was generated")
    assert "the rest were not" in text
