"""The picture viewer: `viewer: true` on a piece or a chapter.

It is an addition to a page that already works. With the script off, every
gallery link opens its picture; the viewer only changes what a click does.
"""
import dataclasses
import pathlib
import re

from sitegen import chrome, render, spec, validate, words

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "content" / "assets" / chrome.VIEWER_SCRIPT


def _with(entry, **meta):
    return dataclasses.replace(entry, meta={**entry.meta, **meta})


def _piece(corpus):
    return next(p for p in corpus.pieces if p.meta.get("viewer"))


def test_a_page_that_asks_gets_the_script_the_markup_and_a_line_without_scripts(corpus):
    """Prove it by returning "" from chrome.viewer, or by not adding the script."""
    html = render.render_piece(corpus, _piece(corpus))
    assert re.search(r'<script src="/assets/viewer\.js\?v=[0-9a-f]{8}" defer></script>', html)
    assert html.count('<template id="sm-viewer">') == 1
    template = html.split('<template id="sm-viewer">')[1].split("</template>")[0]
    for cls in ("sm-viewer-close", "sm-viewer-prev", "sm-viewer-next",
                "sm-viewer-img", "sm-viewer-name", "sm-viewer-count"):
        assert f'class="{cls}"' in template, cls
    assert f"<noscript><p class=\"sm-meta\">{words.get('viewer.noscript')}</p></noscript>" in html


def test_every_button_has_a_name_from_the_words_file(corpus):
    """An X and two arrows say nothing to a screen reader. Prove it by
    dropping an aria-label."""
    template = (render.render_piece(corpus, _piece(corpus))
                .split('<template id="sm-viewer">')[1].split("</template>")[0])
    buttons = re.findall(r"<button[^>]*>", template)
    assert len(buttons) == 3
    names = {re.search(r'aria-label="([^"]*)"', b).group(1) for b in buttons}
    assert names == {words.get("viewer.close"), words.get("viewer.previous"),
                     words.get("viewer.next")}
    assert f'<dialog class="sm-viewer" aria-label="{words.get("viewer.label")}">' in template


def test_a_page_that_does_not_ask_gets_none_of_it(corpus):
    piece = _piece(corpus)
    plain = dataclasses.replace(piece, meta={k: v for k, v in piece.meta.items() if k != "viewer"})
    html = render.render_piece(corpus, plain)
    assert "viewer.js" not in html and "sm-viewer" not in html and "<script" not in html
    checked = 0
    for other in corpus.pieces:
        if not other.meta.get("viewer"):
            assert "sm-viewer" not in render.render_piece(corpus, other)
            checked += 1
    assert checked >= 1


def test_the_links_still_open_the_pictures_without_the_script(corpus):
    """The fallback is the page. Every gallery link is a plain link to a file
    the piece ships."""
    piece = _piece(corpus)
    html = render.render_piece(corpus, piece)
    gallery = "".join(re.findall(r'<div class="sm-gallery[^"]*">.*?</div>', html, flags=re.S))
    hrefs = re.findall(r'<a href="([^"]+)"', gallery)
    assert len(hrefs) >= 10
    for href in hrefs:
        assert re.search(r"\.(webp|png|jpe?g)$", href), href
        assert (piece.directory / href).is_file(), href


def test_the_script_holds_no_words_and_reaches_nowhere():
    """Its labels come from the template, so they are editable in site.toml;
    and it fetches nothing but the pictures the page already links."""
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


def test_the_validator_allows_the_viewer_only_where_it_was_asked_for(corpus):
    """Prove it by building the allowlist from `scripts:` alone."""
    piece = _piece(corpus)
    assert {s["src"] for s in chrome.viewer_scripts(piece)} == {"/assets/viewer.js"}
    assert chrome.viewer_scripts(_with(piece, viewer=False)) == []


def test_the_built_page_passes_the_validator_with_its_script(site, released):
    """The allowlist is built from the same function the page is. Prove it by
    building the allowlist from `scripts:` alone: the validator then calls
    the viewer an undeclared script."""
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        for path, body in site.items():
            dest = root / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)
        report = validate.Report()
        validate.check_tree(root, released, report)
    assert not [e for e in report.errors if "script" in str(e)], report.errors
