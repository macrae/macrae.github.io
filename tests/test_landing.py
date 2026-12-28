"""The landing page, the Work list, and what an essay hands a stranger.

The landing page says whose site this is and shows what he chose to show
first. Work lists every released piece. An essay ends with more reading rather
than the exit -- and with nothing about its author.
"""

import dataclasses
import re

import pytest

from sitegen import content, design, render, spec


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


def test_the_gallery_is_gone_from_the_site(site):
    """Removed at Sean's word, 12 December 2026: generated pictures read as
    slop. No page, no picture, no link and no name; the old addresses go
    home. Prove it by writing any file under gallery/ in the plan."""
    assert [p for p in site if p.startswith("gallery/")] == []
    assert ("/gallery/", "/", "all") in spec.REDIRECTS
    checked = 0
    for path, data in site.items():
        if not path.endswith(".html"):
            continue
        html = data.decode("utf-8")
        assert 'href="/gallery' not in html and "/gallery/images/" not in html, path
        assert "Midjourney Musings" not in html, path
        checked += 1
    assert checked >= 20


# ---------------------------------------------------------------------- work

def test_work_lists_every_released_entry(released, site):
    """S5: Pieces lists every released piece and Essays every released essay;
    the landing page lists both. Completeness against the corpus, not a floor
    -- the count changes every time something is released."""
    pieces = site["projects/index.html"].decode("utf-8")
    essays = site["writing/index.html"].decode("utf-8")
    home = site["index.html"].decode("utf-8")
    checked = 0
    for entry in released.pieces:
        assert f'<a href="{entry.url}">' in pieces, f"{entry.slug} is not on Pieces"
        assert f'<a href="{entry.url}">' in home, f"{entry.slug} is not on the landing page"
        checked += 1
    for entry in released.essays:
        assert f'<a href="{entry.url}">' in essays, f"{entry.slug} is not on Essays"
        assert f'<a href="{entry.url}">' not in pieces, f"{entry.slug} is on Pieces"
        assert f'<a href="{entry.url}">' in home, f"{entry.slug} is not on the landing page"
        checked += 1
    assert checked == len(released.all_entries) >= 1


def test_landing_lists_pieces_before_essays(site):
    html = site["index.html"].decode("utf-8")
    assert html.index(f'href="{spec.url_for("work")}">') < html.index(f'href="{spec.url_for("essays")}">')


def test_thin_category_filters_are_hidden(released, site):
    """A filter reading "(1)" looks empty (Sean, 15 December 2026)."""
    html = site["writing/index.html"].decode("utf-8")
    shown = [c for c, v in released.by_category().items()
             if len(v) >= spec.CATEGORY_PILLS_MIN]
    assert ("sm-pills" in html) == (len(shown) >= 2)
    for c, v in released.by_category().items():
        if len(v) < spec.CATEGORY_PILLS_MIN:
            assert f'{spec.CATEGORY_LABELS[c]} ({len(v)})' not in html


def test_work_never_lists_staged_work(corpus, released, site):
    html = site["projects/index.html"].decode("utf-8")
    for entry in corpus.all_entries:
        if not entry.published:
            assert f'href="{entry.url}"' not in html, f"{entry.slug} leaked"


def test_work_says_nothing_about_what_is_finished(site):
    """P6: finished and unfinished pieces sit side by side with no label."""
    html = site["projects/index.html"].decode("utf-8").lower()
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
    # His name is the heading's text, whether or not an emblem stands beside it.
    assert re.search(rf'<h1 class="sm-title sm-home-title[^"]*">{spec.AUTHOR}</h1>', html)
    for trace in BIOGRAPHY:
        assert trace not in html


def test_the_nav_is_side_projects_and_writing_and_never_a_departure(site):
    """Home is the first link, then Side projects and Writing (his names for
    them since 28 December 2026; they were Pieces and Essays). No link in the
    site's navigation leaves the site."""
    html = render.chrome.nav("work")
    nav = html.split('<nav class="sm-nav"')[1].split("</nav>")[0]
    assert nav.count("<a ") == len(spec.NAV) == 2
    assert f'href="{spec.url_for("work")}" aria-current="page"' in nav
    assert ">Side projects</a>" in nav and ">Writing</a>" in nav
    for old in ("Work", "Pieces", "Essays"):
        assert old not in nav
    assert "sm-depart" not in nav
    for _, _, kind, target in spec.NAV:
        assert spec.path_for(target) in site, f"the nav links to {target}, unbuilt"


def test_the_404_page_offers_the_side_projects_and_home(corpus):
    html = render.render_404(corpus)
    assert f'<a href="{spec.url_for("work")}">All side projects</a>' in html
    assert f'<a href="{spec.url_for("home")}">Home</a>' in html
    assert "gallery" not in html.split("<main")[1]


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


