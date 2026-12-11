"""The registry, and nothing else.

Every vocabulary this site has is closed and lives here: what pages exist, what
they are called, where they are written, which are authored and which are
generated. Nothing in this module does work — it is looked up, never called for
an effect.

TWO RULES THIS FILE EXISTS TO ENFORCE:

A PAGE IS AUTHORED OR GENERATED AND NEVER BOTH. Prose and figures sharing one
key is what made an earlier renderer in a sibling project unmaintainable: a
regeneration would clobber an edited sentence, and there was no way to tell
which half of a page was safe to rewrite. The escape hatch is a FRAGMENT — a
generated page may embed a named file from content/fragments/, which has its
own key and its own file, so the two never overwrite each other.

`url_for` IS THE ONLY PLACE A URL IS CONSTRUCTED. A reader cannot resolve a
broken link by scrolling, so a moved page must break the BUILD, not the site.
tests/test_spec.py greps the renderer modules for hand-built paths and fails on
them.
"""

SITE_URL = "https://seanmacrae.com"
AUTHOR = "Sean MacRae"
TITLE = "Sean MacRae"
# No tagline here: the front page's description, like every other sentence a
# visitor reads, is in content/site.toml (see words.py). This file is structure.

# NOT date.today().year. A computed year is the commonest way a static site
# silently loses byte-identical rebuild, and it does it at midnight on 1 January
# when nobody is looking at the diff gate.
COPYRIGHT_FROM = 2020
COPYRIGHT_TO = 2026

# Code MIT, content CC BY 4.0, with the carve-outs written in the file itself.
# The footer links the FILE, not the license deed, because the carve-outs (the
# comic-book scans are not Sean's to license) are part of the answer.
LICENSE_URL = "https://github.com/macrae/macrae.github.io/blob/main/LICENSE"

MEASURE = "46rem"

# ---------------------------------------------------------------- navigation

# MANA MAP IS A DIFFERENT SITE AT A PATH ON THIS DOMAIN, and this constant is
# the only place that fact is written down. Since 10 December 2026 it is
# served at /manamap/ by ITS OWN Worker, from its own repository
# (macrae/mana-map), whose routes take `/manamap` and `/manamap/*` before this
# site's Worker ever sees the request. Nothing in docs/ is behind that path.
#
# It has moved twice. First a root-relative `/mana-map/`, which resolved only
# because the deploy assembled that repo into this one's output and 404ed
# silently when it stopped; then a GitHub Pages subdomain, retired because it
# published the whole repository. Hence the rules:
#
#   * the link is ABSOLUTE, so the link checker does not look for it in docs/
#     and the scheduled workflow curls it for real;
#   * MANAMAP_PATH is refused to every page this renderer writes
#     (`build.refuse_shadowed`): a file there would be deployed and unreachable;
#   * the Worker and the piece each carry a copy; tests hold both to this.
MANAMAP_PATH = "/manamap/"
MANAMAP_URL = SITE_URL.rstrip("/") + MANAMAP_PATH

# Order is position. An `external` entry is a DEPARTURE — it leaves this site
# entirely, and is styled to say so rather than pretending to be internal
# navigation. The nav carries none at present: Mana Map sat here for a year
# as the only coloured item in the row, so the loudest thing in the site's
# navigation was the way out of it, and on a phone it wrapped onto a second
# line alone. It is reached from its piece under Work.
#
# ONE LINK. The wordmark is home, and Work lists every released piece: the
# essays, the gallery and whatever is built next. Writing, Projects, Gallery
# and About were four doors into a blog; a portfolio has one room. JOURNAL
# JOINS THIS ROW WHEN ITS FIRST POST EXISTS, and not before -- a nav link to
# "Nothing here yet" is a page published to fill space.
NAV = (
    ("work", "Work", "internal", "work"),
)

# ADDRESSES THAT MOVED, and where each went. The Worker answers these with a
# 301 (worker/src/index.js carries a copy; a test holds it to this tuple), and
# the build refuses to write a page underneath one, because the redirect would
# shadow it.
#
#   (old path, new path, match)
#     "exact"  -- that path and nothing below it. /writing/ moved; the category
#                 pages under it did not.
#     "prefix" -- the path and everything below it, the remainder carried over.
#     "all"    -- the path and everything below it, all to one address.
#
# ORDER MATTERS ONLY IN THAT NO ROW MAY SHADOW ANOTHER; a test checks that.
REDIRECTS = (
    ("/writing/",  "/work/", "exact"),
    ("/projects/", "/work/", "prefix"),
    # There is no About page. The work speaks for itself, and the page that
    # used to be here said where its author lives.
    ("/about/",    "/",      "all"),
    # The four ComicsNet essays became chapters of one piece (December 2026).
    # Each was a WordPress permalink with inbound links; `prefix` carries a
    # picture's path over with its page.
    ("/comicsnet/", "/work/comics-classifier/motivation/", "prefix"),
    ("/web-scraping-by-a-data-scientist/", "/work/comics-classifier/scraping/", "prefix"),
    ("/classification-of-characters-on-comic-book-covers/", "/work/comics-classifier/classification/", "prefix"),
    ("/restoration-of-original-drawings-from-comic-book-covers/", "/work/comics-classifier/restoration/", "prefix"),
)

