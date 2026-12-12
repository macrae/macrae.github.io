"""Fambam, Hearth-Spark: the card pages, and the money-versus-maths rule it found.

The piece is authored content like any other; what is tested here is what
could go wrong silently: a card on the page with no file behind it, a file
that still carries a camera's metadata, and a price set as an equation.
"""
import pathlib
import re

import pytest

from sitegen import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
PIECE = ROOT / "content" / "work" / "fambam"


# ------------------------------------------------------------ money vs maths

def test_a_price_is_not_set_as_an_equation():
    """"$95 in art and $271.14 in printing" rendered as one MathML span.
    Prove it by restoring the old pattern, r"(?<!\\\\)\\$([^$\\n]+?)(?<!\\\\)\\$"."""
    html, count = markdown.render("It cost $95 in art and $271.14 in printing, $0.25 to $0.45 a round.")
    assert "sm-math" not in html and count == 0
    assert "$95 in art and $271.14 in printing" in html


def test_real_maths_still_renders():
    html, count = markdown.render("Classify $n$ of $m$ labels, where $1 <= n <= m$.")
    assert html.count("sm-math") == count == 3


# ------------------------------------------------------------------ the cards

def _page():
    return (PIECE / "index.md").read_text(encoding="utf-8")


@pytest.mark.skipif(not PIECE.exists(), reason="the piece is not in this checkout")
def test_every_card_on_the_page_has_both_files_and_every_file_is_on_the_page():
    page = _page()
    full = sorted(re.findall(r'href="cards/(\d{3})\.webp"', page))
    thumb = sorted(re.findall(r'src="cards/t/(\d{3})\.webp"', page))
    on_disk = sorted(p.stem for p in (PIECE / "cards").glob("[0-9]*.webp"))
    thumbs_on_disk = sorted(p.stem for p in (PIECE / "cards" / "t").glob("*.webp"))
    assert full == thumb == on_disk == thumbs_on_disk
    assert len(set(full)) == len(full) >= 2, "a card is listed twice, or the grid is empty"
    for tag in re.findall(r"<img\b[^>]*>", page):
        for attr in ("alt=", "width=", "height="):
            assert attr in tag, tag
        assert 'alt=""' not in tag


@pytest.mark.skipif(not PIECE.exists(), reason="the piece is not in this checkout")
def test_no_card_file_carries_metadata():
    """The source images came from a private folder of family photographs.
    Only pixels cross: no EXIF, no XMP, no ICC profile naming a device."""
    from PIL import Image
    checked = 0
    files = sorted(PIECE.rglob("*.webp"))
    for path in files:
        with Image.open(path) as im:
            for key in ("exif", "xmp", "icc_profile"):
                assert not im.info.get(key), f"{path.name} carries {key}"
        checked += 1
    assert checked == len(files) >= 2
