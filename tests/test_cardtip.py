"""Card previews: `card_previews: true` on a piece or a chapter.

Hovering a link that carries `data-card` shows the card, as Mana Map does.
It is an addition to a page that already works: with the script off, each
link opens the card on the map.
"""
import dataclasses
import pathlib
import re

from sitegen import chrome, render, spec

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "content" / "assets" / chrome.CARDTIP_SCRIPT


def _with(entry, **meta):
    return dataclasses.replace(entry, meta={**entry.meta, **meta})


def _pages(corpus):
    pages = [p for p in corpus.every_page() if p.meta.get("card_previews")]
    assert pages, "no page asks for card previews"
    return pages


def _render(corpus, page):
    return (render.render_piece(corpus, page) if page in corpus.pieces
            else render.render_page(corpus, page))


def test_a_page_that_asks_gets_the_script_and_only_that_page(corpus):
    """Prove it by not adding the script in chrome.viewer_scripts."""
    checked = 0
    for page in _pages(corpus):
        assert {"src": "/assets/" + chrome.CARDTIP_SCRIPT} in chrome.viewer_scripts(page)
        assert {"src": "/assets/" + chrome.CARDTIP_SCRIPT} not in chrome.viewer_scripts(
            _with(page, card_previews=False))
        checked += 1
    assert checked >= 1
    for piece in corpus.pieces:
        if not piece.meta.get("card_previews"):
            assert chrome.CARDTIP_SCRIPT not in render.render_piece(corpus, piece)


def test_every_previewed_card_is_a_map_link_to_a_picture_the_page_ships(corpus):
    """The fallback is the link; the picture must be on the server. Prove it
    by misspelling one `data-card` path."""
    checked = 0
    for page in _pages(corpus):
        if page not in corpus.pieces:
            continue
        html = render.render_piece(corpus, page)
        links = re.findall(r'<a href="([^"]+)" data-card="([^"]+)"', html)
        assert links, f"{page.slug} asks for previews and has no card links"
        for href, card in links:
            assert href.startswith(spec.MANAMAP_URL + "?card="), href
            assert (page.directory / card).is_file(), card
            checked += 1
    assert checked >= 2


def test_the_script_holds_no_words_and_reaches_nowhere():
    js = SCRIPT.read_text(encoding="utf-8")
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", js, flags=re.S)
    for banned in ("fetch(", "XMLHttpRequest", "http://", "https://", "localStorage",
                   "document.cookie", "innerHTML", "eval("):
        assert banned not in code, banned
    literals = re.findall(r'"([^"\\]*)"', code)
    prose = [s for s in literals
             if re.search(r"[A-Za-z]{3,} [A-Za-z]{3,}", s) and s != "use strict"]
    assert prose == [], f"visitor-facing words in the script: {prose}"
    assert len(literals) >= 10


def test_a_visitor_without_scripts_is_told_the_names_are_links(corpus):
    """Prove it by returning "" from chrome.cardtip."""
    from sitegen import words
    line = f'<noscript><p class="sm-meta">{words.get("cardtip.noscript")}</p></noscript>'
    checked = 0
    for page in _pages(corpus):
        if page in corpus.pieces:
            assert line in render.render_piece(corpus, page)
            checked += 1
    assert checked >= 1