# ------------------------------------------------------- the opening: the banner
#
# Declared in fragments/home.md, drawn from content/assets/. The tests use
# whatever files are committed as stand-ins, so they hold when Sean swaps the
# pictures, and they strip the keys to prove each one is optional.

OPENING = ("banner", "banner_alt", "banner_focus", "emblem", "intro")
STAND_IN = "share-default.png"


def _without(corpus, *keys):
    bare = _home_with(corpus)
    for key in keys:
        bare.fragments["home"].meta.pop(key, None)
    return bare


def test_with_none_of_the_opening_keys_the_page_is_the_plain_column(corpus):
    """Absent means absent: no stage, no picture, no mask, no entry styling,
    and the name printed as the heading. Prove it by rendering the stage
    whether or not there is a banner."""
    html = render.render_home(_without(corpus, *OPENING))
    for gone in ("sm-stage", "sm-banner", "sm-entry", "sm-has-stage", "sm-emblem", "quiet"):
        assert gone not in html, gone
    assert f'<h1 class="sm-title sm-home-title">{spec.AUTHOR}</h1>' in html
    assert '<main class="sm-trim"' in html


def test_the_landing_page_carries_no_signature(corpus, site):
    """REMOVED ON PURPOSE (Sean, 12 December 2026): a handwritten signature
    on a public page can be copied and used. There is no key for one, no
    file, and no trace in the built site. Prove it by allowing the key."""
    assert "signature" not in content.FRAGMENT_KEYS
    assert not [p for p in site if "signature" in p.lower()]
    html = site["index.html"].decode("utf-8")
    assert "signature" not in html.lower()
    assert not list(content.ASSETS.rglob("*ignature*"))


def test_the_emblem_is_decoration_and_his_name_is_the_heading_in_sight(corpus):
    """A drawing beside the words, painted from the file's alpha. A screen
    reader skips it and reads the heading, which is his name as text AND IN
    SIGHT, with or without the emblem: someone who searched for him has to
    see it (28 December 2026; it was hidden whenever the emblem showed).
    Prove it by dropping aria-hidden, or by putting the quiet class back."""
    from sitegen import _imgsize
    html = render.render_home(_home_with(corpus, emblem=STAND_IN))
    w, h = _imgsize.size(content.ASSETS / STAND_IN)
    assert (f'<span class="sm-emblem" aria-hidden="true" '
            f'style="--sm-emblem:url(/assets/{STAND_IN});aspect-ratio:{w}/{h}"></span>') in html
    assert html.count("<h1") == 1
    assert f'<h1 class="sm-title sm-home-title">{spec.AUTHOR}</h1>' in html
    assert "quiet" not in html and "quiet" not in design.stylesheet()
    # Two children, always: the emblem and the words (a third lands in the
    # emblem's column of the next row).
    hello = html.split('<div class="sm-hello sm-with-emblem">', 1)[1]
    assert hello.startswith('<span class="sm-emblem"')
    assert hello.split("</span>", 1)[1].startswith('<div class="sm-hello-words">')
    assert html.count('class="sm-hello-words"') == 1
    # The header link says where it goes, on every page; it does not print
    # his name (Sean, 12 December 2026).
    head = html.split('<header class="sm-head">', 1)[1].split("</header>", 1)[0]
    assert f'<a class="sm-wordmark" href="{spec.url_for("home")}">Home</a>' in head
    assert spec.AUTHOR not in head
    plain = render.render_home(_without(corpus, "emblem"))
    assert "sm-emblem" not in plain and '<div class="sm-hello">' in plain
    assert f'<h1 class="sm-title sm-home-title">{spec.AUTHOR}</h1>' in plain


def test_a_banner_makes_the_stage_and_is_the_first_paint(corpus):
    """Described, sized from the file, never lazy, and a band of its own
    above the page's column: the hello and the lists are beneath it."""
    html = render.render_home(_home_with(
        _without(corpus, "banner_focus"), banner=STAND_IN, banner_alt="A stand-in"))
    assert '<body class="sm-has-stage">' in html and '<main class="sm-stage-page"' in html
    img = html.split('<img class="sm-banner"', 1)[1].split(">", 1)[0]
    from sitegen import _imgsize
    w, h = _imgsize.size(content.ASSETS / STAND_IN)
    assert f'src="/assets/{STAND_IN}"' in img and 'alt="A stand-in"' in img
    assert f'width="{w}" height="{h}"' in img
    assert "lazy" not in img and "object-position" not in img
    stage, rest = html.split('<div class="sm-landing">')
    assert stage.endswith('fetchpriority="high"></div>'), "the band holds the picture and nothing else"
    assert "<h1" not in stage and "sm-featured" not in stage
    assert rest.startswith('<div class="sm-hello') and "<h1" in rest and "sm-featured" in rest


