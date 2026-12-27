"""The piece: a fixed head, a freeform body.

A piece is a directory under content/work/. Its landing page opens the same
way every time (title, subtitle, date, the trail to its pages, the abstract),
and the rest is the piece's own. These tests hold that: the head is required
and drawn in order, the body is passed through as written, and every file
beside it ships.
"""

import dataclasses
import pathlib
import re

import pytest

from sitegen import build, content, frontmatter, render

MINIMAL = ("---\ntitle: T\nslug: s\ndate: 2026-01-01\nstatus: published\n"
           "mark: no-ai\ndisclosure: []\n")
HEAD = "subtitle: A short line\nsummary: A short paragraph.\n"


def _piece(tmp_path, body="Three paragraphs and some links.", **meta):
    directory = tmp_path / "a-piece"
    directory.mkdir(exist_ok=True)
    return content.Entry(
        slug="a-piece", kind="piece", body=body, directory=directory,
        meta={"title": "A piece", "slug": "a-piece", "date": "2026-01-01",
              "status": "published", "mark": "no-ai", "disclosure": [],
              "noindex": False, **meta})


# ------------------------------------------------------- the head

def test_a_piece_needs_its_head_and_no_taxonomy():
    """A subtitle and an abstract, and no category or tags: the head is fixed,
    the filing is not asked of a piece."""
    meta, _ = frontmatter.parse(MINIMAL + HEAD + "---\nbody\n", kind="piece")
    assert "category" not in meta and "tags" not in meta

    # The same front matter is NOT enough for an essay. If this stops raising,
    # the relaxation leaked out of pieces and essays lost their curation gate.
    with pytest.raises(frontmatter.FrontMatterError, match="required to publish"):
        frontmatter.parse(MINIMAL + "---\nbody\n", kind="essay")


def test_a_piece_may_not_invent_a_tag_or_a_category():
    """Optional is not the same as open: by_tag() indexes every entry, so a
    piece's tags are held to the same closed vocabulary as an essay's."""
    with pytest.raises(frontmatter.FrontMatterError, match="not in spec.TAGS"):
        frontmatter.parse(MINIMAL + HEAD + "tags: [wizardry]\n---\nb\n", kind="piece")
    with pytest.raises(frontmatter.FrontMatterError, match="closed vocabulary"):
        frontmatter.parse(MINIMAL + HEAD + "category: astrology\n---\nb\n", kind="piece")
    meta, _ = frontmatter.parse(MINIMAL + HEAD + "tags: [proof]\n---\nb\n", kind="piece")
    assert meta["tags"] == ["proof"]


@pytest.mark.needs_marks
def test_the_page_renders_only_what_the_piece_has(tmp_path):
    """No lede without a summary, no tag list without tags, and never the
    essay furniture: a category link, a byline, "read next"."""
    corpus = content.Corpus()
    html = render.render_piece(corpus, _piece(tmp_path))
    main = html.split("<main")[1].split("</main>")[0]
    assert "Three paragraphs and some links." in main
    assert '<h1 class="sm-title">A piece</h1>' in main
    assert 'data-mark="no-ai"' in main
    for absent in ("sm-lede", "sm-pills", "sm-read-next", "sm-byline", "/writing/"):
        assert absent not in main, f"a bare piece rendered {absent!r}"

    full = render.render_piece(corpus, _piece(tmp_path, summary="One line.",
                                              tags=["proof"]))
    assert '<p class="sm-lede">One line.</p>' in full and "sm-pills" in full


# ------------------------------------------------------- its own shape

def test_hand_written_html_passes_through(tmp_path):
    """A piece can be an explorer, not a document. Its markup is its own."""
    body = ('Some prose first.\n\n'
            '<div class="sm-bleed" id="explorer"><canvas width="800" '
            'height="600" aria-label="Card map"></canvas></div>\n\n'
            'And prose after.\n')
    html = render.render_piece(content.Corpus(), _piece(tmp_path, body=body))
    assert ('<div class="sm-bleed" id="explorer"><canvas width="800" '
            'height="600" aria-label="Card map"></canvas></div>') in html
    assert "<p>Some prose first.</p>" in html and "<p>And prose after.</p>" in html


