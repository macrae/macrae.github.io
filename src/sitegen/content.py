"""The corpus: the single source of what exists.

Nothing downstream touches the filesystem to discover content. Everything is
parsed once, here, and handed on as an immutable Corpus — which is what makes
the build a pure function of content/ and therefore byte-identically
repeatable.

EVERY DIRECTORY WALK IS SORTED. `Path.glob` yields filesystem order, which on
one machine is creation order and on another is inode order; an unsorted walk
produces a different feed, a different index and a different set of bytes on a
colleague's laptop than on yours, and the byte-diff gate would then fail for a
reason nobody could reproduce.

This module also enforces the laws that span FILES rather than living inside
one, which is why they cannot be in frontmatter.py: a slug matching its own
directory, no two posts claiming one URL, and every path a post declares
actually existing on disk.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import frontmatter, spec

ROOT = Path(__file__).resolve().parent.parent.parent
CONTENT = ROOT / "content"
POSTS = CONTENT / "posts"
WORK = CONTENT / "work"
FRAGMENTS = CONTENT / "fragments"


@dataclass(frozen=True)
class Entry:
    """One authored thing: an essay or a piece."""
    slug: str
    kind: str                 # "essay" | "piece" | "piece_page"
    meta: dict
    body: str
    directory: Path
    parent: str = ""          # a piece_page's piece; "" for everything else

    @property
    def title(self):
        return self.meta["title"]

    @property
    def date(self):
        return self.meta["date"]

    @property
    def status(self):
        return self.meta["status"]

    @property
    def published(self):
        return self.meta["status"] == "published"

    @property
    def category(self):
        return self.meta.get("category")

    @property
    def tags(self):
        return tuple(self.meta.get("tags", ()))

    @property
    def interactive(self):
        return bool(self.meta.get("scripts"))

    @property
    def _where(self):
        if self.kind == "piece_page":
            return {"slug": self.parent, "page": self.slug}
        return {"slug": self.slug}

    @property
    def url(self):
        return spec.url_for(self.kind, **self._where)

    @property
    def output_path(self):
        return spec.path_for(self.kind, **self._where)


@dataclass(frozen=True)
class Corpus:
    essays: tuple = ()
    pieces: tuple = ()
    fragments: dict = field(default_factory=dict)
    all_entries: tuple = ()
    # {piece slug: (its released pages, in order)}. NOT in `all_entries`: a
    # chapter is reached through its piece, not listed on Work beside it, and
    # carries no tags for by_tag() to index.
    subpages: dict = field(default_factory=dict)

    def pages_of(self, piece):
        return self.subpages.get(piece.slug, ())

    def every_page(self):
        """Every authored page the build writes: entries, then pieces' pages."""
        out = list(self.all_entries)
        for slug in sorted(self.subpages):
            out.extend(self.subpages[slug])
        return tuple(out)

    def find(self, slug):
        """The entry with this slug, or None. Slugs are unique across essays
        and pieces; `load` refuses a collision."""
        for e in self.all_entries:
            if e.slug == slug:
                return e
        return None

    def by_category(self):
        out = {}
        for e in self.essays:
            if e.category:
                out.setdefault(e.category, []).append(e)
        return {k: tuple(v) for k, v in sorted(out.items())}

    def by_tag(self):
        # ALL entries, not just essays: a tag page at /tags/<tag>/ indexes
        # anything carrying that tag, and a piece whose tag had no page
        # would link into a void. Categories deliberately do NOT work this
        # way -- they live under /writing/ and index writing only.
        out = {}
        for e in self.all_entries:
            for t in e.tags:
                out.setdefault(t, []).append(e)
        return {k: tuple(v) for k, v in sorted(out.items())}


class ContentError(ValueError):
    pass


@dataclass(frozen=True)
class Fragment:
    """An authored block embedded in a GENERATED page.

    It carries optional front matter so it can declare its own provenance: the
    landing page's intro is authored prose living inside a page nothing else
    authors. FRAGMENT_KEYS is all it may set; everything else about a fragment
    is decided by the page that embeds it.
    """
    meta: dict
    body: str


def subpage_dirs(directory):
    """A piece's pages: its immediate subdirectories that hold an index.md.
    Sorted. Any other subdirectory is just the piece's own files."""
    return sorted(p for p in directory.iterdir()
                  if p.is_dir() and (p / "index.md").exists())