def test_the_banner_offers_every_smaller_file_beside_it(corpus):
    """`banner-1008.jpg` beside `banner.jpg` is offered to a narrow screen.
    Runs against the committed banner; skipped if the page has none."""
    home = corpus.fragments["home"]
    name = home.meta.get("banner")
    if not name:
        pytest.skip("home.md names no banner")
    path = content.ASSETS / name
    smaller = sorted(path.parent.glob(f"{path.stem}-*{path.suffix}"))
    img = render.render_home(corpus).split('<img class="sm-banner"', 1)[1].split(">", 1)[0]
    assert len(smaller) >= 1
    for other in smaller:
        width = other.stem.rsplit("-", 1)[1]
        assert f"/assets/{other.relative_to(content.ASSETS).as_posix()} {width}w" in img
    assert 'sizes="100vw"' in img
    if "banner_focus" in home.meta:
        assert f'style="object-position:{home.meta["banner_focus"]}"' in img


def test_the_landing_page_is_a_hello_then_the_work(released):
    """28 December 2026. His words once, in one block; then every project as
    a picture with a title and one line; then every essay as a title and a
    year. No list opens with a paragraph (those open the list's own page),
    and nothing is set as a dictionary entry. Prove it by putting `_intro`
    back into `_section`."""
    html = render.render_home(released)
    main = html.split("<main", 1)[1].split("</main>", 1)[0]
    assert main.count('<div class="sm-prose sm-intro">') == 1
    assert "sm-section-intro" not in main and "sm-entry" not in main
    cards = main.split('<ul class="sm-cards">', 1)[1].split("</ul>", 1)[0]
    assert cards.count('<li class="sm-card">') == len(released.pieces) >= 1
    for piece in released.pieces:
        assert f'<h3><a href="{piece.url}">' in cards
        assert f'<p>{render.esc(piece.meta["subtitle"])}</p>' in cards
        if piece.meta.get("hero"):
            assert f'src="{piece.url}{piece.meta["hero"]}"' in cards
    titles = main.split('<ul class="sm-titles">', 1)[1].split("</ul>", 1)[0]
    assert titles.count("<li>") == len(released.essays) >= 1
    for essay in released.essays:
        assert (f'<a href="{essay.url}">{render.esc(essay.title)}</a>'
                f'<time datetime="{essay.date}">{essay.date[:4]}</time>') in titles
    assert cards.count("<a ") and "sm-item-picture" in cards
    # The lists' opening words are still where they belong.
    assert "sm-section-intro" in render.render_work(released)
    assert "sm-section-intro" in render.render_essays(released)


def test_the_dictionary_entry_is_gone_and_cannot_come_back_by_a_key(tmp_path):
    path = tmp_path / "home.md"
    path.write_text("---\nintro: entry\n---\nwords\n", encoding="utf-8")
    with pytest.raises(Exception, match="intro"):
        content._fragment(path)
    assert "sm-entry" not in design.stylesheet()


@pytest.mark.parametrize("front, message", [
    ("banner: nope.jpg\nbanner_alt: x\n", "not a file under"),
    (f"banner: {STAND_IN}\n", "needs `banner_alt`"),
    ("banner_alt: x\n", "with no `banner`"),
    (f"banner: {STAND_IN}\nbanner_alt: x\nbanner_focus: left top\n", "two percentages"),
    (f"banner: {STAND_IN}\nbanner_alt: x\nbanner_focus: 50% 0;color:red\n", "two percentages"),
    ("emblem: nope.png\n", "not a file under"),
])
def test_a_wrong_opening_is_refused_at_load(tmp_path, front, message):
    path = tmp_path / "home.md"
    path.write_text(f"---\n{front}---\nwords\n", encoding="utf-8")
    with pytest.raises(content.ContentError, match=message):
        content._fragment(path)


def test_the_opening_keys_are_the_landing_pages_alone(tmp_path):
    path = tmp_path / "work.md"
    path.write_text("---\nfeatured: [mana-map]\n---\nwords\n", encoding="utf-8")
    with pytest.raises(content.ContentError, match="only in home.md"):
        content._fragment(path)


def test_a_signature_key_is_refused(tmp_path):
    path = tmp_path / "home.md"
    path.write_text("---\nsignature: landing/x.png\n---\nwords\n", encoding="utf-8")
    with pytest.raises(Exception, match="signature"):
        content._fragment(path)


def _current(html):
    nav = html.split('<nav class="sm-nav"')[1].split("</nav>")[0]
    return re.findall(r'href="([^"]+)" aria-current="page"', nav)


def test_a_page_lights_the_section_it_belongs_to(released):
    """Every essay marked Pieces as the current section: render_essay passed
    `current="work"`, left from when essays were listed there."""
    checked = 0
    for entry in released.essays:
        assert _current(render.render_essay(released, entry)) == [spec.url_for("essays")], entry.slug
        checked += 1
    assert checked == len(released.essays) >= 1
    checked = 0
    for entry in released.pieces:
        assert _current(render.render_piece(released, entry)) == [spec.url_for("work")], entry.slug
        checked += 1
    assert checked == len(released.pieces) >= 1
