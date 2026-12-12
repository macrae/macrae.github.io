"""The landing page's pictures and the tool that makes them.

One promise. The shipped files hold PIXELS ONLY: a phone photo carries the
position it was taken at, and one nearly went out that way in December 2026.
"""
import importlib.util
import pathlib

import pytest

Image = pytest.importorskip("PIL.Image")

ROOT = pathlib.Path(__file__).resolve().parent.parent
LANDING = ROOT / "content" / "assets" / "landing"

_spec = importlib.util.spec_from_file_location(
    "landing_assets", ROOT / "tools" / "landing_assets.py")
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)


def _photo(tmp_path, exif=True):
    """Dark drawing on lighter, unevenly lit paper, with a speck of dust, a
    glint in a line and a location in its metadata: the shape of the real
    input."""
    from PIL import ImageDraw
    im = Image.new("RGB", (900, 400))
    px = im.load()
    for x in range(900):
        for y in range(400):
            shade = 150 + x // 12                       # light falls across it
            px[x, y] = (shade, shade + 4, shade + 14)
    draw = ImageDraw.Draw(im)
    draw.line([(120, 300), (300, 90), (480, 300), (760, 200)], fill=(96, 84, 60), width=22)
    draw.rectangle((57, 37, 59, 39), fill=(30, 30, 30))          # dust, far from the ink
    draw.rectangle((619, 249, 621, 251), fill=(255, 255, 255))   # a glint in the line
    path = tmp_path / "photo.jpg"
    meta = Image.Exif()
    if exif:
        meta[0x010F] = "A Phone"
        meta[0x8825] = {1: "N", 2: (37.0, 46.0, 0.0), 3: "W", 4: (122.0, 25.0, 0.0)}
    im.save(path, "JPEG", quality=92, exif=meta)
    return path


def _no_metadata(path):
    with Image.open(path) as im:
        assert len(im.getexif()) == 0, f"{path.name} carries EXIF"
        extra = set(im.info) - {"jfif", "jfif_version", "jfif_unit", "jfif_density",
                                "progressive", "progression", "dpi"}
        assert not extra, f"{path.name} carries {sorted(extra)}"


def test_no_shipped_landing_picture_carries_metadata():
    """Prove it by copying the original photo into content/assets/landing/."""
    files = [p for p in LANDING.rglob("*") if p.is_file()] if LANDING.is_dir() else []
    if not files:
        pytest.skip("no landing pictures")
    for path in files:
        _no_metadata(path)
    assert len(files) >= 1


def test_the_banner_is_written_at_each_width_without_the_photos_metadata(tmp_path):
    """Prove it by saving the opened image as it came."""
    src = _photo(tmp_path)
    with Image.open(src) as im:
        assert len(im.getexif()) > 0                    # the input really has it
    written = tool.banner(src, tmp_path / "out", widths=(800, 400))
    assert [n for n, _ in written] == ["banner.jpg", "banner-400.jpg"]
    assert written[0][1][0] == 800 and written[1][1][0] == 400
    for name, _ in written:
        _no_metadata(tmp_path / "out" / name)


def test_the_emblem_is_a_mask_clear_where_the_paper_was(tmp_path, monkeypatch):
    """Opaque on the line, clear on the paper at both the dark and the bright
    end of the sheet, the glint filled and the dust gone. Prove it with one
    flat threshold in place of the lifted paper, or by removing a step."""
    src = _photo(tmp_path)
    with Image.open(src) as im:
        alpha = tool.mask(im)
    assert alpha.mode == "L" and alpha.size == (900, 400)
    assert alpha.getpixel((300, 96)) == 255
    assert alpha.getpixel((620, 250)) == 255, "a glint of the pen left a hole"
    for paper in ((20, 380), (880, 20), (880, 380), (300, 330)):
        assert alpha.getpixel(paper) == 0, paper
    assert alpha.crop((40, 20, 80, 60)).getextrema() == (0, 0), "the dust survived"


def test_the_cut_out_is_cropped_trimmed_sized_and_stripped(tmp_path):
    src = _photo(tmp_path)
    dest = tmp_path / "out" / "emblem.png"
    size = tool.emblem(src, dest, width=600)
    with Image.open(dest) as im:
        assert im.size == size and size[0] == 600 and im.mode == "LA"
        alpha = im.getchannel("A")
        assert alpha.getextrema() == (0, 255)
        box = alpha.point(lambda v: 255 if v > 128 else 0).getbbox()
        assert box[0] < 30 and box[2] > size[0] - 30        # trimmed to the ink
    _no_metadata(dest)
    # A crop that leaves the ink out finds nothing, and says so.
    with pytest.raises(SystemExit, match="found no ink"):
        tool.emblem(src, tmp_path / "none.png", crop=(0.9, 0.9, 1.0, 1.0))