# THE GALLERY'S ADDRESSES. Everything below /gallery/ redirects to /gallery/
# except the picture files; the Worker carries a copy of both prefixes and a
# test holds it to these. GALLERY_PRIVATE is where the one-image pages live:
# the Worker reads them through its assets binding and refuses to serve them
# by address, so no picture has a URL anyone can hold.
GALLERY_OPEN = "/gallery/images/"
# WHAT A VISITOR SEES IT CALLED. Not "Gallery": it is not a collection to
# browse, it is a sample of what he was thinking about. The address stays
# /gallery/, and the private curation grid is still titled Gallery.
GALLERY_NAME = "Midjourney Musings"
# The authored words shown with every picture: content/fragments/<this>.md.
# Optional; absent means no words and no placeholder.
GALLERY_FRAGMENT = "musings"
GALLERY_PRIVATE = "/gallery/_one/"

# ---------------------------------------------------------------- page kinds

# (kind, output path template, source)
#   "authored"  — a human wrote the words; the build must never rewrite them
#   "generated" — derived from the corpus; safe to regenerate on every build
PAGE_KINDS = (
    ("home",       "index.html",                       "generated"),
    ("essay",      "{slug}/index.html",                "authored"),
    # EVERY RELEASED PIECE, on one page. It replaced /writing/ and /projects/.
    ("work",       "work/index.html",                  "generated"),
    # A PIECE IS FREEFORM: a directory under content/work/ whose index.md is
    # markdown, hand-written HTML or both, with its own files beside it. The
    # site adds the header, the type and the provenance mark, and nothing else.
    ("piece",      "work/{slug}/index.html",           "authored"),
    # A PAGE OF A PIECE: a chapter, a section of a report. A directory with
    # its own index.md inside the piece's, and ITS OWN STATUS -- which is how a
    # piece is released in part while the rest stays staged.
    ("piece_page", "work/{slug}/{page}/index.html",    "authored"),
    ("category",   "writing/{category}/index.html",    "generated"),
    ("tag",        "tags/{tag}/index.html",            "generated"),
    # /tags/ had no page: the Worker answered 404 one level above fifteen
    # pages that existed, and nothing anywhere listed the tags.
    ("tags",       "tags/index.html",                  "generated"),
    # The gallery is GENERATED from content/gallery/index.json, which is
    # itself half authored: the ingest tool fills in facts (dimensions,
    # prompt, job id) and never touches the curated half (status, title,
    # tags, collection). Same split as everywhere else, one file rather than
    # two, because an image's facts and its curation are one row.
    #
    # THE PUBLIC GALLERY IS ONE PICTURE AT RANDOM. A visitor is shown a
    # single image with its prompt and can ask for another; they are never
    # shown the collection, cannot search it and cannot choose where they go.
    # The build writes one finished page per published image under
    # GALLERY_PRIVATE and the Worker answers /gallery/ with one of them, picked
    # per request. `gallery` itself is the same page for one fixed image: what
    # the GitHub Pages mirror shows, and what the Worker falls back to.
    ("gallery",    "gallery/index.html",               "generated"),
    ("one",        "gallery/_one/{n}.html",            "generated"),
    ("one_count",  "gallery/_one/count.json",          "generated"),
    # PREVIEW ONLY from here down. The grid, the per-image pages and the
    # series pages are how the archive is curated (`make preview`,
    # tools/curate.py); the release build writes none of them.
    ("image",      "gallery/{slug}/index.html",        "generated"),
    # A SERIES IS THE ARTIFACT. This archive was made by re-running one
    # prompt to see what the model does differently, so the interesting
    # object is often the whole run rather than any frame of it.
    ("series",     "gallery/series/{slug}/index.html", "generated"),
    ("notfound",   "404.html",                         "generated"),
    ("sitemap",    "sitemap.xml",                      "generated"),
    ("robots",     "robots.txt",                       "generated"),
    ("stylesheet", "site.css",                         "generated"),
)

