"""Pictures hold PIXELS ONLY, everywhere under content/.

A phone photo carries the position it was taken at, the time and the phone.
The landing pictures, the heroes and the Fambam cards each had a tool and a
test; a photo dropped into a page's body had neither. This is the one check
for all of them, and `tools/photo.py` is the way in.
"""
import importlib.util
import pathlib

import pytest

Image = pytest.importorskip("PIL.Image")

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
RASTER = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".tif", ".tiff", ".bmp"}
# What we cannot read, we cannot vouch for: these never ship.
UNREADABLE = {".heic", ".heif", ".dng", ".cr2", ".cr3", ".nef", ".arw", ".raf"}
# How the file is laid out, as Pillow reports it. Everything else in `info`
# is something a camera, a phone or an editor wrote about the picture.
STRUCTURE = {
    "jfif", "jfif_version", "jfif_unit", "jfif_density", "progressive", "progression", "dpi",
    "background", "loop", "duration", "version", "extension", "transparency",
    "interlace", "gamma", "timestamp",
}

_spec = importlib.util.spec_from_file_location("photo_tool", ROOT / "tools" / "photo.py")
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)


def carried(path):
    """What a picture file holds besides its pixels: a list, empty when clean."""
    found = []
    with Image.open(path) as im:
        exif = im.getexif()
        if len(exif):
            found.append("EXIF")
        if exif.get_ifd(0x8825):
            found.append("a GPS position")
        found += sorted(str(k) for k in set(im.info) - STRUCTURE)
    return found


def _phone_photo(tmp_path, name="IMG 4032 (1).jpg", size=(4000, 3000)):
    """Shaped like the real input: large, held sideways, with a place in it."""
    im = Image.new("RGB", size, (200, 60, 40))
    im.paste((40, 60, 200), (0, 0, size[0] // 2, size[1]))      # blue on the left
    meta = Image.Exif()
    meta[0x010F] = "A Phone"
    meta[0x0112] = 6                                    # turn it a quarter to see it upright
    meta[0x8825] = {1: "N", 2: (37.0, 46.0, 0.0), 3: "W", 4: (122.0, 25.0, 0.0)}
    path = tmp_path / name
    im.save(path, "JPEG", quality=90, exif=meta, comment=b"shot at home")
    return path


def test_the_check_sees_what_a_phone_writes(tmp_path):
    """The guard on the guard: a check that finds nothing in a phone photo
    would pass every file in the repository."""
    found = carried(_phone_photo(tmp_path))
    assert "EXIF" in found and "a GPS position" in found and "comment" in found


def test_no_picture_under_content_carries_metadata():
    """Prove it by copying a phone photo anywhere under content/."""
    checked = 0
    for path in sorted(CONTENT.rglob("*")):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        assert suffix not in UNREADABLE, (
            f"{path.relative_to(ROOT)}: run it through tools/photo.py, do not copy it in")
        if suffix in RASTER:
            found = carried(path)
            assert not found, (
                f"{path.relative_to(ROOT)} carries {', '.join(found)}: "
                f"run the original through tools/photo.py")
            checked += 1
    assert checked >= 100


def test_a_photo_is_written_upright_small_and_bare(tmp_path):
    """Prove it by saving the opened image as it came, or by dropping the
    turn: stripping the metadata first leaves the picture on its side."""
    src = _phone_photo(tmp_path)
    assert carried(src)                                 # the input really has it
    dest, size = tool.write(src, tmp_path / "out")
    assert dest.name == "img-4032-1.webp"
    assert size == (1200, 1600), "turned upright, long edge at the limit"
    assert carried(dest) == []
    with Image.open(dest) as im:
        assert im.size == size
        top, bottom = im.convert("RGB").getpixel((600, 200)), im.convert("RGB").getpixel((600, 1400))
    assert top[2] > 150 > top[0], "the left of the sensor is the top of the picture"
    assert bottom[0] > 150 > bottom[2]


def test_a_small_picture_is_not_enlarged_and_keeps_its_transparency(tmp_path):
    src = tmp_path / "Cut Out.png"
    Image.new("RGBA", (300, 200), (10, 20, 30, 0)).save(src, pnginfo=_text("Software", "An Editor"))
    assert "Software" in carried(src)
    dest, size = tool.write(src, tmp_path / "out")
    assert dest.name == "cut-out.webp" and size == (300, 200)
    assert carried(dest) == []
    with Image.open(dest) as im:
        assert im.convert("RGBA").getpixel((5, 5))[3] == 0


def _text(key, value):
    from PIL import PngImagePlugin
    info = PngImagePlugin.PngInfo()
    info.add_text(key, value)
    return info


def test_a_wide_gamut_profile_is_converted_not_shipped(tmp_path):
    ImageCms = pytest.importorskip("PIL.ImageCms")
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    src = tmp_path / "profiled.jpg"
    Image.new("RGB", (400, 300), (120, 130, 140)).save(src, "JPEG", icc_profile=profile)
    assert "icc_profile" in carried(src)
    dest, _ = tool.write(src, tmp_path / "out")
    assert carried(dest) == []


def test_a_photo_goes_beside_its_page(monkeypatch, tmp_path):
    work, posts = tmp_path / "work", tmp_path / "posts"
    for page in (work / "lab", work / "lab" / "server", posts / "an-essay"):
        page.mkdir(parents=True)
        (page / "index.md").write_text("---\n---\n")
    monkeypatch.setattr(tool, "WORK", work)
    monkeypatch.setattr(tool, "POSTS", posts)
    assert tool.home("lab") == work / "lab"
    assert tool.home("lab/server") == work / "lab" / "server"
    assert tool.home("an-essay") == posts / "an-essay" / "media"
    with pytest.raises(SystemExit):
        tool.home("nowhere")
