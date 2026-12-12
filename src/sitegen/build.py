"""The build: PLAN, then WRITE, then PRUNE.

Every intended output path is computed to bytes IN MEMORY first, then written,
then every file under the publish root that is not in the plan is deleted.

Two reasons the order is this and not the obvious one.

PRUNE IS WHAT MAKES THE CI GATE TOTAL. A site writes a tree, not one file, so a
renamed slug leaves an orphan docs/old-slug/index.html that nothing rewrites
and `git diff` never notices. Without a prune step the gate is blind to exactly
the change most likely to happen.

PLANNING IN MEMORY MEANS A FAILURE LEAVES THE TREE ALONE. An exception halfway
through writing would otherwise leave a half-built site that looks deployable.

The build must be HERMETIC: no network, no clock, no environment reads. That is
why `make migrate` is a separate target — the property is structural rather
than promised.
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

from . import content, design, render, sitemap, spec

ROOT = Path(__file__).resolve().parent.parent.parent
PUBLISH = ROOT / "docs"


def plan(corpus, *, check_internal=None, include_unpublished=False):
    """{relative path: bytes}. The whole site, computed and not yet written."""
    out = {}

    def put(kind, text, **kw):
        out[spec.path_for(kind, **kw)] = text.encode("utf-8")

    put("home", render.render_home(corpus, include_unpublished))
    put("work", render.render_work(corpus, include_unpublished))
    put("notfound", render.render_404(corpus))
    put("stylesheet", design.stylesheet())
    put("sitemap", sitemap.render_sitemap(corpus))
    put("robots", sitemap.render_robots(corpus))

    for category in corpus.by_category():
        put("category", render.render_category_index(corpus, category),
            category=category)
    for tag in corpus.by_tag():
        put("tag", render.render_tag_index(corpus, tag), tag=tag)
    put("tags", render.render_tags_index(corpus))

    for entry in corpus.essays:
        put("essay", render.render_essay(corpus, entry, check_internal),
            slug=entry.slug)
    for entry in corpus.pieces:
        put("piece", render.render_piece(corpus, entry, check_internal),
            slug=entry.slug)
        pages = corpus.pages_of(entry)
        for n, page in enumerate(pages):
            put("piece_page",
                render.render_piece_page(
                    corpus, entry, page,
                    (pages[n - 1] if n else None,
                     pages[n + 1] if n + 1 < len(pages) else None),
                    check_internal),
                slug=entry.slug, page=page.slug)

    # Assets an entry declares, copied verbatim beside its page. Images are
    # committed PRE-OPTIMISED: resizing at build time would make the output
    # depend on a compiled library's version, and the byte-diff gate would then
    # fail on a machine with a different Pillow.
    for entry in corpus.every_page():
        base = Path(entry.output_path).parent
        for path in entry_files(entry):
            rel = path.relative_to(entry.directory)
            out[str(base / rel)] = path.read_bytes()

    shared = ROOT / "content" / "assets"
    if shared.is_dir():
        for path in sorted(p for p in shared.rglob("*") if p.is_file()):
            out[str(Path("assets") / path.relative_to(shared))] = path.read_bytes()
    refuse_shadowed(out, preview=include_unpublished)
    return out


ESSAY_ASSET_DIRS = ("fig", "js", "data", "media")


def entry_files(entry):
    """The files that travel with an entry, sorted.

    AN ESSAY ships four named directories. A PIECE SHIPS EVERYTHING BESIDE ITS
    index.md: it is freeform and brings its own code, data and pictures, and a
    list of permitted directory names would be a template by another route.
    Dotfiles never ship -- a .DS_Store in the tree is a byte-diff failure on
    the next machine.

    A PIECE DOES NOT SHIP ITS PAGES' DIRECTORIES. Each page ships its own
    files when IT is released; if the piece swept them up, the pictures of a
    staged chapter would be on the server for anyone who guessed the path.
    """
    if entry.kind in ("piece", "piece_page"):
        roots = [entry.directory]
    else:
        roots = [entry.directory / sub for sub in ESSAY_ASSET_DIRS]
    held_back = (set(content.subpage_dirs(entry.directory))
                 if entry.kind == "piece" else set())
    found = []
    for root in roots:
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            rel = path.relative_to(entry.directory)
            if not path.is_file() or rel == Path("index.md"):
                continue
            if entry.directory / rel.parts[0] in held_back:
                continue
            if any(part.startswith(".") for part in rel.parts):
                continue
            found.append(path)
    return sorted(found)


def refuse_shadowed(pages, preview=False):
    """No page may be written underneath a redirect. The Worker answers a
    moved address before it looks for a file, so such a page would be built,
    committed, deployed and unreachable.
"""
    for rel in sorted(pages):
        url = "/" + rel
        if url.startswith(spec.MANAMAP_PATH):
            raise content.ContentError(
                f"{rel}: {spec.MANAMAP_PATH} belongs to Mana Map's own Worker, "
                "which answers before this site's does. Nobody could reach it.")
        for old, new, how in spec.REDIRECTS:
            hit = (url == old + "index.html" if how == "exact"
                   else url.startswith(old))
            if hit:
                raise content.ContentError(
                    f"{rel}: sits under {old}, which the Worker redirects to "
                    f"{new} (spec.REDIRECTS). Nobody could reach it.")


def write(pages, root=PUBLISH, prune=True):
    root.mkdir(parents=True, exist_ok=True)
    written = []
    for rel, blob in sorted(pages.items()):
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_bytes() != blob:
            path.write_bytes(blob)
        written.append(rel)

    # Without .nojekyll, the GitHub Pages mirror runs Jekyll over the tree and
    # silently drops anything whose name starts with an underscore.
    (root / ".nojekyll").write_text("", encoding="utf-8")
    # NO CNAME, ever -- see spec.PINNED. A stray one is pruned below like any
    # other file nothing generated.

    removed = []
    if prune:
        keep = set(pages) | set(spec.PINNED)
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            rel = str(path.relative_to(root))
            if rel not in keep:
                path.unlink()
                removed.append(rel)
        for d in sorted((p for p in root.rglob("*") if p.is_dir()), reverse=True):
            if not any(d.iterdir()):
                d.rmdir()
    return written, removed


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the site into docs/.")
    ap.add_argument("--include-unpublished", action="store_true",
                    help="preview staged and archived entries too (never for deploy)")
    ap.add_argument("--out", default=None, help="write somewhere other than docs/")
    ap.add_argument("--no-prune", action="store_true")
    args = ap.parse_args(argv)

    root = Path(args.out).resolve() if args.out else PUBLISH
    if args.include_unpublished and root == PUBLISH:
        ap.error("--include-unpublished refuses to write docs/: an unpublished "
                 "entry must never reach the deployed tree. Pass --out.")

    corpus = content.load(include_unpublished=args.include_unpublished)
    pages = plan(corpus, include_unpublished=args.include_unpublished)
    written, removed = write(pages, root=root, prune=not args.no_prune)

    print(f"{len(written)} files -> {root.relative_to(ROOT) if root.is_relative_to(ROOT) else root}")
    print(f"  {len(corpus.essays)} essays, {len(corpus.pieces)} pieces, "
          f"{len(corpus.by_category())} categories, {len(corpus.by_tag())} tags")
    if removed:
        print(f"  pruned {len(removed)}: {', '.join(removed[:6])}"
              + (" ..." if len(removed) > 6 else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