KIND_PATHS = {k: p for k, p, _ in PAGE_KINDS}
KIND_SOURCE = {k: s for k, _, s in PAGE_KINDS}
AUTHORED_KINDS = frozenset(k for k, _, s in PAGE_KINDS if s == "authored")
GENERATED_KINDS = frozenset(k for k, _, s in PAGE_KINDS if s == "generated")

# Files the build writes but must never prune, because nothing generates them
# on a normal pass and deleting them takes the site down.
#
# .nojekyll is for the GitHub Pages MIRROR at macrae.github.io, which serves
# this same docs/ tree from main. Cloudflare ignores it.
PINNED = (".nojekyll",)

# THERE IS NO CNAME FILE, AND THERE MUST NEVER BE ONE. seanmacrae.com is
# served by Cloudflare (wrangler.toml), not by GitHub Pages. A CNAME in docs/
# would tell GitHub the opposite: macrae.github.io would start redirecting to
# seanmacrae.com, and so would every project site under the account
# (macrae.github.io/<repo>/ -> seanmacrae.com/<repo>/), where the Worker has
# nothing to serve. The build never writes one, the prune step deletes a
# stray one, and the validator fails on one.
#
# This replaced a CUSTOM_DOMAIN_LIVE switch that WROTE the CNAME at cutover --
# correct while the plan was to point the domain at GitHub Pages, and exactly
# wrong once the plan became Cloudflare.

# ------------------------------------------------------- closed vocabularies

# PROVISIONAL until curation (plan Phase 3). The WordPress taxonomy is not
# carried over: 10 categories for 12 posts, of which one held 7 and every other
# held 1 or 0, and 27 tags of which 16 were used exactly once. A taxonomy where
# almost every term has one member classifies nothing. The original terms ride
# along in each post's front matter as `wp_categories` / `wp_tags` — raw
# material for this decision, never the decision itself.
CATEGORIES = (
    "data-science",
    "machine-learning",
    "mathematics",
    "culture",
    "practice",
)

CATEGORY_LABELS = {
    "data-science":     "Data Science",
    "machine-learning": "Machine Learning",
    "mathematics":      "Mathematics",
    "culture":          "Culture",
    "practice":         "Practice",
}

TAGS = (
    "comics", "covid-19", "evaluation", "fast-ai", "fractals", "generative",
    "hyperreality", "image-restoration", "latent-space", "model-performance",
    "place", "proof", "satire", "scraping", "teams", "time-series",
)

STATUSES = ("published", "staged", "archived")

# ---------------------------------------------------------------- provenance

# HOW AN ITEM WAS MADE, in one mark shown with its title. Required to publish
# on every authored kind.
#
# ABSENT MUST NEVER MEAN "ALL HUMAN". If omission defaulted to "written without
# AI", every page nobody thought about would silently carry the strongest claim
# on the site. So the field is required and the claim is made by a person, once,
# in a file.
#
#   typewritten   on a typewriter: no spell-check, no AI, no editing tools
#   no-ai         written by Sean with no language model involved
#   ai-assisted   the content is his; a model helped draft or organise it, and
#                 he read and edited every word
#   ai-generated  made by a model from his prompt, and the prompt is shown
MARKS = ("typewritten", "no-ai", "ai-assisted", "ai-generated")

# PROVENANCE MARKS ARE SUSPENDED (Sean, 11 December 2026): "remove all the
# 'Written without AI' or AI tagging mechanisms ... I will need to think about
# how to best handle those". While this is False:
#   - no page shows a mark, a qualifier or a disclosure sentence;
#   - `mark` and `disclosure` are not required to publish;
#   - front matter that still declares them is accepted and kept, so nothing
#     anyone decided is lost while he decides what replaces them.
# Turning it back on restores every rule and every test as they were.
MARKS_SHOWN = False

MARK_LABELS = {
    "typewritten":  "Typewritten",
    "no-ai":        "Written without AI",
    "ai-assisted":  "AI-assisted",
    "ai-generated": "AI-generated",
}

# AN AUTHORED PAGE CANNOT BE `ai-generated` YET. That mark promises the prompt
# is shown and the tool named, and nothing in an authored page's front matter
# can hold either. The gallery can (every record carries both), so the gallery
# is the one place the mark appears until a kind exists that keeps the promise.
AUTHORED_MARKS = ("typewritten", "no-ai", "ai-assisted")

# The slug of the standing piece that explains how this site uses AI. Every
# mark links to it once it exists. None until Sean has written it: a mark that
# links to a page drafted by a model to explain the marks would be its own
# counter-example. A test holds a non-None value to a published piece.
PROVENANCE_PIECE = None