def _load_subpages(piece, include_unpublished):
    """The pages of one piece, in `order`.

    EACH DECLARES ITS OWN MARK AND ITS OWN STATUS. Status is the point: three
    chapters released and the rest staged. The mark is not inherited from the
    piece, for the reason no mark is ever a default -- a chapter nobody decided
    about must not be published as though somebody had.
    """
    pages = _load_dir(piece.directory, "piece_page", include_unpublished,
                      parent=piece.slug, only=subpage_dirs(piece.directory))
    orders = {}
    for page in pages:
        n = int(page.meta["order"])
        if n in orders:
            raise ContentError(
                f"{page.directory}: order {n} is already taken by "
                f"{orders[n]!r}. Two pages at one position would sort by slug, "
                "which is nobody's intention.")
        orders[n] = page.slug
    return tuple(sorted(pages, key=lambda p: int(p.meta["order"])))


def _load_dir(base, kind, include_unpublished, parent="", only=None):
    entries = []
    if not base.exists():
        return entries
    directories = only if only is not None else sorted(
        p for p in base.iterdir() if p.is_dir())
    for directory in directories:
        index = directory / "index.md"
        if not index.exists():
            raise ContentError(
                f"{directory}: has no index.md. An entry is a DIRECTORY so its "
                "figures, scripts and data sit beside it and move with it when "
                "it is renamed.")
        meta, body = frontmatter.load(index, kind=kind)

        if meta["slug"] != directory.name:
            raise ContentError(
                f"{index}: slug is {meta['slug']!r} but the directory is "
                f"{directory.name!r}. The directory name is the URL; they must agree.")
        # Essays only: they live at the top level. A piece lives under
        # /pieces/, where nothing generated competes for its name.
        if kind == "essay" and meta["slug"] in spec.RESERVED_SLUGS:
            raise ContentError(
                f"{index}: slug {meta['slug']!r} is reserved. "
                + ("That path would shadow the Mana Map project, which lives at "
                   f"{spec.MANAMAP_URL} — link to it, do not occupy its name."
                   if meta["slug"] in ("mana-map", "manamap") else
                   "A generated page already owns that top-level path."))

        for key in ("fallback", "hero"):
            rel = meta.get(key)
            if rel and not (directory / rel).exists():
                raise ContentError(f"{index}: {key} names {rel!r}, which does not exist")
        for entry in meta.get("scripts", []):
            src = entry["src"]
            if not (directory / src).resolve().exists():
                raise ContentError(
                    f"{index}: script {src!r} does not exist. Scripts must be "
                    "committed local files.")
        for rel in list(meta.get("styles", [])) + list(meta.get("data", [])):
            if not (directory / rel).resolve().exists():
                raise ContentError(f"{index}: declares {rel!r}, which does not exist")

        entry = Entry(slug=meta["slug"], kind=kind, meta=meta, body=body,
                      directory=directory, parent=parent)
        # The preview adds STAGED work, never archived: archived is "kept in
        # the repository and shown nowhere", and a preview that showed it put
        # retired essays back in "Read next" and on the landing page.
        if entry.published or (include_unpublished and entry.meta["status"] == "staged"):
            entries.append(entry)
    return entries


def load(include_unpublished=False):
    """Read content/ into a Corpus. The ONLY filesystem discovery in the build.

    `include_unpublished` exists for the local preview and is threaded through
    the SAME renderer rather than a second code path — a renderer kept behind a
    flag is a renderer nobody is testing.
    """
    essays = _load_dir(POSTS, "essay", include_unpublished)
    pieces = _load_dir(WORK, "piece", include_unpublished)

    seen = {}
    for e in essays + pieces:
        if e.slug in seen:
            raise ContentError(f"two entries claim the slug {e.slug!r}")
        seen[e.slug] = e
        for alias in e.meta.get("aliases", []):
            key = alias.strip("/")
            if key in seen:
                raise ContentError(f"alias {alias!r} on {e.slug!r} collides with {key!r}")

    # Newest first, slug breaking ties so two posts on one day cannot reorder
    # between machines.
    essays.sort(key=lambda e: (e.date, e.slug), reverse=True)
    pieces.sort(key=lambda e: (e.date, e.slug), reverse=True)

    fragments = {}
    if FRAGMENTS.exists():
        for path in sorted(FRAGMENTS.glob("*.md")):
            fragments[path.stem] = _fragment(path)

    # Only a RELEASED piece's pages load: `pieces` is already filtered, so a
    # published chapter of a staged book stays where the book is.
    subpages = {}
    for piece in pieces:
        # A PIECE WITH PAGES IS WALKED BY ITS TRAIL, never a list at the foot
        # (Sean, 12 December 2026). Checked whatever the pages' status, so a
        # piece cannot start showing a different shape the day one is released.
        if subpage_dirs(piece.directory) and not piece.meta.get("trail"):
            raise ContentError(
                f"{piece.directory / 'index.md'}: has pages but no `trail:`. "
                "A piece with pages names them in one line under its date; "
                "`trail:` is this page's name in that line.")
        pages = _load_subpages(piece, include_unpublished)
        if pages:
            subpages[piece.slug] = pages

    return Corpus(essays=tuple(essays), pieces=tuple(pieces),
                  fragments=fragments, all_entries=tuple(essays + pieces),
                  subpages=subpages)