@pytest.mark.parametrize("layout, cls", [
    (None, "sm-trim"), ("prose", "sm-trim"), ("wide", "sm-wide"), ("full", "sm-full"),
])
def test_layout_sets_how_much_of_the_window_a_piece_takes(tmp_path, layout, cls):
    extra = {"layout": layout} if layout else {}
    html = render.render_piece(content.Corpus(), _piece(tmp_path, **extra))
    assert f'<main class="{cls}" id="main">' in html


def test_layout_is_a_closed_vocabulary_and_belongs_to_pieces():
    meta, _ = frontmatter.parse(MINIMAL + HEAD + "layout: full\n---\nb\n", kind="piece")
    assert meta["layout"] == "full"
    with pytest.raises(frontmatter.FrontMatterError, match="is not one of"):
        frontmatter.parse(MINIMAL + "layout: sideways\n---\nb\n", kind="piece")
    with pytest.raises(frontmatter.FrontMatterError, match="belongs to a piece"):
        frontmatter.parse(MINIMAL + "summary: S\ncategory: culture\ntags: []\n"
                          "layout: full\n---\nb\n", kind="essay")
    assert set(render.PIECE_LAYOUTS) == set(frontmatter.LAYOUTS)


def test_the_full_width_class_exists_in_the_stylesheet():
    """A class the renderer emits and the stylesheet never defines is a layout
    option that silently does nothing."""
    from sitegen import design
    css = design.stylesheet()
    for cls in (".sm-full", ".sm-mark", ".sm-featured", ".sm-piece-full"):
        assert cls in css, f"{cls} is emitted and never styled"


def test_an_interactive_piece_still_owes_a_fallback():
    """Interaction invites exploring and is never required to understand a
    page. Freeform does not relax that."""
    with pytest.raises(frontmatter.FrontMatterError, match="no `fallback`"):
        frontmatter.parse(MINIMAL + "scripts:\n  - src: map.js\n---\nb\n",
                          kind="piece")


def test_featured_is_the_landing_pages_key_and_nobody_elses():
    with pytest.raises(frontmatter.FrontMatterError, match="legal only in"):
        frontmatter.parse(MINIMAL + "featured: [x]\n---\nb\n", kind="piece")


# ------------------------------------------------------- its own files

def _populate(directory):
    files = {
        "index.md": "ignored",
        "map.js": "js",
        "piece.css": "css",
        "cards/positions.bin": "bin",
        "cards/deep/er/one.json": "{}",
        "media/shot.webp": "img",
        ".DS_Store": "junk",
        "cards/.cache/x": "junk",
    }
    for rel, text in files.items():
        path = directory / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return {"map.js", "piece.css", "cards/positions.bin",
            "cards/deep/er/one.json", "media/shot.webp"}


def test_a_piece_ships_every_file_beside_it(tmp_path):
    """Not four permitted directory names: a piece brings its own code and
    data, laid out its own way. index.md and dotfiles stay behind."""
    piece = _piece(tmp_path)
    want = _populate(piece.directory)
    got = {str(p.relative_to(piece.directory)) for p in build.entry_files(piece)}
    assert got == want
    assert build.entry_files(piece) == sorted(build.entry_files(piece)), (
        "unsorted: the plan would differ between machines")


def test_an_essay_still_ships_only_its_asset_directories(tmp_path):
    """The widening is for pieces. An essay directory holds drafts and notes
    beside index.md that were never meant to be served."""
    essay = dataclasses.replace(_piece(tmp_path), kind="essay")
    _populate(essay.directory)
    got = {str(p.relative_to(essay.directory)) for p in build.entry_files(essay)}
    assert got == {"media/shot.webp"}


def test_the_files_land_beside_the_page_in_the_built_site(tmp_path, released):
    """Through the real plan, so the path the browser asks for is the one
    asserted: a script at /pieces/<slug>/map.js."""
    piece = _piece(tmp_path)
    want = _populate(piece.directory)
    corpus = dataclasses.replace(
        released, pieces=released.pieces + (piece,),
        all_entries=released.all_entries + (piece,))
    pages = build.plan(corpus)
    assert "pieces/a-piece/index.html" in pages
    for rel in want:
        assert f"pieces/a-piece/{rel}" in pages, f"{rel} did not ship"
    assert "pieces/a-piece/index.md" not in pages
    assert not any(".DS_Store" in p or ".cache" in p for p in pages)
    assert b'<a href="/pieces/a-piece/">' in pages["pieces/index.html"]


# ------------------------------------------------- pages of a piece (chapters)

