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


def test_the_featured_slots_are_the_ones_set_by_hand(released, site):
    """`featured:` in fragments/home.md, in that order, each a page the build
    writes."""
    want = released.fragments["home"].meta.get("featured", [])
    assert want, "nothing is featured; the landing page leads with nothing"
    picks = render.featured(released)
    assert [e.slug for e in picks] == want
    html = site["index.html"].decode("utf-8")
    block = html.split('class="sm-featured"')[1].split("</ul>")[0]
    last = -1
    for entry in picks:
        assert entry.output_path in site, f"{entry.slug} is featured and not built"
        at = block.find(f'href="{entry.url}"')
        assert at > last, f"{entry.slug} is missing from the slots or out of order"
        last = at


def test_a_featured_slug_that_is_not_released_fails_the_build(released):
    """The slot is set by hand, so a renamed or withdrawn piece would otherwise
    leave the landing page quietly featuring nothing."""
    with pytest.raises(content.ContentError, match="no-such-piece"):
        render.render_home(_with_featured(released, ["no-such-piece"]))
    # A real essay is a legal choice, and so is choosing nothing.
    essay = released.essays[0]
    assert f'href="{essay.url}"' in render.render_home(
        _with_featured(released, [essay.slug]))
    assert "sm-featured" not in render.render_home(_with_featured(released, []))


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
    assert f'<a href="{spec.url_for("gallery")}">Gallery</a>' in html


def test_work_never_lists_staged_work(corpus, released, site):
    html = site["work/index.html"].decode("utf-8")
    for entry in corpus.all_entries:
        if not entry.published:
            assert f'href="{entry.url}"' not in html, f"{entry.slug} leaked"


def test_the_gallery_row_agrees_with_the_gallery_page(corpus):
    """A row promising more pictures than the page behind it holds is a row
    that lies. The archive has ~2,400 images; this must report the PUBLISHED
    count, which is what the gallery page shows."""
    published = len(gallery.load())
    row = render._gallery_row()
    assert f"{published} image" in row
    assert 'data-mark="ai-generated"' in row


def test_work_says_nothing_about_what_is_finished(site):
    """P6: finished and unfinished pieces sit side by side with no label."""
    html = site["work/index.html"].decode("utf-8").lower()
    main = html.split("<main")[1].split("</main>")[0]
    for word in ("in progress", "work in progress", "finished", "draft", "status"):
        assert word not in main, f"Work labels something {word!r}"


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


def test_the_landing_page_shows_six_pictures_that_resolve(corpus):
    """Six pictures, one per theme, each a link to a page the build writes, and
    the same six on every build."""
    import re
    from sitegen import build
    pages = build.plan(corpus)
    html = pages["index.html"].decode("utf-8")
    hrefs = re.findall(r'<a class="sm-strip-tile" href="([^"]+)"', html)
    assert len(hrefs) == render.STRIP_SIZE
    themes = []
    for href in hrefs:
        assert href.strip("/") + "/index.html" in pages, f"{href} is not built"
        slug = href.strip("/").split("/")[-1]
        image = next(i for i in gallery.load() if gallery.slug_for(i) == slug)
        themes.append(image["theme"])
    assert len(set(themes)) == len(themes), "two strip pictures share a theme"
    assert render.strip_pick(gallery.load()) == render.strip_pick(gallery.load())


def test_strip_pick_is_one_newest_per_biggest_theme():
    imgs = [{"theme": t, "date": d, "file": f"{n}.webp"} for n, (t, d) in enumerate([
        ("a", "2024-03-03"), ("b", "2024-03-02"), ("a", "2024-03-01"),
        ("c", "2024-02-01"), ("b", "2024-01-01"), ("unsorted", "2024-05-01"),
        ("a", "2023-01-01")])]
    picks = render.strip_pick(imgs, size=2)
    assert [(i["theme"], i["date"]) for i in picks] == [("a", "2024-03-03"), ("b", "2024-03-02")]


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
    assert f'<a href="{spec.url_for("gallery")}">Gallery</a>' in html
