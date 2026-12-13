"""The page shell every page goes through, and the files beside it."""

import pathlib
import re
import shutil
import tempfile

import pytest

from sitegen import build, chrome, spec


@pytest.fixture(scope="module")
def tree(corpus):
    root = pathlib.Path(tempfile.mkdtemp())
    build.write(build.plan(corpus), root=root)
    yield root
    shutil.rmtree(root)


def _planned_pages(corpus):
    """How many HTML pages the build plans: the count each loop must reach,
    computed rather than a floor that depends on how much is published."""
    return sum(1 for p in build.plan(corpus) if p.endswith(".html"))


def test_every_page_carries_the_icon_the_scheme_and_a_share_image(tree, corpus):
    """None of these existed: no favicon, no theme-color, no color-scheme, and
    og:image only on essays with a hero -- so the home page shared as a
    blank card and a dark-mode reader got light scrollbars."""
    checked = 0
    for page in tree.rglob("*.html"):
        html = page.read_text(encoding="utf-8")
        head = html.split("</head>")[0]
        rel = page.relative_to(tree)
        assert f'<link rel="icon" href="{chrome.FAVICON_SVG}"' in head, rel
        assert f'<link rel="apple-touch-icon" href="{chrome.TOUCH_ICON}"' in head, rel
        assert '<meta name="color-scheme" content="light dark">' in head, rel
        assert head.count('<meta name="theme-color"') == 2, rel
        assert 'property="og:image"' in head, f"{rel}: no og:image at all"
        checked += 1
    assert checked == _planned_pages(corpus) >= 10
    for asset in (chrome.FAVICON_SVG, chrome.TOUCH_ICON, chrome.DEFAULT_SHARE_IMAGE):
        assert (tree / asset.lstrip("/")).exists(), f"{asset} not in the tree"


def test_theme_colors_are_the_paper_tokens():
    """The browser chrome should match the page it frames, which means the
    two values here are the two --sm-paper values and nothing else."""
    from sitegen import design
    css = design.stylesheet()
    assert f"--sm-paper:      {chrome.THEME_COLOR_LIGHT};" in css
    assert f"--sm-paper:      {chrome.THEME_COLOR_DARK};" in css


def test_every_page_starts_with_a_skip_link_to_main(tree, corpus):
    checked = 0
    for page in tree.rglob("*.html"):
        html = page.read_text(encoding="utf-8")
        # <body> may carry a class (the landing page's stage).
        body = re.split(r"<body(?: class=\"[^\"]*\")?>", html)[1]
        assert body.startswith(f'<a class="sm-skip" href="#{chrome.MAIN_ID}">'), page
        assert f'<main class="sm-' in body and f' id="{chrome.MAIN_ID}">' in body, page
        assert '<nav class="sm-nav" aria-label="Site">' in body, page
        checked += 1
    assert checked == _planned_pages(corpus) >= 10


def test_the_sitemap_lists_nothing_under_the_gallery(tree):
    xml = (tree / "sitemap.xml").read_text(encoding="utf-8")
    locs = re.findall(r"<loc>([^<]+)</loc>", xml)
    assert len(locs) >= 10
    assert [u for u in locs if "/gallery" in u] == []