def _page_md(slug, order, status="published", extra="mark: no-ai\ndisclosure: []\n"):
    return (f"---\ntitle: Chapter {slug}\nslug: {slug}\ndate: 2026-02-01\n"
            f"status: {status}\norder: {order}\n{extra}---\n\nText of {slug}.\n")


def _book(tmp_path, status="published"):
    """content/work/book/ on disk: three pages whose ORDER disagrees with their
    names, the middle one staged and holding a picture nobody should see."""
    work = tmp_path / "work"
    book = work / "book"
    book.mkdir(parents=True)
    (book / "index.md").write_text(
        f"---\ntitle: The Book\nslug: book\ndate: 2026-01-01\nstatus: {status}\n"
        "mark: ai-assisted\ndisclosure: [prose]\ntrail: The book\n"
        "subtitle: A book in three pages\nsummary: What the book is about.\n"
        "---\n\nAbout the book.\n",
        encoding="utf-8")
    (book / "cover.webp").write_text("cover", encoding="utf-8")
    for slug, order, st in (("zeta", 1, "published"), ("middle", 2, "staged"),
                            ("alpha", 3, "published")):
        (book / slug / "media").mkdir(parents=True)
        (book / slug / "index.md").write_text(_page_md(slug, order, st),
                                              encoding="utf-8")
        (book / slug / "media" / f"{slug}.webp").write_text("img", encoding="utf-8")
    return work


@pytest.fixture
def shelf(tmp_path, monkeypatch):
    """The production loader, pointed at a content tree holding only the book."""
    work = _book(tmp_path)
    monkeypatch.setattr(content, "WORK", work)
    monkeypatch.setattr(content, "POSTS", tmp_path / "no-posts")
    monkeypatch.setattr(content, "FRAGMENTS", tmp_path / "no-fragments")
    return work


def test_a_piece_is_released_in_part(shelf):
    """P5. Three pages, one staged: a visitor gets two, in `order` -- which is
    not the order of their names -- and the preview gets all three."""
    released = content.load()
    book = released.find("book")
    assert [p.slug for p in released.pages_of(book)] == ["zeta", "alpha"]
    assert [p.slug for p in content.load(include_unpublished=True).pages_of(book)] \
        == ["zeta", "middle", "alpha"]
    for page in released.pages_of(book):
        assert page.kind == "piece_page" and page.parent == "book"
        assert page.url == f"/pieces/book/{page.slug}/"
    # Pages are reached through their piece. They are not on Work beside it.
    assert [e.slug for e in released.all_entries] == ["book"]


def test_a_staged_pages_files_do_not_ship(shelf):
    """THE ONE THAT MATTERS. A piece ships every file beside it -- so without
    care it would sweep up an unreleased chapter's pictures and put them on
    the server for anyone who guessed the path."""
    pages = build.plan(content.load())
    assert "pieces/book/index.html" in pages
    assert "pieces/book/cover.webp" in pages
    assert "pieces/book/zeta/index.html" in pages
    assert "pieces/book/zeta/media/zeta.webp" in pages
    assert "pieces/book/alpha/media/alpha.webp" in pages
    leaked = sorted(p for p in pages if "middle" in p)
    assert not leaked, f"a staged page reached the built site: {leaked}"
    assert not any(p.endswith("index.md") for p in pages)

    # ...and it is all there in the preview, which is what staging is for.
    preview = build.plan(content.load(include_unpublished=True),
                         include_unpublished=True)
    assert "pieces/book/middle/index.html" in preview
    assert "pieces/book/middle/media/middle.webp" in preview


def test_a_piece_with_pages_and_no_trail_is_refused(shelf):
    """The links to a piece's pages live in the trail under its date, never in
    a list at the foot. Refused even while every page is staged, so the piece
    cannot change shape on the day one is released."""
    index = shelf / "book" / "index.md"
    index.write_text(index.read_text().replace("trail: The book\n", ""), encoding="utf-8")
    with pytest.raises(content.ContentError, match="no `trail:`"):
        content.load()
    for slug in ("zeta", "alpha"):
        page = shelf / "book" / slug / "index.md"
        page.write_text(page.read_text().replace("published", "staged"), encoding="utf-8")
    with pytest.raises(content.ContentError, match="no `trail:`"):
        content.load()


