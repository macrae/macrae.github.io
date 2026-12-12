"""The landing page's pictures: a signature and a banner -> content/assets/landing/.

HAND-RUN (`make landing SIG=... BANNER=...`; either may be given alone).
Never part of `make site`: it needs Pillow and reads files outside this
repository.

    signature   a photo of ink on paper  ->  signature.png, an ALPHA MASK:
                opaque where the ink was, clear where the paper was. The page
                paints it with CSS in its own text colour, so one file serves
                light and dark and any palette that comes later.
    banner      any wide photo  ->  banner.jpg and banner-<half>.jpg, so a
                phone does not fetch the large one.

ONLY PIXELS CROSS. A phone photo carries where it was taken (the signature
photo of December 2026 held GPS coordinates); every output here is drawn
into a new image and saved with no metadata, and a test reads the shipped
files to hold that. The originals are copied to archive/landing/, which git
ignores, so the source of each asset is kept and never published.

The page finds these through `banner:` and `signature:` in
content/fragments/home.md; this tool only makes the files.
"""
import argparse
import pathlib
import shutil

from PIL import Image, ImageChops, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "content" / "assets" / "landing"
ORIGINALS = ROOT / "archive" / "landing"

SIGNATURE_W = 1200          # screen resolution, not print: it is a signature
BANNER_W = (2016, 1008)     # the large one and the one a phone fetches
BANNER_QUALITY = 80

# How far below the paper a pixel must be before it counts as ink (0-255, in
# its most-changed channel). Below LO is paper; above HI is solid ink; between
# is the soft edge that keeps the stroke from looking cut out with scissors.
LO, HI = 30, 60
# Anything narrower than this (in source pixels) with no stroke beside it is
# dust or paper grain, not writing.
SPECK = 9
# Holes smaller than this inside a stroke are glints of the pen, not gaps.
PIT = 7


def paper(im):
    """The paper with the ink lifted off: what each pixel would be if nothing
    were written there. Paper is lighter than ink in every channel, so a wide
    maximum removes the strokes and a blur smooths what is left; it follows
    the light falling across the sheet, which a single threshold cannot."""
    small = im.resize((max(1, im.width // 8), max(1, im.height // 8)), Image.BOX)
    lifted = small.filter(ImageFilter.MaxFilter(31)).filter(ImageFilter.GaussianBlur(12))
    return lifted.resize(im.size, Image.BICUBIC)


def mask(im):
    """A photo of ink on lighter paper -> one "L" image, 255 where the ink is.
    Pure: image in, image out."""
    im = im.convert("RGB")
    darker = ImageChops.subtract(paper(im), im)        # how far below the paper
    r, g, b = darker.split()
    depth = ImageChops.lighter(ImageChops.lighter(r, g), b)
    depth = depth.filter(ImageFilter.GaussianBlur(1.6))   # the pen's sparkle
    span = HI - LO
    alpha = depth.point(lambda v: 0 if v <= LO else 255 if v >= HI
                        else round(255 * (v - LO) / span))
    # PITS. A metallic pen glints, and a glint is as light as paper. Closing
    # (grow, then shrink by the same amount) fills holes smaller than the
    # stroke and leaves its outline where it was.
    alpha = (alpha.filter(ImageFilter.MaxFilter(PIT))
                  .filter(ImageFilter.MinFilter(PIT)))
    # DUST. Erode until specks are gone, grow what survived back past its
    # old edge, and keep the mask only inside that: strokes are untouched,
    # anything that was never near a stroke is cleared.
    near = (alpha.filter(ImageFilter.MinFilter(SPECK))
                 .filter(ImageFilter.MaxFilter(2 * SPECK + 1)))
    return ImageChops.darker(alpha, near)


def signature(src, dest, width=SIGNATURE_W):
    """The cut-out: trimmed to the ink, black with the mask as its alpha."""
    with Image.open(src) as im:
        alpha = mask(im)
    box = alpha.point(lambda v: 255 if v > 128 else 0).getbbox()
    if box is None:
        raise SystemExit(f"{src}: found no ink. Is it dark writing on lighter paper?")
    pad = round(0.02 * alpha.width)
    box = (max(0, box[0] - pad), max(0, box[1] - pad),
           min(alpha.width, box[2] + pad), min(alpha.height, box[3] + pad))
    alpha = alpha.crop(box)
    height = round(alpha.height * width / alpha.width)
    alpha = alpha.resize((width, height), Image.LANCZOS)
    out = Image.new("LA", alpha.size, 0)
    out.putalpha(alpha)
    dest.parent.mkdir(parents=True, exist_ok=True)
    out.save(dest, "PNG", optimize=True)
    return out.size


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
    ap.add_argument("--signature", type=pathlib.Path)
    ap.add_argument("--banner", type=pathlib.Path)
    args = ap.parse_args(argv)
    if not (args.signature or args.banner):
        ap.error("give --signature, --banner or both")
    if args.signature:
        size = signature(args.signature, OUT / "signature.png")
        keep(args.signature, "signature")
        print(f"signature.png  {size[0]}x{size[1]}  -> content/assets/landing/")
    if args.banner:
        for name, size in banner(args.banner, OUT):
            print(f"{name}  {size[0]}x{size[1]}  -> content/assets/landing/")
        keep(args.banner, "banner")
    print("originals kept in archive/landing/ (not in git). "
          "Name the files in content/fragments/home.md.")


if __name__ == "__main__":
    main()
