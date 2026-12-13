"""Fambam, Hearth-Spark: the card pages, and the money-versus-maths rule it found.

The piece is authored content like any other; what is tested here is what
could go wrong silently: a card on the page with no file behind it, a file
that still carries a camera's metadata, and a price set as an equation.
"""
import pathlib
import re

import pytest

from sitegen import markdown, spec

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


# ------------------------------------------------ which cards are re-dressed

def _tool():
    import importlib.util
    spec_ = importlib.util.spec_from_file_location(
        "fambam_import", ROOT / "tools" / "fambam_import.py")
    mod = importlib.util.module_from_spec(spec_)
    try:
        spec_.loader.exec_module(mod)
    except ModuleNotFoundError:
        pytest.skip("Pillow is not installed")
    return mod


def test_a_card_with_a_real_cards_ability_text_is_that_card():
    """Sean's rule: same ability text, same card, whatever the creature type,
    cost, colour or legend. Prove it by ignoring SAME_AS."""
    tool = _tool()
    num, real = next(iter(tool.SAME_AS.items()))
    cards = [{"num": num, "name": "Ours", "group": "Custom", "plays_as": ""},
             {"num": 98, "name": "New", "group": "Custom"},
             {"num": 99, "name": "Dressed", "group": "White-label", "plays_as": " Sol Ring "}]
    got = {c["num"]: c for c in tool.classify(cards)}
    assert (got[num]["group"], got[num]["plays_as"]) == ("White-label", real)
    assert (got[98]["group"], got[98]["plays_as"]) == ("Custom", "")
    assert got[99]["plays_as"] == "Sol Ring"
    assert cards[0]["group"] == "Custom", "classify changed its input"
    with pytest.raises(SystemExit, match="drop it from SAME_AS"):
        tool.classify([{"num": num, "name": "Ours", "group": "Land"}])


def test_only_three_things_cross_from_the_private_folder():
    """A face, a name, a group, and a real card's public name. Nothing of the
    rules text, the flavour, the art direction or the notes."""
    tool = _tool()
    rich = {"num": 98, "name": "N", "group": "Custom", "oracle": "secret rules",
            "flavor": "secret words", "art_direction": "x", "notes": "y", "inspired_by": "z"}
    assert set(tool.classify([rich])[0]) == {"num", "name", "group", "plays_as"}


def test_a_re_dressed_card_names_its_real_card_and_links_it_on_mana_map():
    """Prove it by dropping the caption, or by pointing the link elsewhere."""
    tool = _tool()
    assert tool.MANAMAP_URL == spec.MANAMAP_URL
    assert tool.map_link("Soul's Fire") == spec.MANAMAP_URL + "?card=Soul%27s%20Fire"
    html = tool.grid([{"num": 7, "name": "Ours & Co", "group": "White-label", "plays_as": "Sol Ring"},
                      {"num": 8, "name": "Plain", "group": "White-label", "plays_as": ""}],
                     "White-label", (360, 504))
    first, second = html.split("</figure>")[:2]
    assert (f'<figcaption><a class="sm-external" href="{spec.MANAMAP_URL}?card=Sol%20Ring" '
            'rel="noopener">Sol Ring</a></figcaption>') in first
    assert "figcaption" not in second and 'alt="Ours &amp; Co"' in first


def test_the_page_captions_every_re_dressed_card_and_no_custom_one():
    text = (PIECE / "index.md").read_text(encoding="utf-8")
    def block(group):
        return text.split(f"<!-- cards:{group}:start -->")[1].split(f"<!-- cards:{group}:end -->")[0]
    for group in ("White-label", "Land"):
        figures, captions = block(group).count("<figure>"), block(group).count("<figcaption>")
        assert figures == captions >= 20, group
    for group in ("Commander", "Custom"):
        assert block(group).count("<figure>") >= 1 and "<figcaption>" not in block(group), group
    links = re.findall(r'<figcaption><a class="sm-external" href="([^"]+)"', text)
    assert len(links) >= 60 and all(l.startswith(spec.MANAMAP_URL + "?card=") for l in links)


def test_an_equation_alone_in_a_paragraph_is_displayed():
    """`$$...$$` as a whole paragraph is set on its own line, as block MathML;
    `$...$` inside a sentence stays inline. Two different things."""
    html, count = markdown.render("Area:\n\n$$A = \\frac{2\\sqrt{3}}{5} s^2$$\n\nwhere $s$ is a side.")
    assert count == 2
    assert html.count('<div class="sm-math-display"><math') == 1
    assert 'display="block"' in html and html.count('class="sm-math"') == 1
    assert "$$" not in html


def test_a_less_than_sign_in_an_equation_is_a_less_than_sign():
    """The formula is cut from rendered HTML, so `<` arrives as `&lt;`; it
    was set as the four letters "& l t ;" until it was unescaped."""
    html, _ = markdown.render("for $-1 < r < 1$ and $a > b$")
    assert "<mi>l</mi><mi>t</mi>" not in html and "<mi>g</mi><mi>t</mi>" not in html
    assert html.count("<mo>&#x0003C;</mo>") == 2 and "<mo>&#x0003E;</mo>" in html