def test_a_piece_with_no_released_pages_shows_no_trail(tmp_path, monkeypatch):
    work = _book(tmp_path)
    for slug in ("zeta", "alpha"):
        (work / "book" / slug / "index.md").write_text(
            _page_md(slug, 1 if slug == "zeta" else 3, "staged"), encoding="utf-8")
    monkeypatch.setattr(content, "WORK", work)
    monkeypatch.setattr(content, "POSTS", tmp_path / "none")
    monkeypatch.setattr(content, "FRAGMENTS", tmp_path / "none")
    pages = build.plan(content.load())
    book = pages["pieces/book/index.html"].decode("utf-8")
    assert "sm-trail" not in book and "sm-page-nav" not in book
    assert sorted(p for p in pages if p.startswith("pieces/book/")) == [
        "pieces/book/cover.webp", "pieces/book/index.html"]


def test_the_pages_of_a_staged_piece_stay_staged(tmp_path, monkeypatch):
    """A published chapter of an unreleased book is not released."""
    work = _book(tmp_path, status="staged")
    monkeypatch.setattr(content, "WORK", work)
    monkeypatch.setattr(content, "POSTS", tmp_path / "none")
    monkeypatch.setattr(content, "FRAGMENTS", tmp_path / "none")
    released = content.load()
    assert released.pieces == () and released.subpages == {}
    assert not any(p.startswith("pieces/book") for p in build.plan(released))


def test_pages_are_in_the_sitemap(shelf):
    from sitegen import sitemap, spec
    xml = sitemap.render_sitemap(content.load())
    assert spec.absolute("/pieces/book/zeta/") in xml
    assert "middle" not in xml


@pytest.mark.needs_marks
def test_a_page_declares_its_own_mark():
    """Not inherited from the piece. A chapter nobody decided about must not be
    published as though somebody had."""
    with pytest.raises(frontmatter.FrontMatterError, match="'mark' is required"):
        frontmatter.parse(_page_md("c", 1, extra="disclosure: []\n"), kind="piece_page")
    meta, _ = frontmatter.parse(_page_md("c", 1), kind="piece_page")
    assert meta["mark"] == "no-ai" and meta["order"] == "1"
    # A staged page may still be undecided.
    frontmatter.parse(_page_md("c", 1, status="staged", extra=""), kind="piece_page")


@pytest.mark.parametrize("extra, why", [
    ("", "needs `order`"),
    ("order: second\n", "needs `order`"),
    ("order: 1\ntags: [proof]\n", "carries no `tags`"),
    ("order: 1\ncategory: culture\n", "carries no `category`"),
])
def test_a_page_is_placed_by_order_and_nothing_else(extra, why):
    text = ("---\ntitle: C\nslug: c\ndate: 2026-02-01\nstatus: staged\n"
            + extra + "---\nb\n")
    with pytest.raises(frontmatter.FrontMatterError, match=why):
        frontmatter.parse(text, kind="piece_page")


def test_order_belongs_to_pages():
    with pytest.raises(frontmatter.FrontMatterError, match="belongs to a page"):
        frontmatter.parse(MINIMAL + "order: 1\n---\nb\n", kind="piece")


def test_two_pages_cannot_share_a_position(tmp_path, monkeypatch):
    work = _book(tmp_path)
    (work / "book" / "alpha" / "index.md").write_text(
        _page_md("alpha", 1), encoding="utf-8")
    monkeypatch.setattr(content, "WORK", work)
    monkeypatch.setattr(content, "POSTS", tmp_path / "none")
    monkeypatch.setattr(content, "FRAGMENTS", tmp_path / "none")
    with pytest.raises(content.ContentError, match="already taken"):
        content.load()


