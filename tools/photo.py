"""A photograph for a page: pixels only, sized for the column, beside its page.

HAND-RUN. Never part of `make site`: it needs Pillow.

    .venv/bin/python tools/photo.py <page> <photo> [<photo> ...]
    make photo TO=<page> SRC="<photo> [<photo> ...]"

`<page>` is a piece (`mana-map`), a page of one (`mana-map/cardbert`) or an
essay (`kochs-snowflake`). Each photo is written as WebP next to that page's
`index.md` (an essay's go in its `media/`), under the source's own name made
safe for an address, and the line to paste into the page is printed.

A phone photo says where it was taken, when, and on which phone. None of that
is copied: the picture is turned the way the phone meant it (that is in the
metadata too, so it is applied before the metadata goes), moved to sRGB if it
was in a wider space, scaled down to MAX_EDGE, and saved from its pixels
alone. `tests/test_photos.py` reads every picture under `content/` and fails
on one that carries anything else, so a photo copied in by hand is caught.

The tool cannot see what is IN the picture. A face, a house number, a letter
on a desk or a screen in the background is yours to look for.

HEIC (what an iPhone saves) is read through macOS's `sips`.
"""
import io
import pathlib
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageCms, ImageOps

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = ROOT / "content" / "work"
POSTS = ROOT / "content" / "posts"
MAX_EDGE = 1600             # twice the measure, for a dense screen
QUALITY = 82
SUFFIX = ".webp"
HEIC = {".heic", ".heif"}


def home(page):
    """The directory a page's pictures live in."""
    if (WORK / page / "index.md").exists():
        return WORK / page
    if "/" not in page and (POSTS / page / "index.md").exists():
        return POSTS / page / "media"
    raise SystemExit(f"no piece, page of a piece or essay called {page!r}")


def name(source):
    """`IMG 4032 (1).HEIC` -> `img-4032-1.webp`."""
    stem = re.sub(r"[^a-z0-9]+", "-", pathlib.Path(source).stem.lower()).strip("-")
    return (stem or "photo") + SUFFIX


def opened(source):
    """The picture as Pillow reads it, HEIC by way of sips."""
    source = pathlib.Path(source).expanduser()
    if source.suffix.lower() not in HEIC:
        with Image.open(source) as im:
            im.load()
            return im.copy()
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp) / "photo.png"
        done = subprocess.run(["sips", "-s", "format", "png", str(source), "--out", str(out)],
                              capture_output=True, text=True)
        if done.returncode or not out.exists():
            raise SystemExit(f"could not read {source.name} (HEIC needs macOS's sips): "
                             f"{done.stderr.strip()}")
        with Image.open(out) as im:
            im.load()
            return im.copy()


def srgb(im):
    """A wide-gamut photo, moved to sRGB so it looks the same with no profile."""
    profile = im.info.get("icc_profile")
    if not profile:
        return im
    try:
        return ImageCms.profileToProfile(
            im, ImageCms.ImageCmsProfile(io.BytesIO(profile)),
            ImageCms.createProfile("sRGB"), outputMode=im.mode)
    except (ImageCms.PyCMSError, OSError, ValueError):
        return im                                        # an odd profile: keep the numbers


def clean(im, max_edge=MAX_EDGE):
    """Upright, sRGB, no larger than max_edge, and nothing but pixels."""
    im = ImageOps.exif_transpose(im)                     # BEFORE the metadata goes
    mode = "RGBA" if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info else "RGB"
    im = srgb(im.convert(mode))
    if max(im.size) > max_edge:
        scale = max_edge / max(im.size)
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    out = Image.new(mode, im.size)
    out.paste(im)                                        # a new image holds no info
    return out


def write(source, directory, max_edge=MAX_EDGE):
    dest = pathlib.Path(directory) / name(source)
    out = clean(opened(source), max_edge)
    dest.parent.mkdir(parents=True, exist_ok=True)
    out.save(dest, "WEBP", quality=QUALITY, method=6)
    return dest, out.size


def main(argv):
    if len(argv) < 3:
        raise SystemExit(__doc__)
    directory = home(argv[1].strip("/"))
    in_media = directory.name == "media" and directory.parent.parent == POSTS
    seen = set()
    for source in argv[2:]:
        if name(source) in seen:
            raise SystemExit(f"two photos would both be written as {name(source)}")
        seen.add(name(source))
    for source in argv[2:]:
        dest, size = write(source, directory)
        link = ("media/" if in_media else "") + dest.name
        print(f"{dest.relative_to(ROOT)}  {size[0]}x{size[1]}  {dest.stat().st_size // 1024} KB")
        print(f"    ![describe the picture here]({link})")


if __name__ == "__main__":
    main(sys.argv)
