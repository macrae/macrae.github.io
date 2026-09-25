"""The landing page's doors, and what an essay hands a stranger.

Both exist because of measured gaps: the home page opened on a bare "Recent
writing" heading with the gallery not linked from it at all, and an essay ended
with tag pills, a provenance note and the exit -- eleven published essays, eleven
dead ends for anyone arriving from a search result or a shared link.
"""

import dataclasses

import pytest

from sitegen import content, gallery, render, spec


def _entry(slug, date, category=None, tags=(), kind="essay"):
    return content.Entry(
        slug=slug, kind=kind, body="b", directory=None,
        meta={"title": slug, "slug": slug, "date": date, "status": "published",
              "summary": "s", "category": category, "tags": list(tags),
              "disclosure": []})


# --------------------------------------------------------------------- doors

def test_there_are_three_doors_and_each_resolves(corpus):
    html = render._doors(corpus)
    for kind in ("writing", "projects", "gallery"):
        assert f'href="{spec.url_for(kind)}"' in html, f"no door to {kind}"
    assert html.count('class="sm-door"') == 3


def test_the_gallery_is_reachable_from_the_landing_page(corpus):
    """The regression this was built for. The gallery used to be reachable only
    through the nav, on a page that was otherwise text lists."""
    html = render.render_home(corpus)
    assert spec.url_for("gallery") in html


def test_the_door_counts_are_computed_not_written(corpus):
    """A hand-written "11 essays" goes stale the first time one is published,
    and nothing else on the site renders that number to contradict it."""
    html = render._doors(corpus)
    assert f"{len(corpus.essays)} essays" in html

    fewer = dataclasses.replace(corpus, essays=corpus.essays[:3])
    assert "3 essays" in render._doors(fewer)

    one = dataclasses.replace(corpus, projects=corpus.projects[:1])
    assert "1 project" in render._doors(one)
    assert "1 projects" not in render._doors(one), "no naive pluralisation"


def test_the_gallery_door_agrees_with_the_gallery_page(corpus):
    """A door promising more pictures than the page behind it holds is a door
    that lies. The archive has ~2,400 images; this must report the PUBLISHED
    count, which is what the gallery page shows."""
    published = len(gallery.load())
    assert f"{published} image" in render._doors(corpus)


def test_the_writing_door_names_at_most_three_categories(corpus):
    """All five is every category in the vocabulary, which describes nothing."""
    html = render._doors(corpus)
    named = sum(1 for c in spec.CATEGORY_LABELS.values()
                if c.lower() in html.split("Things built")[0])
    assert 1 <= named <= 3, f"{named} categories named"


# ----------------------------------------------------------------- read next

def test_read_next_prefers_a_shared_tag_over_recency(corpus):
    """The four comics essays are one project presented as four posts. A shared
    tag should pull them together ahead of whatever is merely newest."""
    entry = next(e for e in corpus.essays
                 if e.slug == "restoration-of-original-drawings-from-comic-book-covers")
    html = render._read_next(corpus, entry)
    assert "ComicsNet" in html
    newest = corpus.essays[0]
    if "comics" not in newest.tags and newest.slug != entry.slug:
        assert newest.title not in html, (
            "recency outranked a shared tag; the scoring is inverted")


def test_read_next_never_links_to_itself(corpus):
    checked = 0
    for entry in corpus.essays:
        assert f'href="{entry.url}"' not in render._read_next(corpus, entry)
        checked += 1
    assert checked >= 12


def test_read_next_ordering_is_total(corpus):
    """Two candidates with the same score AND the same date must still order the
    same way on every machine, or the byte-identical rebuild fails on a tie. The
    slug is the final key."""
    subject = _entry("subject", "2020-01-01", "mathematics", ["proof"])
    twin_b = _entry("bravo", "2021-06-01", "culture", [])
    twin_a = _entry("alpha", "2021-06-01", "culture", [])
    c = content.Corpus(essays=(subject, twin_b, twin_a))
    html = render._read_next(c, subject)
    assert html.index("alpha") < html.index("bravo"), "the tie-break is not the slug"


def test_read_next_degrades_when_there_is_nothing_to_offer():
    """A test must not depend on how much has been curated. With one essay there
    is no more reading, and the block must be absent rather than empty."""
    only = _entry("only", "2020-01-01", "mathematics", ["proof"])
    assert render._read_next(content.Corpus(essays=(only,)), only) == ""

    pair = _entry("other", "2019-01-01", "culture", [])
    html = render._read_next(content.Corpus(essays=(only, pair)), only)
    assert html.count("<li>") == 1, "asked for 3, offered 1, must render 1"


# -------------------------------------------------------------------- byline

def test_the_byline_comes_from_the_about_page(corpus):
    """One bio, in one file. A bio pasted into a template is a bio that gets
    updated in one place and not the other."""
    bio = corpus.about.meta.get("bio")
    assert bio, "the About page carries no `bio`"
    html = render.render_essay(corpus, corpus.essays[0])
    assert bio in html

    changed = dataclasses.replace(
        corpus, about=dataclasses.replace(
            corpus.about, meta={**corpus.about.meta, "bio": "Someone else."}))
    assert "Someone else." in render.render_essay(changed, changed.essays[0])


def test_no_bio_means_no_byline(corpus):
    """Absent is absent: an empty bordered box is worse than nothing."""
    meta = {k: v for k, v in corpus.about.meta.items() if k != "bio"}
    stripped = dataclasses.replace(
        corpus, about=dataclasses.replace(corpus.about, meta=meta))
    assert render._byline(stripped) == ""
    assert render._byline(dataclasses.replace(corpus, about=None)) == ""