def test_a_trail_replaces_the_contents_and_offers_one_way_on(shelf):
    """`trail:` on a piece: one line under the date naming every released
    stop (this one as plain text), and one link at the foot, which from the
    last page goes back to the piece. The contents list and previous/next go.
    Prove it by rendering both, or by listing the staged page."""
    index = shelf / "book" / "index.md"
    index.write_text(index.read_text().replace("trail: The book\n", "trail: The shelf\n"),
                     encoding="utf-8")
    alpha = shelf / "book" / "alpha" / "index.md"
    alpha.write_text(alpha.read_text().replace("slug: alpha\n", "slug: alpha\ntrail: Last\n"),
                     encoding="utf-8")
    corpus = content.load()
    pages = {k: v.decode("utf-8") for k, v in build.plan(corpus).items() if k.endswith(".html")}
    book, zeta, last = (pages[f"pieces/book/{p}index.html"] for p in ("", "zeta/", "alpha/"))
    title = corpus.find("book").pages[0].title if hasattr(corpus.find("book"), "pages") \
        else corpus.pages_of(corpus.find("book"))[0].title

    def trail(html):
        return html.split('class="sm-dateline sm-trail"')[1].split("</nav>")[0]

    def foot(html):
        return html.split("sm-page-nav")[1].split("</p>")[0]

    assert '<span aria-current="page">The shelf</span>' in trail(book)
    assert f'<a href="/pieces/book/zeta/">{title}</a>' in trail(book)
    assert '<a href="/pieces/book/alpha/">Last</a>' in trail(book)
    assert "middle" not in trail(book), "a staged page is on the trail"
    assert '<a href="/pieces/book/">The shelf</a>' in trail(zeta)
    assert f'<span aria-current="page">{title}</span>' in trail(zeta)
    assert '<span aria-current="page">Last</span>' in trail(last)
    for html in (book, zeta, last):
        assert "sm-contents" not in html
        assert foot(html).count("<a ") == 1
    # The next page by its trail name: alpha's is "Last", not its title.
    assert f'href="/pieces/book/zeta/">Next: {title} →' in foot(book)
    assert 'href="/pieces/book/alpha/">Next: Last →' in foot(zeta)
    assert 'href="/pieces/book/">Back to the shelf' in foot(last)


def test_the_way_back_keeps_a_name_capitalised(shelf):
    """"Back to the cards", but "Back to Mana Map": a label with a capital
    after its first letter is a name, and lower-casing it misspells it."""
    index = shelf / "book" / "index.md"
    index.write_text(index.read_text().replace("trail: The book\n", "trail: Mana Map\n"),
                     encoding="utf-8")
    pages = {k: v.decode("utf-8") for k, v in build.plan(content.load()).items()
             if k.endswith(".html")}
    last = pages["pieces/book/alpha/index.html"]
    assert 'href="/pieces/book/">Back to Mana Map' in last.split("sm-page-nav")[1]


@pytest.mark.parametrize("drop, why", [
    ("subtitle: A short line\n", "needs `subtitle`"),
    ("summary: A short paragraph.\n", "needs `summary`"),
])
def test_a_published_piece_without_its_head_is_refused(drop, why):
    with pytest.raises(frontmatter.FrontMatterError, match=why):
        frontmatter.parse(MINIMAL + HEAD.replace(drop, "") + "---\nb\n", kind="piece")
    # Staged, it may go without: a draft is still being written.
    meta, _ = frontmatter.parse(
        MINIMAL.replace("published", "staged") + HEAD.replace(drop, "") + "---\nb\n",
        kind="piece")
    assert meta["status"] == "staged"


@pytest.mark.parametrize("key, words", [("subtitle", 15), ("summary", 60)])
def test_the_subtitle_is_a_line_and_the_abstract_is_short(key, words):
    def head(n):
        values = {"subtitle": "A short line", "summary": "A short paragraph."}
        values[key] = " ".join(["word"] * n)
        return "".join(f"{k}: {v}\n" for k, v in values.items())
    with pytest.raises(frontmatter.FrontMatterError, match=f"{words + 1} words; at most {words}"):
        frontmatter.parse(MINIMAL + head(words + 1) + "---\nb\n", kind="piece")
    frontmatter.parse(MINIMAL + head(words) + "---\nb\n", kind="piece")


def test_a_pieces_abstract_cannot_be_flagged_away():
    """A summary flagged `summary` is rendered nowhere; on a piece it is the
    abstract, which is always shown, so the flag is refused."""
    with pytest.raises(frontmatter.FrontMatterError, match="flags the summary"):
        frontmatter.parse(MINIMAL.replace("disclosure: []", "disclosure: [summary]")
                          + HEAD + "---\nb\n", kind="piece")


@pytest.mark.parametrize("kind", ["essay", "piece_page"])
def test_a_subtitle_belongs_to_a_piece(kind):
    extra = "order: 1\n" if kind == "piece_page" else "summary: S\ncategory: mathematics\ntags: [proof]\n"
    with pytest.raises(frontmatter.FrontMatterError, match="belongs to a piece"):
        frontmatter.parse(MINIMAL + extra + "subtitle: S\n---\nb\n", kind=kind)


