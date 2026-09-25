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

from dataclasses import dataclass, field
from pathlib import Path

from . import frontmatter, spec

ROOT = Path(__file__).resolve().parent.parent.parent
CONTENT = ROOT / "content"
POSTS = CONTENT / "posts"
PROJECTS = CONTENT / "projects"
PAGES = CONTENT / "pages"
FRAGMENTS = CONTENT / "fragments"


@dataclass(frozen=True)
class Entry:
    """One authored thing: an essay, a project page, or a standalone page."""
    slug: str
    kind: str                 # "essay" | "project" | "about"
    meta: dict
    body: str
    directory: Path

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
    def url(self):
        return spec.url_for(self.kind, slug=self.slug)

    @property
    def output_path(self):
        return spec.path_for(self.kind, slug=self.slug)


@dataclass(frozen=True)
class Corpus:
    essays: tuple = ()
    projects: tuple = ()
    fragments: dict = field(default_factory=dict)
    all_entries: tuple = ()

    # NOT IN `all_entries`, deliberately. That tuple drives by_tag() and the
    # sitemap's per-entry loop, and About belongs in neither: it carries no
    # tags, and the sitemap already lists /about/ among its fixed pages. Adding
    # it there would publish the URL twice.
    about: object = None

    def by_category(self):
        out = {}
        for e in self.essays:
            if e.category:
                out.setdefault(e.category, []).append(e)
        return {k: tuple(v) for k, v in sorted(out.items())}

    def by_tag(self):
        # ALL entries, not just essays: a tag page at /tags/<tag>/ indexes
        # anything carrying that tag, and a project whose tag had no page
        # would link into a void. Categories deliberately do NOT work this
        # way -- they live under /writing/ and index writing only.
        out = {}
        for e in self.all_entries:
            for t in e.tags:
                out.setdefault(t, []).append(e)
        return {k: tuple(v) for k, v in sorted(out.items())}

    def latest_date(self):
        """The newest date in the corpus. The feed's <updated> uses this and
        never the clock — a feed stamped with 'now' changes on every build and
        destroys the byte-identical rebuild."""
        dates = [e.date for e in self.essays] or ["1970-01-01"]
        return max(dates)


class ContentError(ValueError):
    pass


@dataclass(frozen=True)
class Fragment:
    """An authored block embedded in a GENERATED page.

    It carries optional front matter so it can declare its own provenance: the
    landing page's intro is authored prose living inside a page nothing else
    authors, and `disclosure` is the only key it may set. Everything else about a
    fragment is decided by the page that embeds it.
    """
    meta: dict
    body: str


def _load_dir(base, kind, include_unpublished):
    entries = []
    if not base.exists():
        return entries
    for directory in sorted(p for p in base.iterdir() if p.is_dir()):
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
        if kind == "essay" and meta["slug"] in spec.RESERVED_SLUGS:
            raise ContentError(
                f"{index}: slug {meta['slug']!r} is reserved. "
                + ("That path would shadow the Mana Map project, which lives at "
                   f"{spec.MANAMAP_URL} — link to it, do not occupy its name."
                   if meta["slug"] == "mana-map" else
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
                      directory=directory)
        if entry.published or include_unpublished:
            entries.append(entry)
    return entries


def load(include_unpublished=False):
    """Read content/ into a Corpus. The ONLY filesystem discovery in the build.

    `include_unpublished` exists for the local preview and is threaded through
    the SAME renderer rather than a second code path — a renderer kept behind a
    flag is a renderer nobody is testing.
    """
    essays = _load_dir(POSTS, "essay", include_unpublished)
    projects = _load_dir(PROJECTS, "project", include_unpublished)

    # Standalone pages. There is exactly one kind of these today and its output
    # path is already a PAGE_KIND, so the directory name IS the kind. About used
    # to have no home at all: `render_about` hunted `all_entries` for a slug,
    # which meant the only way to write one was to file it under content/
    # projects/ and have build.py skip emitting /projects/about/ -- a page that
    # would still have appeared in the Projects index, linking nowhere.
    pages = {e.slug: e for e in _load_dir(PAGES, "about", include_unpublished)}
    for slug in pages:
        if slug != "about":
            raise ContentError(
                f"content/pages/{slug}/: the only standalone page this build "
                f"knows how to place is 'about'. Add a PAGE_KIND first.")

    seen = {}
    for e in essays + projects:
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
    projects.sort(key=lambda e: (e.date, e.slug), reverse=True)

    fragments = {}
    if FRAGMENTS.exists():
        for path in sorted(FRAGMENTS.glob("*.md")):
            fragments[path.stem] = _fragment(path)

    return Corpus(essays=tuple(essays), projects=tuple(projects),
                  fragments=fragments, all_entries=tuple(essays + projects),
                  about=pages.get("about"))


def _fragment(path):
    """A fragment's optional front matter, which may declare ONLY `disclosure`.

    The full entry validator is wrong here -- a fragment has no title, slug, date
    or status, and demanding them would make the landing page's intro pretend to
    be a page. So the block is parsed and exactly one key is allowed, which keeps
    a typo from silently becoming a claim.
    """
    meta, body = frontmatter.parse_keys(
        path.read_text(encoding="utf-8"), str(path), allowed={"disclosure"})
    for item in meta.get("disclosure", []):
        if item not in spec.DISCLOSURES:
            raise ContentError(
                f"{path}: disclosure {item!r} is not in spec.DISCLOSURES "
                f"({', '.join(spec.DISCLOSURES)})")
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
