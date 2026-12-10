"""Publish, stage or archive gallery images in bulk, by facet or by id.

Editing 2,431 JSON records by hand is not curation, it is data entry. This
selects with the same facets the gallery filters on, so what you see in
`make preview` is what you can act on:

    python tools/gallery_publish.py --subject goosebumps --year 2023 --dry-run
    python tools/gallery_publish.py --subject goosebumps --year 2023
    python tools/gallery_publish.py --id 8349beae-560-1 --id 841245a4-25e-0
    python tools/gallery_publish.py --subject horror --status archived
    python tools/gallery_publish.py --from staged --dry-run

FILTERS COMBINE WITH AND, like the gallery panel across groups. `--from` is
the one filter on the CURRENT status, and the only way to say "everything I
kept": the facets cannot, because the one facet every image shares is the
collection, and selecting on it would un-archive the 1,872 curated out. --dry-run is
the default posture worth taking on a set this size: it prints what would
change and touches nothing.

Publishing generates the full-size file, because an image marked published
without one renders a broken <img>. That happens here rather than at build
time so the build stays hermetic.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# The short edge a published image must clear. 512 is the level below which an
# image cannot fill a 340px grid cell on a 2x display without visible
# softening; see gallery.CELL_MAX_PX.
MIN_PUBLISH_EDGE = 512
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from sitegen import facets                                        # noqa: E402
from gallery_ingest import INDEX, generate_full_sizes             # noqa: E402


def select(images, wanted, ids=(), from_status=None):
    """The images the filters pick out, in index order.

    `ids` wins outright when given. Otherwise AND across facet groups, OR
    within one -- the same semantics the gallery panel uses -- and then
    `from_status`, which narrows to images CURRENTLY in that status.
    """
    matched = []
    for img in images:
        if ids:
            if img["id"] in ids:
                matched.append(img)
            continue
        if from_status and img.get("status") != from_status:
            continue
        f = facets.for_image(img)
        if all(any(v in f.get(group, []) for v in values)
               for group, values in wanted.items()):
            matched.append(img)
    return matched


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--status", default="published",
                    choices=("published", "staged", "archived"))
    ap.add_argument("--from", dest="from_status",
                    choices=("published", "staged", "archived"),
                    help="only images currently in this status")
    ap.add_argument("--id", action="append", default=[], help="exact image id")
    ap.add_argument("--collection")
    ap.add_argument("--year")
    ap.add_argument("--subject", action="append", default=[])
    ap.add_argument("--style", action="append", default=[])
    ap.add_argument("--material", action="append", default=[])
    ap.add_argument("--light", action="append", default=[])
    ap.add_argument("--condition", action="append", default=[])
    ap.add_argument("--orientation", choices=("square", "landscape", "portrait"))
    ap.add_argument("--limit", type=int, help="take only the first N matches")
    ap.add_argument("--allow-low-res", action="store_true",
                    help=f"publish below {MIN_PUBLISH_EDGE}px anyway")
    ap.add_argument("--skip-low-res", action="store_true",
                    help=f"leave images below {MIN_PUBLISH_EDGE}px as they are "
                         "and publish the rest")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    data = json.loads(INDEX.read_text(encoding="utf-8"))
    images = data["images"]

    wanted = {k: v for k, v in (
        ("collection", [args.collection] if args.collection else []),
        ("year", [args.year] if args.year else []),
        ("orientation", [args.orientation] if args.orientation else []),
        ("subject", args.subject), ("style", args.style),
        ("material", args.material), ("light", args.light),
        ("condition", args.condition),
    ) if v}

    if not wanted and not args.id and not args.from_status:
        ap.error("give at least one filter, --from or --id, or everything matches")

    matched = select(images, wanted, ids=set(args.id), from_status=args.from_status)

    if args.limit:
        matched = matched[:args.limit]

    changing = [i for i in matched if i.get("status") != args.status]

    # A RESOLUTION FLOOR ON PUBLISHING, and only on publishing -- staging or
    # archiving a small image is fine, it is putting one on the live site that
    # is not. 393 images in this archive are 256x256 early Midjourney grid
    # quadrants with no larger original anywhere in the capture; stretched into
    # a grid cell on a retina screen they read as a broken site rather than an
    # old one. Nothing stopped them reaching the live tree before this; that the
    # 15 published images are all 1024px was luck, not a rule.
    if args.status == "published" and not args.allow_low_res:
        low = [i for i in changing
               if min(i.get("width") or 0, i.get("height") or 0) < MIN_PUBLISH_EDGE]
        if low and args.skip_low_res:
            print(f"skipping {len(low)} under {MIN_PUBLISH_EDGE}px; they keep "
                  f"their current status")
            changing = [i for i in changing if i not in low]
            low = []
        if low:
            print(f"\nREFUSED: {len(low)} of {len(changing)} are under "
                  f"{MIN_PUBLISH_EDGE}px on their short edge:")
            for img in low[:8]:
                print(f"  {img['width']}x{img['height']}  "
                      f"{(img.get('prompt') or '')[:56]}")
            if len(low) > 8:
                print(f"  ... and {len(low) - 8} more")
            print("\nThe source really is that small -- no larger original "
                  "exists. Narrow the selection, or pass --allow-low-res if "
                  "you want them published as they are.")
            return 2
    print(f"{len(matched)} matched, {len(changing)} would change to {args.status}")
    for img in changing[:12]:
        print(f"  {img.get('status','?'):10} -> {args.status:10} "
              f"{(img.get('title') or img.get('prompt') or '')[:60]}")
    if len(changing) > 12:
        print(f"  ... and {len(changing) - 12} more")

    if args.dry_run or not changing:
        if args.dry_run:
            print("\n--dry-run: nothing written")
        return 0

    for img in changing:
        img["status"] = args.status
    INDEX.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nwrote {len(changing)} change(s)")

    if args.status == "published":
        print("generating full-size files...")
        return generate_full_sizes()
    return 0


if __name__ == "__main__":
    sys.exit(main())