def test_the_head_is_drawn_in_order(shelf):
    """Title, subtitle, date, trail, abstract, then the body. Driven through
    the production build, not a hand-made entry."""
    book = build.plan(content.load())["pieces/book/index.html"].decode("utf-8")
    marks = ['<h1 class="sm-title">The Book</h1>',
             '<p class="sm-subtitle">A book in three pages</p>',
             'class="sm-dateline"', 'class="sm-dateline sm-trail"',
             '<p class="sm-lede sm-abstract">What the book is about.</p>',
             "<p>About the book.</p>"]
    at = [book.find(m) for m in marks]
    assert -1 not in at, dict(zip(marks, at))
    assert at == sorted(at), dict(zip(marks, at))


def test_every_published_piece_carries_its_head():
    """The real content, through the real loader. Completeness against the
    corpus, not a floor."""
    corpus = content.load()
    checked = 0
    for piece in corpus.pieces:
        assert piece.meta.get("subtitle") and render.shown_summary(piece), piece.slug
        if corpus.pages_of(piece):
            assert piece.meta.get("trail"), piece.slug
        checked += 1
    assert checked == len(corpus.pieces) >= 1


def test_archived_is_shown_nowhere_not_even_in_the_preview(tmp_path, monkeypatch):
    """`archived` means kept in the repository and shown nowhere. The preview
    adds staged work only: it once showed archived essays in "Read next"."""
    work = _book(tmp_path)
    page = work / "book" / "middle" / "index.md"
    page.write_text(page.read_text().replace("status: staged", "status: archived"),
                    encoding="utf-8")
    monkeypatch.setattr(content, "WORK", work)
    monkeypatch.setattr(content, "POSTS", tmp_path / "none")
    monkeypatch.setattr(content, "FRAGMENTS", tmp_path / "none")
    preview = content.load(include_unpublished=True)
    assert [p.slug for p in preview.pages_of(preview.find("book"))] == ["zeta", "alpha"]


def test_a_hand_written_image_loads_late_and_says_its_size(tmp_path, released):
    """Hand-written <img> tags went out as written: no lazy loading and, in
    Hyperreality, no width or height, so 2 MB of animation loaded with the
    page and the text jumped. Prove it by returning html_out unfinished."""
    from sitegen import render
    import struct
    png = (b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + struct.pack(">II", 640, 442) + b"\x00" * 8)
    (tmp_path / "media").mkdir()
    (tmp_path / "media" / "a b.png").write_bytes(png)
    body = ('<img src="media/a b.png" alt="one">'
            '<p><img alt="two" src="media/a%20b.png"/></p>'
            '<img src="media/a b.png" alt="three" width="10" height="7" loading="eager">'
            '<img src="media/missing.png" alt="four">'
            '<img src="/assets/x.png" alt="five"><svg><image href="x.png"/></svg>')
    out = render.finish_images(body, tmp_path)
    assert out == (
        '<img src="media/a b.png" alt="one" width="640" height="442" decoding="async">'
        '<p><img alt="two" src="media/a%20b.png" loading="lazy" decoding="async"/></p>'
        '<img src="media/a b.png" alt="three" width="10" height="7" loading="eager" decoding="async">'
        '<img src="media/missing.png" alt="four" loading="lazy" decoding="async">'
        '<img src="/assets/x.png" alt="five" loading="lazy" decoding="async"><svg><image href="x.png"/></svg>')

    # And on the real pages: every picture after a body's first is lazy, and
    # every picture whose file ships beside the page says its size.
    checked = 0
    entries = list(released.essays) + list(released.pieces) + [
        page for pages in released.subpages.values() for page in pages]
    for entry in entries:
        tags = re.findall(r"<img\b[^>]*>", render._body_html(entry))
        for n, tag in enumerate(tags):
            assert 'decoding="async"' in tag, f"{entry.slug}: {tag}"
            assert n == 0 or "loading=" in tag, f"{entry.slug}: {tag}"
            src = re.search(r'src="([^"]*)"', tag).group(1)
            if (entry.directory / src).is_file():
                assert "width=" in tag and "height=" in tag, f"{entry.slug}: {tag}"
            checked += 1
    assert checked >= 100


# ------------------------------------------------------- a piece's picture

