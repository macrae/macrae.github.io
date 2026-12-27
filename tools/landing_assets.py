"""The landing page's pictures: a banner and an emblem -> content/assets/landing/.

HAND-RUN (`make landing BANNER=... EMBLEM=...`; either or both). Never part
of `make site`: it needs Pillow and reads files outside this repository.

    banner      any wide photo  ->  banner.jpg and banner-<half>.jpg, so a
                phone does not fetch the large one.
    emblem      a photo of a DRAWING in ink on paper (a logo, a tag, a mark)
                ->  emblem.png, an ALPHA MASK: opaque where the ink was,
                clear where the paper was. The page paints it with CSS in
                its own text colour, so one file serves light and dark.

ONLY PIXELS CROSS. A phone photo carries where it was taken; every output
here is drawn into a new image and saved with no metadata, and a test reads
the shipped files to hold that. The original is copied to archive/landing/,
which git ignores, so the source is kept and never published.

The page finds the banner through `banner:` in content/fragments/home.md;
this tool only makes the files.

AN EMBLEM IS NOT A SIGNATURE. This tool once cut Sean's handwritten
signature out of a photo for the landing page. He had it removed the same
day (12 December 2026): a signature on a public page can be copied and
used. What he chose in its place is a drawing he made to stand for his name
(a graffiti S, a crown, a tag). Never feed this tool a signature, and never
call its output one.
"""
import argparse
import pathlib
import shutil

from PIL import Image, ImageChops, ImageFilter, ImageOps

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "content" / "assets" / "landing"
ORIGINALS = ROOT / "archive" / "landing"

BANNER_W = (2016, 1008)     # the large one and the one a phone fetches
BANNER_QUALITY = 80

EMBLEM_W = 600              # three times the widest it is shown (12.5rem)
# The mask's soft edge in sixteen steps rather than 256. On a line drawing the
# eye cannot tell, and the file is a quarter of the size (113 KB -> 29 KB).
ALPHA_STEP = 17
# How far below the paper a pixel must be before it counts as ink (0-255, in
# its most-changed channel). Below LO is paper; above HI is solid ink; between
# is the soft edge that keeps a line from looking cut out with scissors.
LO, HI = 30, 62
# Working width. Every size below is in pixels AT THIS WIDTH, so a photo from
# any camera is treated alike.
WORK_W = 2000
SPECK = 5       # anything narrower than this, away from any line, is dust
PIT = 5         # holes smaller than this inside a line are glints of the pen


def paper(im):
    """The paper with the ink lifted off: what each pixel would be if nothing
    were drawn there. Paper is lighter than ink in every channel, so a wide
    maximum removes the lines and a blur smooths what is left; it follows the
    light falling across the sheet, which a single threshold cannot."""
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
    depth = depth.filter(ImageFilter.GaussianBlur(1.2))   # the pen's sparkle
    span = HI - LO
    alpha = depth.point(lambda v: 0 if v <= LO else 255 if v >= HI
                        else round(255 * (v - LO) / span))
    # PITS. A metallic pen glints, and a glint is as light as paper. Closing
    # (grow, then shrink by the same amount) fills holes smaller than the
    # line and leaves its outline where it was.
    alpha = (alpha.filter(ImageFilter.MaxFilter(PIT))
                  .filter(ImageFilter.MinFilter(PIT)))
    # DUST. Erode until specks are gone, grow what survived back past its old
    # edge, and keep the mask only inside that: lines are untouched, anything
    # that was never near a line is cleared.
    near = (alpha.filter(ImageFilter.MinFilter(SPECK))
                 .filter(ImageFilter.MaxFilter(4 * SPECK + 1)))
    return ImageChops.darker(alpha, near)


def emblem(src, dest, crop=None, width=EMBLEM_W):
    """The cut-out: trimmed to the ink, black with the mask as its alpha.
    `crop` is (left, top, right, bottom) as fractions of the upright photo,
    for leaving out a table edge or a shadow before the ink is looked for."""
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")     # as it was held
    if crop:
        l, t, r, b = crop
        im = im.crop((round(l * im.width), round(t * im.height),
                      round(r * im.width), round(b * im.height)))
    im = im.resize((WORK_W, round(im.height * WORK_W / im.width)), Image.LANCZOS)
    alpha = mask(im)
    box = alpha.point(lambda v: 255 if v > 128 else 0).getbbox()
    if box is None:
        raise SystemExit(f"{src}: found no ink. Is it dark drawing on lighter paper?")
    pad = round(0.015 * alpha.width)
    box = (max(0, box[0] - pad), max(0, box[1] - pad),
           min(alpha.width, box[2] + pad), min(alpha.height, box[3] + pad))
    alpha = alpha.crop(box)
    alpha = alpha.resize((width, round(alpha.height * width / alpha.width)), Image.LANCZOS)
    alpha = alpha.point(lambda v: round(v / ALPHA_STEP) * ALPHA_STEP)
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
    ap.add_argument("--banner", type=pathlib.Path)
    ap.add_argument("--emblem", type=pathlib.Path)
    ap.add_argument("--crop", help="for --emblem: left,top,right,bottom as "
                    "fractions of the upright photo, e.g. 0,0.15,1,1")
    args = ap.parse_args(argv)
    if not (args.banner or args.emblem):
        ap.error("give --banner, --emblem or both")
    if args.banner:
        for name, size in banner(args.banner, OUT):
            print(f"{name}  {size[0]}x{size[1]}  -> content/assets/landing/")
        keep(args.banner, "banner")
    if args.emblem:
        crop = tuple(float(x) for x in args.crop.split(",")) if args.crop else None
        size = emblem(args.emblem, OUT / "emblem.png", crop)
        keep(args.emblem, "emblem")
        print(f"emblem.png  {size[0]}x{size[1]}  -> content/assets/landing/")
    print("originals kept in archive/landing/ (not in git). "
          "Name the files in content/fragments/home.md.")


if __name__ == "__main__":
    main()
