"""The landing page, the Work list, and what an essay hands a stranger.

The landing page says whose site this is and shows what he chose to show
first. Work lists every released piece. An essay ends with more reading rather
than the exit -- and with nothing about its author.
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


# ------------------------------------------------------------------ featured

def _with_featured(corpus, slugs):
    home = corpus.fragments["home"]
    return dataclasses.replace(corpus, fragments={
        **corpus.fragments,
        "home": dataclasses.replace(home, meta={**home.meta, "featured": slugs})})


def test_every_released_piece_is_on_the_landing_page_without_being_listed(released, site):
    """Nobody edits a list to surface a piece. The pinned ones lead, in the
    order `featured:` gives; every other piece in the build follows, newest
    first. Prove it by dropping the `picks.extend` line in render.featured."""
    pinned = released.fragments["home"].meta.get("featured", [])
    picks = render.featured(released)
    slugs = [e.slug for e in picks]
    assert slugs[:len(pinned)] == pinned
    rest = [p.slug for p in released.pieces if p.slug not in pinned]
    assert slugs[len(pinned):] == rest
    assert {p.slug for p in released.pieces} <= set(slugs)
    html = site["index.html"].decode("utf-8")
    block = html.split('class="sm-featured"')[1].split("</ul>")[0]
    last = -1
    for entry in picks:
        assert entry.output_path in site, f"{entry.slug} is on the landing page and not built"
        at = block.find(f'href="{entry.url}"')
        assert at > last, f"{entry.slug} is missing from the landing page or out of order"
        last = at
    assert len(picks) == len(set(slugs)) >= 1


def test_a_piece_added_to_the_corpus_appears_with_no_other_change(released):
    new = _entry("brand-new", "2030-01-01", kind="piece")
    grown = dataclasses.replace(released, pieces=(new,) + tuple(released.pieces))
    assert f'href="{new.url}"' in render.render_home(grown)


def test_a_pinned_slug_that_is_not_released_fails_the_build(released):
    """A pin is set by hand, so a renamed or withdrawn piece would otherwise
    drop off the top of the landing page quietly."""
    with pytest.raises(content.ContentError, match="no-such-piece"):
        render.render_home(_with_featured(released, ["no-such-piece"]))
    # A real essay is a legal pin, and it leads.
    essay = released.essays[0]
    html = render.render_home(_with_featured(released, [essay.slug]))
    assert f'href="{essay.url}"' in html
    # Pinning nothing still shows every piece.
    bare = render.render_home(_with_featured(released, []))
    for piece in released.pieces:
        assert f'href="{piece.url}"' in bare
    assert len(released.pieces) >= 1


def test_a_staged_piece_cannot_be_featured(corpus, released):
    """`corpus` holds staged work too; the deployed site must refuse it."""
    hidden = [e for e in corpus.all_entries if not e.published]
    if not hidden:
        pytest.skip("nothing is staged or archived right now")
    with pytest.raises(content.ContentError):
        render.render_home(_with_featured(released, [hidden[0].slug]))


def test_the_gallery_is_reachable_from_the_landing_page(corpus):
    """The regression this was built for. The gallery used to be reachable only
    through the nav, on a page that was otherwise text lists."""
    html = render.render_home(corpus)
    assert spec.url_for("gallery") in html


# ---------------------------------------------------------------------- work

def test_work_lists_every_released_entry_and_the_gallery(released, site):
    """S5: Work lists every released piece. Completeness against the corpus,
    not a floor -- the count changes every time something is released."""
    html = site["work/index.html"].decode("utf-8")
    checked = 0
    for entry in released.all_entries:
        assert f'<a href="{entry.url}">' in html, f"{entry.slug} is not on Work"
        checked += 1
    assert checked == len(released.all_entries) >= 1
    assert f'<a href="{spec.url_for("gallery")}">{spec.GALLERY_NAME}</a>' in html


def test_work_never_lists_staged_work(corpus, released, site):
    html = site["work/index.html"].decode("utf-8")
    for entry in corpus.all_entries:
        if not entry.published:
            assert f'href="{entry.url}"' not in html, f"{entry.slug} leaked"


@pytest.mark.needs_marks
def test_the_gallery_row_gives_no_count(corpus):
    """The page it opens shows one picture and never says how many there are.
    A row that did would be the first thing to tell a visitor the size of what
    they are not being shown."""
    row = render._gallery_row()
    assert f'<a href="{spec.url_for("gallery")}">{spec.GALLERY_NAME}</a>' in row
    assert ">Gallery<" not in row
    assert 'data-mark="ai-generated"' in row
    import re
    assert not re.search(r"\d", re.sub(r"<[^>]+>", " ", row)), (
        "the Work row counts the gallery")


def test_work_says_nothing_about_what_is_finished(site):
    """P6: finished and unfinished pieces sit side by side with no label."""
    html = site["work/index.html"].decode("utf-8").lower()
    main = html.split("<main")[1].split("</main>")[0]
    for word in ("in progress", "work in progress", "finished", "draft", "status"):
        assert word not in main, f"Work labels something {word!r}"


# ----------------------------------------------------------------- read next

def test_read_next_prefers_a_shared_tag_over_recency():
    """An essay that shares a tag is offered ahead of whatever is merely
    newest. (This was held on the four comics essays until they became
    chapters of one piece; it is held on its own corpus now.)"""
    subject = _entry("subject", "2020-01-01", "mathematics", ["comics"])
    related = _entry("related", "2019-01-01", "culture", ["comics"])
    newest = _entry("newest", "2025-01-01", "culture", [])
    newer = _entry("newer", "2024-01-01", "culture", [])
    c = content.Corpus(essays=(newest, newer, subject, related))
    html = render._read_next(c, subject)
    assert f'href="{related.url}"' in html
    if f'href="{newest.url}"' in html:
        assert html.index(f'href="{related.url}"') < html.index(f'href="{newest.url}"'), (
            "recency outranked a shared tag; the scoring is inverted")


def test_read_next_never_links_to_itself(corpus):
    checked = 0
    for entry in corpus.essays:
        assert f'href="{entry.url}"' not in render._read_next(corpus, entry)
        checked += 1
    # Not a fixed number: essays are dropped and added, and a floor of twelve
    # failed the day one was removed.
    assert checked == len(corpus.essays) >= 2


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


# -------------------------------------------------- nothing about the author

BIOGRAPHY = ("sm-byline", "More about me", "sm-standfirst")


def test_an_essay_ends_without_a_byline(released):
    """It printed one line about the author under every essay, home town
    included, read off an About page. Neither exists now."""
    checked = 0
    for entry in released.essays:
        html = render.render_essay(released, entry)
        for trace in BIOGRAPHY:
            assert trace not in html, f"{entry.slug} still carries {trace!r}"
        checked += 1
    assert checked == len(released.essays) >= 1


def test_the_landing_page_has_one_h1(corpus):
    html = render.render_home(corpus)
    assert html.count("<h1 ") == 1
    assert f'<h1 class="sm-title sm-home-title">{spec.AUTHOR}</h1>' in html
    for trace in BIOGRAPHY:
        assert trace not in html


def test_the_landing_page_shows_no_gallery_pictures(released, site):
    """There was a strip of six thumbnails here. Six pictures in a row is a
    small grid, and the gallery is one picture at a time."""
    html = site["index.html"].decode("utf-8")
    assert "/gallery/images/" not in html
    assert "sm-strip" not in html
    assert "sm-strip" not in site["site.css"].decode("utf-8")


def test_the_nav_is_one_link_and_never_a_departure(site):
    """Home is the wordmark; Work is everything else. No link in the site's
    navigation leaves the site."""
    html = render.chrome.nav("work")
    nav = html.split('<nav class="sm-nav"')[1].split("</nav>")[0]
    assert nav.count("<a ") == len(spec.NAV) == 1
    assert f'href="{spec.url_for("work")}" aria-current="page"' in nav
    assert "sm-depart" not in nav
    for _, _, kind, target in spec.NAV:
        assert spec.path_for(target) in site, f"the nav links to {target}, unbuilt"


def test_the_404_page_offers_work_and_the_gallery(corpus):
    html = render.render_404(corpus)
    assert f'<a href="{spec.url_for("work")}">All work</a>' in html
    assert f'<a href="{spec.url_for("gallery")}">{spec.GALLERY_NAME}</a>' in html


# ------------------------------------------------------------------ the portrait

def _home_with(corpus, **meta):
    home = corpus.fragments["home"]
    return dataclasses.replace(corpus, fragments={
        **corpus.fragments,
        "home": dataclasses.replace(home, meta={**home.meta, **meta})})


def test_no_portrait_means_no_figure_and_no_placeholder(corpus):
    """The page waits for the photograph. Until fragments/home.md names one
    there is nothing where it will go."""
    bare = _home_with(corpus)
    bare.fragments["home"].meta.pop("portrait", None)
    html = render.render_home(bare)
    assert "sm-portrait" not in html


def test_the_portrait_leads_the_page_with_its_size_and_its_words(corpus):
    """First thing on the page, above the name; dimensions read from the file
    so the text does not jump as it loads; never lazy, because it is the first
    screen. Any committed image stands in for the photograph here."""
    from sitegen import _imgsize, chrome
    name = "share-default.png"
    w, h = _imgsize.size(content.ASSETS / name)
    html = render.render_home(_home_with(
        corpus, portrait=name, portrait_alt="Sean, in black & white."))
    main = html.split("<main")[1]
    assert main.index('class="sm-portrait"') < main.index("<h1 ")
    tag = main.split('class="sm-portrait">')[1].split(">")[0]
    assert f'src="/assets/{name}"' in tag
    assert f'width="{w}" height="{h}"' in tag
    assert f'alt="{chrome.esc("Sean, in black & white.")}"' in tag
    assert "loading=" not in tag, "the first image on the page is lazy"


def test_a_portrait_must_exist_and_must_be_described(tmp_path):
    def frag(text):
        path = tmp_path / "home.md"
        path.write_text(text, encoding="utf-8")
        return content._fragment(path)

    with pytest.raises(content.ContentError, match="not a file under"):
        frag("---\nportrait: no-such-photo.webp\nportrait_alt: x\n---\nhi\n")
    with pytest.raises(content.ContentError, match="needs `portrait_alt`"):
        frag("---\nportrait: share-default.png\n---\nhi\n")
    with pytest.raises(content.ContentError, match="with no `portrait`"):
        frag("---\nportrait_alt: words\n---\nhi\n")
    ok = frag("---\nportrait: share-default.png\nportrait_alt: words\n---\nhi\n")
    assert ok.meta["portrait"] == "share-default.png"

    other = tmp_path / "work.md"
    other.write_text("---\nportrait: share-default.png\nportrait_alt: w\n---\nhi\n",
                     encoding="utf-8")
    with pytest.raises(content.ContentError, match="legal only in home.md"):
        content._fragment(other)