def test_a_hero_is_the_shared_picture_at_its_real_address(released, site):
    """`hero:` was passed on as written, so `hero: hero.jpg` would have named
    https://seanmacrae.com/hero.jpg. It resolves against the entry, the file
    ships, and the page asks for the large card."""
    checked = 0
    for entry in released.pieces:
        hero = entry.meta.get("hero")
        if not hero:
            continue
        html = render.render_piece(released, entry)
        address = entry.url + hero
        assert f'<meta property="og:image" content="https://seanmacrae.com{address}">' in html
        assert '<meta name="twitter:card" content="summary_large_image">' in html
        assert address.lstrip("/") in {str(p).lstrip("/") for p in site}, f"{address} does not ship"
        checked += 1
    assert checked == sum(1 for e in released.pieces if e.meta.get("hero"))


def test_a_row_shows_a_picture_only_when_the_entry_has_one(released):
    """Absent means absent: no placeholder, and no two-column grid with one
    child (a grid row with a missing child puts the words in the picture's
    column)."""
    piece = released.pieces[0]
    bare = dataclasses.replace(piece, meta={k: v for k, v in piece.meta.items() if k != "hero"})
    pictured = dataclasses.replace(piece, meta={**bare.meta, "hero": "index.md"})
    for row in (render._entry_row, render._brief_row):
        assert "sm-item-picture" not in row(bare) and "sm-item-beside" not in row(bare)
        assert row(pictured).count('class="sm-item-picture"') == 1
    brief = render._brief_row(pictured)
    assert "sm-item-beside" in brief
    inner = brief.split(">", 1)[1].rsplit("</li>", 1)[0]
    assert inner.startswith('<a class="sm-item-picture"') and inner.count('<div class="sm-item-words">') == 1
    # The picture's link is the title's link again, so it is kept out of the
    # tab order and away from a screen reader.
    assert 'tabindex="-1" aria-hidden="true"' in brief and 'alt=""' in brief


def test_the_landing_page_is_brief_and_the_list_pages_are_whole(released):
    """The landing page printed /pieces/ and /essays/ word for word. It shows
    a title and one line; the blurb is on the list's own page."""
    home = render.render_home(released)
    work = render.render_work(released)
    checked = 0
    for piece in released.pieces:
        summary = render.esc(render.shown_summary(piece))
        assert summary and summary in work and summary not in home, piece.slug
        assert render.esc(piece.meta["subtitle"]) in home, piece.slug
        checked += 1
    assert checked == len(released.pieces) >= 1


def test_every_hero_is_pixels_only(repo):
    """A hero is made by tools/hero.py from a screenshot or a photograph, and
    is shown in link previews everywhere. No EXIF, no GPS, no comment."""
    Image = pytest.importorskip("PIL.Image")
    heroes = sorted((repo / "content" / "work").glob("*/hero.jpg"))
    for path in heroes:
        with Image.open(path) as im:
            assert im.size == (1200, 630), path
            assert not im.getexif(), f"{path} carries EXIF"
            assert set(im.info) <= {"jfif", "jfif_version", "jfif_unit", "jfif_density",
                                    "progressive", "progression", "dpi"}, (path, sorted(im.info))


def test_the_hero_tool_fits_a_row_and_fills_a_frame(tmp_path):
    import importlib.util
    Image = pytest.importorskip("PIL.Image")
    spec_ = importlib.util.spec_from_file_location(
        "hero_tool", pathlib.Path(__file__).resolve().parent.parent / "tools" / "hero.py")
    tool = importlib.util.module_from_spec(spec_)
    spec_.loader.exec_module(tool)
    cards = []
    for n, colour in enumerate(("red", "green", "blue")):
        path = tmp_path / f"{n}.png"
        Image.new("RGB", (500, 700), colour).save(path)
        cards.append(path)
    assert tool.build(cards, tmp_path / "row.jpg") == tool.SIZE
    with Image.open(tmp_path / "row.jpg") as im:
        edge = im.convert("RGB").getpixel((4, 4))
        assert all(abs(a - b) < 12 for a, b in zip(edge, tool.GROUND)), "a row must not touch the edge"
        mid = im.convert("RGB").getpixel((600, 315))
        assert mid[1] > 100 and mid[0] < 60, "the second picture is in the middle"
    wide = tmp_path / "wide.png"
    Image.new("RGB", (3000, 900), "white").save(wide)
    assert tool.build([wide], tmp_path / "one.jpg") == tool.SIZE
    with Image.open(tmp_path / "one.jpg") as im:
        assert im.convert("RGB").getpixel((2, 2))[0] > 240, "one picture fills the frame"
