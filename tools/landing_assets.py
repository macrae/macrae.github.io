"""The landing page's banner -> content/assets/landing/.

HAND-RUN (`make landing BANNER=...`). Never part of `make site`: it needs
Pillow and reads a file outside this repository.

    banner      any wide photo  ->  banner.jpg and banner-<half>.jpg, so a
                phone does not fetch the large one.

ONLY PIXELS CROSS. A phone photo carries where it was taken; every output
here is drawn into a new image and saved with no metadata, and a test reads
the shipped files to hold that. The original is copied to archive/landing/,
which git ignores, so the source is kept and never published.

The page finds the banner through `banner:` in content/fragments/home.md;
this tool only makes the files.

NO SIGNATURE. This tool once cut a handwritten signature out of a photo for
the landing page. Sean had it removed the same day (12 December 2026): a
signature on a public page can be copied and used. Do not add one back.
"""
import argparse
import pathlib
import shutil

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "content" / "assets" / "landing"
ORIGINALS = ROOT / "archive" / "landing"

BANNER_W = (2016, 1008)     # the large one and the one a phone fetches
BANNER_QUALITY = 80


def banner(src, dest_dir, widths=BANNER_W):
    """The banner at each width. The first is `banner.jpg`; the rest carry
    their width in the name. Never enlarged past the source."""
    written = []
    with Image.open(src) as im:
        im = im.convert("RGB")
        for i, width in enumerate(widths):
            width = min(width, im.width)
            sized = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
            clean = Image.new("RGB", sized.size)
            clean.paste(sized)                           # pixels only
            name = "banner.jpg" if i == 0 else f"banner-{widths[i]}.jpg"
            dest_dir.mkdir(parents=True, exist_ok=True)
            clean.save(dest_dir / name, "JPEG", quality=BANNER_QUALITY,
                       optimize=True, progressive=True)
            written.append((name, clean.size))
    return written


def keep(src, name):
    """The original, beside the repository and outside it."""
    ORIGINALS.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, ORIGINALS / (name + pathlib.Path(src).suffix.lower()))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--banner", type=pathlib.Path, required=True)
    args = ap.parse_args(argv)
    for name, size in banner(args.banner, OUT):
        print(f"{name}  {size[0]}x{size[1]}  -> content/assets/landing/")
    keep(args.banner, "banner")
    print("original kept in archive/landing/ (not in git). "
          "Name the file in content/fragments/home.md.")


if __name__ == "__main__":
    main()