# WHAT IN A PAGE WAS MACHINE-GENERATED, part by part. This is the EVIDENCE
# record under the mark, and two tests hold it to the repository (the gallery's
# `source` field and Midjourney's download filenames). The mark is the claim a
# reader sees; this is what the claim is checked against, and frontmatter
# refuses a pair that disagree: `prose` here means the mark is `ai-assisted`,
# and the other way round.
#
# `disclosure: []` is still written out. Absence is not an answer here either.
#
# `summary` IS SEPARATE FROM `prose` AND THAT IS LOAD-BEARING. The twelve
# migrated essays are the author's own words, but their one-sentence summaries
# were drafted by a model. So a summary flagged here IS NOT RENDERED ANYWHERE
# (render.shown_summary): not as the lede, not in a list, not in a meta tag.
# The essay keeps its `no-ai` mark honestly, and the summary appears the day
# its author writes one and takes the flag off.
DISCLOSURES = ("summary", "prose", "images", "code")

# The qualifier each value adds AFTER the mark, for the two that describe
# something a reader can see on the page. `summary` is hidden and `prose` is
# the mark itself, so neither needs a sentence.
DISCLOSURE_QUALIFIERS = {
    "images": "images AI-generated",
    "code":   "code AI-assisted",
}

# ------------------------------------------------------------ reserved slugs

# Essays live at top-level /<slug>/, so anything else that occupies a top-level
# path must be refused as a slug.
#
# `mana-map` IS STILL RESERVED, FOR A DIFFERENT REASON THAN IT WAS. It used to
# be a URL COLLISION: GitHub served macrae/mana-map at <custom-domain>/mana-map/
# because this was the user site and that was a project site, so emitting
# docs/mana-map/index.html meant two repos fighting over one path and one of
# them silently losing. That mechanism is gone — Mana Map lives at /manamap/
# (`MANAMAP_URL`) and the Worker 301s /mana-map there.
#
# It stays reserved because an essay at /mana-map/ would SHADOW the project in
# the one namespace a reader guesses first, which is a smaller problem than the
# old one and still not worth having.
RESERVED_SLUGS = frozenset({
    "mana-map",          # would shadow MANAMAP_URL; see the note above
    "manamap",           # MANAMAP_PATH: another Worker owns it
    "work", "tags", "gallery", "assets", "index", "404",
    "index.html", "404.html",
    "sitemap.xml", "robots.txt", "site.css", "CNAME", ".nojekyll",
    # Redirected by the Worker (REDIRECTS above), so an essay at any of these
    # would be unreachable. `writing` also still holds the category pages.
    "writing", "projects", "about",
    "comicsnet", "web-scraping-by-a-data-scientist",
    "classification-of-characters-on-comic-book-covers",
    "restoration-of-original-drawings-from-comic-book-covers",
    # The journal's, when it is built.
    "journal",
})


def slugify(text):
    """Lowercase, hyphen-separated, ASCII. Used for tags and heading anchors."""
    import re
    import unicodedata
    text = unicodedata.normalize("NFKD", str(text))
    text = text.encode("ascii", "ignore").decode("ascii").lower()
    # Apostrophes VANISH rather than separating: WordPress slugified
    # "Koch's Snowflake" to kochs-snowflake, and that permalink is one we
    # have to reproduce byte-for-byte or an inbound link breaks.
    text = text.replace("'", "").replace("\u2019", "")
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def path_for(kind, **kw):
    """The output path under the publish root, e.g. 'work/index.html'."""
    if kind not in KIND_PATHS:
        raise KeyError(
            f"unknown page kind {kind!r}. Add it to PAGE_KINDS — this registry "
            "is the only authority on what pages exist.")
    template = KIND_PATHS[kind]
    try:
        return template.format(**kw)
    except KeyError as exc:
        raise KeyError(f"page kind {kind!r} needs {exc} to build its path") from exc


def url_for(kind, **kw):
    """The site-absolute URL for a page. THE ONLY URL CONSTRUCTOR.

    Directory-index pages return a trailing-slash URL ('/work/'), which is
    what WordPress served and therefore what every existing inbound link and
    search result expects. Root files return their own name ('/sitemap.xml').
    """
    path = path_for(kind, **kw)
    if path.endswith("/index.html"):
        return "/" + path[: -len("index.html")]
    if path == "index.html":
        return "/"
    return "/" + path


def absolute(url):
    """Site-absolute path -> fully-qualified URL. For the sitemap and OpenGraph."""
    if url.startswith(("http://", "https://")):
        return url
    return SITE_URL.rstrip("/") + url