# What a fragment may declare: its provenance, and (for the landing page) the
# hand-set featured slots.
# What only the landing page's fragment may declare. Each names a FILE under
# content/assets/ or a choice from a closed list: the page is restyled by
# editing home.md and swapping files, never by editing the renderer.
HOME_KEYS = ("featured", "portrait", "portrait_alt",
             "banner", "banner_alt", "banner_focus", "emblem", "intro")
FRAGMENT_KEYS = frozenset({"disclosure", "mark", *HOME_KEYS})
# How the landing page's words may be set. "entry" is a dictionary entry: a
# headword, its part of speech, a rule, numbered senses (design.py, .sm-entry).
INTROS = ("entry",)
# `banner_focus`: the point of the picture that survives cropping, as CSS
# object-position in percentages ("64% 0"). Nothing else is accepted, because
# the value is written into a style attribute.
_FOCUS = re.compile(r"^\d{1,3}%? \d{1,3}%?$")
ASSETS = CONTENT / "assets"


def _fragment(path):
    """A fragment's optional front matter, which may declare ONLY FRAGMENT_KEYS.

    The full entry validator is wrong here -- a fragment has no title, slug, date
    or status, and demanding them would make the landing page's intro pretend to
    be a page. So the block is parsed and a short list of keys is allowed, which
    keeps a typo from silently becoming a claim.
    """
    meta, body = frontmatter.parse_keys(
        path.read_text(encoding="utf-8"), str(path), allowed=FRAGMENT_KEYS)
    for item in meta.get("disclosure", []):
        if item not in spec.DISCLOSURES:
            raise ContentError(
                f"{path}: disclosure {item!r} is not in spec.DISCLOSURES "
                f"({', '.join(spec.DISCLOSURES)})")
    if "mark" in meta and meta["mark"] not in spec.AUTHORED_MARKS:
        raise ContentError(
            f"{path}: mark {meta['mark']!r} is not one an authored block may "
            f"carry ({', '.join(spec.AUTHORED_MARKS)})")
    for key in HOME_KEYS:
        if key in meta and path.stem != "home":
            raise ContentError(f"{path}: `{key}` is legal only in home.md")
    if "portrait" in meta:
        # A committed, pre-optimised file. The build resizes nothing.
        if not (ASSETS / meta["portrait"]).is_file():
            raise ContentError(
                f"{path}: portrait names {meta['portrait']!r}, which is not a "
                "file under content/assets/")
        if not meta.get("portrait_alt", "").strip():
            raise ContentError(
                f"{path}: a portrait needs `portrait_alt`. It is the one "
                "picture on the page that is not decoration.")
    elif "portrait_alt" in meta:
        raise ContentError(f"{path}: `portrait_alt` with no `portrait`")
    for key in ("banner", "emblem"):
        if key in meta and not (ASSETS / meta[key]).is_file():
            raise ContentError(
                f"{path}: {key} names {meta[key]!r}, which is not a file under "
                "content/assets/. `make landing` writes them.")
    if "banner" in meta:
        if not meta.get("banner_alt", "").strip():
            raise ContentError(
                f"{path}: a banner needs `banner_alt`, the words that stand in "
                "for the picture.")
    elif "banner_alt" in meta or "banner_focus" in meta:
        raise ContentError(f"{path}: `banner_alt` / `banner_focus` with no `banner`")
    if "banner_focus" in meta and not _FOCUS.match(meta["banner_focus"]):
        raise ContentError(
            f"{path}: banner_focus {meta['banner_focus']!r} is not two "
            "percentages, across then down (for example `64% 0`).")
    if "intro" in meta and meta["intro"] not in INTROS:
        raise ContentError(
            f"{path}: intro {meta['intro']!r} is not one of {', '.join(INTROS)}")
    return Fragment(meta=meta, body=body)


def fragment(corpus, name):
    """A named authored block embedded in a GENERATED page.

    This is the escape hatch that keeps 'a page is authored or generated, never
    both' honest. The fragment is its own file with its own key, so a
    regenerated list can never clobber an edited sentence.
    """
    if name not in corpus.fragments:
        raise ContentError(
            f"no fragment named {name!r} in content/fragments/. "
            f"Have: {', '.join(sorted(corpus.fragments)) or '(none)'}")
    return corpus.fragments[name].body
