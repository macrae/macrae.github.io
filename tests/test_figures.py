"""The figure tools (tools/*_figures.py) and the pictures beside the pages.

Both were hand checks during the essay rework of 12 December 2026.
"""
import importlib
import pathlib
import sys
import urllib.parse

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS = ("koch", "sphere", "covid", "comicsnet", "nfl")


@pytest.fixture(scope="module")
def figures():
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        yield importlib.import_module("figures")
    finally:
        sys.path.remove(str(ROOT / "tools"))


@pytest.mark.parametrize("name", TOOLS)
def test_writing_the_figures_again_changes_nothing(figures, name):
    """Each committed page holds exactly what its tool draws today. A figure
    touched by hand in the markdown, or a tool changed and not re-run with
    --write, fails here. Prove it by changing one number in a drawing."""
    tool = importlib.import_module(f"{name}_figures")
    pages = tool.pages()
    blocks = 0
    for path, drawn in pages.items():
        page = path.read_text(encoding="utf-8")
        assert figures.swap(page, name, drawn, str(path)) == page, (
            f"{path.relative_to(ROOT)} is not what tools/{name}_figures.py draws; "
            f"run it with --write and look at the difference")
        blocks += len(drawn)
    assert blocks >= 1


def test_swap_replaces_the_named_block_and_only_that(figures):
    page = "a\n<!-- t:one -->\n<svg>old</svg>\nb\n<!-- t:two -->\n<svg>keep</svg>\n"
    assert figures.swap(page, "t", {"one": "<svg>new</svg>"}) == page.replace("old", "new")
    with pytest.raises(SystemExit, match="t:three"):
        figures.swap(page, "t", {"three": "<svg/>"})


def test_every_picture_beside_a_page_is_used_by_it(corpus):
    """A `media/` folder ships whole, so a picture nothing shows is weight on
    the server and a file a visitor can still fetch. Each must be named in
    its page's markdown."""
    entries = list(corpus.essays) + list(corpus.pieces) + [
        page for pages in corpus.subpages.values() for page in pages]
    checked, stray = 0, []
    for entry in entries:
        text = entry.body
        names = text + urllib.parse.unquote(text)
        for path in sorted((entry.directory / "media").glob("*")):
            if path.name.startswith("."):
                continue
            checked += 1
            if path.name not in names:
                stray.append(str(path.relative_to(ROOT)))
    assert checked >= 40
    assert not stray, f"shipped and never shown: {stray}"
