"""The gallery.

TWO GALLERIES COME OUT OF THIS FILE, and a visitor only ever meets the first.

  PUBLIC   one picture at random: `render_one`. No grid, no filters, no
           script, no address per picture. The build writes a page per
           published image and the Worker hands out one per visit.
  PREVIEW  the grid, the filters, the series and per-image pages, described
           below. `make preview` only, never deployed: it is how the archive
           is curated (tools/curate.py), and curation needs to see everything.

The grid used to be the public page. A wall of five hundred generated pictures
reads as slop however well it filters; one picture and its prompt reads as a
choice. What follows describes the preview grid.

A STATIC JSON INDEX, NOT THE DATABASE. Filtering happens instantly with no
round trip, it works offline, and there is nothing running to break. D1 stays
the right tool for genuinely large or server-queried data; routing a few
hundred images through an API to justify having built one would make the page
slower and the system bigger for nothing.

THIS IS THE FIRST PAGE ON THE SITE THAT SHIPS JAVASCRIPT, and it earns it:
filters, a lightbox and a slideshow cannot be done without it. It obeys the
same contract an essay would -- the script is local and committed, there is no
inline code anywhere, and the <noscript> path is a real grid of real links to
real per-image pages, not an apology. With JavaScript off you can still browse
every image, read every prompt, and follow every tag.
"""

import hashlib
import json
import re
from pathlib import Path

from . import chrome, facets, spec
from . import words as site_words   # `words` is a parameter name below
from .chrome import esc

ROOT = Path(__file__).resolve().parent.parent.parent
INDEX = ROOT / "content" / "gallery" / "index.json"
IMAGES = ROOT / "content" / "gallery" / "images"

# Declared here rather than in front matter, because the gallery is a
# generated page with no front matter of its own. validate.py reads this, so
# the allowlist and the page cannot drift apart.
SCRIPTS = ("gallery.js",)


def by_date(images):
    """NEWEST FIRST. An archive spanning four years is unreadable in filename
    order, which is what it was sorted by. Undated images sort last rather
    than being treated as ancient -- absent is not a date."""
    return sorted(images,
                  key=lambda i: (i.get("date") or "0000-00-00", i["file"]),
                  reverse=True)


def load(include_unpublished=False, order="date"):
    """Published images, or everything when previewing.

    `make preview` threads the same flag the posts use, so an archive of a few
    thousand staged images can be BROWSED in the real gallery -- facets,
    lightbox and all -- which is the only practical way to curate it. It is
    the same renderer with a different filter, never a second code path, and
    the build refuses to write docs/ with the flag set.

    `order` is "date": newest first, which is the only order the gallery
    offers. "similarity" walks the `order` field tools/gallery_themes.py
    writes -- prompts grouped by meaning -- and is kept because the field is
    still computed and the walk is still tested; nothing in the UI asks for it
    since the sort toggle was removed.

    IF ANY IMAGE LACKS AN ORDER, THE WHOLE LIST FALLS BACK TO DATE. A
    half-similar grid is worse than an unsorted one: the reader cannot tell
    which half is which, and the defect looks like taste.
    """
    if not INDEX.exists():
        return []
    data = json.loads(INDEX.read_text(encoding="utf-8"))
    images = data.get("images", [])
    if include_unpublished:
        out = [i for i in images if i.get("status") != "archived"]
    else:
        out = [i for i in images if i.get("status") == "published"]
    if order == "similarity" and all(isinstance(i.get("order"), int) for i in out):
        return sorted(out, key=lambda i: (i["order"], i["file"]))
    return by_date(out)


THEMES_AUTO = ROOT / "content" / "gallery" / "themes-auto.json"
THEMES = ROOT / "content" / "gallery" / "themes.json"


def theme_labels():
    """{theme slug: what to print}. AUTHORED, in themes.json.

    The slug is the data: it is the filter value, the fragment in the URL
    and the key the clustering tool renames. The label is only what a
    reader sees, so a proper noun can keep its capitals and its punctuation
    ("X-Men: Storm") without the slug having to carry them. A theme with
    no label prints its slug with the hyphens opened out.
    """
    if not THEMES.exists():
        return {}
    return json.loads(THEMES.read_text(encoding="utf-8")).get("labels") or {}


def theme_label(slug, labels=None):
    labels = theme_labels() if labels is None else labels
    return labels.get(slug) or slug.replace("-", " ")


def clause(text, limit):
    """The first `limit` characters of a prompt, cut at a word, with an
    ellipsis when anything was cut. Series pages used a hard slice and
    titled themselves "...emerging from a cocoon in a lush gar"."""
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    head = text[:limit]
    if text[limit] != " ":            # the cut landed inside a word: drop it
        head = head.rsplit(" ", 1)[0]
    return head.rstrip(" ,;:.!?-\u2013") + "\u2026"


def when(iso):
    """'2023-04-04' -> '4 April 2023', the way an essay dateline says it."""
    from .render import human_date
    return human_date(iso)

# How far the selection may drift before the themes are worth refitting. Any
# tolerance at all is the point: this archive is curated continuously, so a
# warning that fired on a single archive click would be noise, and noise is
# how a real warning stops being read.
DRIFT_PROMPTS = 5


def theme_drift():
    """A line to print when the committed themes no longer fit the selection.

    Returns None when they still do. This was a TEST until it started failing
    for the entirely correct reason that more images had been archived --
    `dazzler is named after ['dazzler'] but only 57% of its 7 prompts mention
    it`. A red suite is the wrong way to say "your themes are stale": it reads
    as a defect, it blocks a build that is otherwise fine, and the thing to do
    about it is one command.
    """
    if not THEMES_AUTO.exists() or not INDEX.exists():
        return None
    fit = (json.loads(THEMES_AUTO.read_text(encoding="utf-8")).get("fit")
           or {})
    was = set(fit.get("keys") or ())
    if not was:
        return None
    data = json.loads(INDEX.read_text(encoding="utf-8"))
    live = {i["id"] for i in data.get("images", [])
            if i.get("status") != "archived"}
    now = {series_of(i) for i in data.get("images", [])
           if i["id"] in live and not series_of(i).startswith("job:")}
    gone, fresh = was - now, now - was
    if len(gone) + len(fresh) < DRIFT_PROMPTS:
        return None
    bits = []
    if gone:
        bits.append(f"{len(gone)} fitted prompt(s) fully archived since")
    if fresh:
        bits.append(f"{len(fresh)} new prompt(s) never fitted")
    return (f"themes: fit on {fit.get('prompts')} prompts / "
            f"{fit.get('images')} images; {' and '.join(bits)}. "
            f"Run `make themes` to refit.")


PARAMS_RE = re.compile(r"--(\w+)(?:\s+(\S+))?")


def slug_for(image):
    return Path(image["file"]).stem


def series_of(image):
    """The prompt TEXT, parameters stripped -- the thing held constant.

    Re-running a prompt is how this archive was made: the same words, a
    different seed, sometimes a tweaked parameter. So the unit that means
    something is the prompt, not the file. 2,342 images are 404 prompts; 183
    of those are a single four-image grid and the rest are deliberate
    re-runs, the largest explored 52 times.
    """
    text = PARAMS_RE.sub(" ", image.get("prompt") or "")
    text = re.sub(r"[^a-z0-9 ]+", " ", text.lower()).strip()[:120]
    if text:
        return text
    # NO TEXT PROMPT AT ALL. 43 images here were generated from an image
    # prompt alone, so their Description is nothing but parameters. Lumping
    # them under one "untitled" series would collapse 43 unrelated pictures
    # into a single idea, which is the opposite of what this grouping is for.
    # Each becomes its own series, keyed on its job.
    return "job:" + (image.get("job_id") or image.get("id") or "")


def collections(images):
    out = {}
    for i in images:
        if i.get("collection"):
            out.setdefault(i["collection"], []).append(i)
    return dict(sorted(out.items()))


def tags(images):
    out = {}
    for i in images:
        for t in i.get("tags", []):
            out.setdefault(t, []).append(i)
    return dict(sorted(out.items()))


RESERVED_IMAGE_SLUGS = frozenset({"series", "images"})


def series_slug(key):
    """A stable, readable path for a series.

    The hash suffix is not decoration: two prompts can slugify identically
    once punctuation goes, and a collision here would merge two runs into one
    page -- the same class of bug that once merged 542 images onto 135 files.
    """
    import hashlib
    base = spec.slugify(key)[:70].strip("-") or "series"
    return f"{base}-{hashlib.sha1(key.encode()).hexdigest()[:6]}"


def series_groups(images):
    """{key: [images]} newest-first, only runs with more than one take."""
    out = {}
    for i in images:
        out.setdefault(series_of(i), []).append(i)
    return {k: v for k, v in out.items() if len(v) > 1}


def series_index(images):
    """{series key: [slugs]}, newest first within each."""
    out = {}
    for i in images:
        out.setdefault(series_of(i), []).append(slug_for(i))
    return out


def walk_order(images):
    """The order previous/next walk: newest first, but a run stays together.

    The first time a prompt is reached, every take of it follows at once, in
    the order the series page lists them. A reader stepping through take 1
    of 7 therefore reaches take 2, not whatever else was made that afternoon.
    """
    by_run = {}
    for i in images:
        by_run.setdefault(series_of(i), []).append(i)
    out, done = [], set()
    for i in images:
        key = series_of(i)
        if key in done:
            continue
        done.add(key)
        out.extend(by_run[key])
    return out


def _client_index_with_facets(images, per_image):
    """The smallest thing the filter needs, including each image's facets so
    the browser never has to re-derive them."""
    return [{
        "s": slug_for(i),
        "f": i["file"],
        "a": i.get("title") or "",
        "p": (i.get("prompt") or "")[:400],
        "x": f,
        "r": series_of(i),
        "rs": series_slug(series_of(i)),
        # A STAGED IMAGE HAS ONLY A THUMBNAIL. The lightbox must know which
        # file exists; asking for the other one gave a 404 and an empty frame
        # with the prompt sitting underneath it.
        "t": i["thumb"],
        "hf": 1 if (IMAGES / i["file"]).exists() else 0,
    } for i, f in zip(images, per_image)]


def _client_index(images):
    """The smallest thing the filter needs. Kept lean on purpose: this is
    inlined into the page as a data island, and a few hundred rows of prompt
    text is the difference between a fast first paint and a slow one."""
    return [{
        "s": slug_for(i),
        "f": i["file"],
        "t": i["thumb"],
        "w": i["width"],
        "h": i["height"],
        "a": i.get("title") or "",
        "c": i.get("collection") or "",
        "g": i.get("tags", []),
        "p": i.get("prompt", "")[:400],
    } for i in images]


def _best_file(image):
    """The largest file that EXISTS for this image.

    Full sizes are generated when an image is published, so a staged one has
    only its thumbnail. Linking to the full size regardless renders an empty
    frame -- and on the per-image page, an empty frame with the prompt
    underneath it, which reads as a broken site rather than an uncurated one.
    """
    return image["file"] if (IMAGES / image["file"]).exists() else image["thumb"]


# The widest a grid cell gets: `minmax(230px, 1fr)` with auto-fill, inside a
# 108rem page. An image narrower than this would be stretched to fill its cell.
CELL_MAX_PX = 340


def _tile(image, labels=None):
    """One tile.

    `data-id` is load-bearing: the curation server identifies an image by it,
    and without it the archive button posted a null id, the server correctly
    answered 404, and the X appeared to do nothing at all. `data-staged` dims
    it in the preview so curating is not guesswork about what is already live.
    """
    s = slug_for(image)
    staged = "" if image.get("status") == "published" else ' data-staged="1"'
    alt = image.get("title") or (image.get("prompt") or "")[:120] or "Untitled"
    # The hero reads this to offer the image's theme as a live filter.
    theme = ""
    if image.get("theme"):
        theme = (f' data-theme="{esc(image["theme"])}"'
                 f' data-theme-label="{esc(theme_label(image["theme"], labels))}"')

    # NEVER SHOW AN IMAGE LARGER THAN IT IS. 393 images in this archive are
    # 256x256 -- early Midjourney grid quadrants -- and no larger original
    # exists anywhere in the capture; the source really is that small. Stretched
    # into a 340px cell they read as blurry, which looks like a rendering fault
    # rather than what it is. Capped, they are simply smaller and sharp. The cap
    # goes on the TILE, not the <img>, so the staged corner-mark and the archive
    # button stay registered to the picture instead of floating beside it.
    cap = ""
    if image.get("width") and image["width"] < CELL_MAX_PX:
        # An EXPLICIT width, not max-width, and `min(...)` so a narrow screen
        # still wins. The tile must not need its image to have loaded in order
        # to have a size: `width:100%` on the <img> depends on this element,
        # so leaving the tile to fit its content is circular and resolves to
        # zero until the image arrives.
        cap = (f' style="width:min({image["width"]}px,100%);'
               f'margin-inline:auto"')
    # A WRAPPER, NOT A LINK. The tile used to be the <a> itself, and the
    # script then appended a "7 takes" link and two arrow buttons INSIDE it:
    # interactive content nested in interactive content, which HTML forbids
    # and keyboards handle unpredictably. The link is now one child; the
    # badge, the arrows and the archive button are its siblings.
    return (f'<div class="sm-tile" data-slug="{esc(s)}" data-id="{esc(image["id"])}"'
            f'{staged}{theme}{cap}>'
            f'<a class="sm-tile-link" href="{esc(spec.url_for("image", slug=s))}">'
            f'<img src="{esc("/gallery/images/" + image["thumb"])}" '
            f'alt="{esc(alt)}" width="{image["width"]}" height="{image["height"]}" '
            f'loading="lazy" decoding="async">'
            f'</a></div>')


# Collections whose images a model produced. A collection absent from this map
# is NOT assumed to be generated -- that is the point of naming them.
GENERATED_COLLECTIONS = {"midjourney"}

# `collection` is a lowercase slug; a sentence naming a company should spell it
# the way the company does.
COLLECTION_LABELS = {"midjourney": "Midjourney"}


def _label(key):
    return COLLECTION_LABELS.get(key, key)


def _mark(image):
    """The mark for one picture: AI-generated when its collection is a
    generative one, nothing otherwise. Its prompt is on the page beside it and
    its collection names the tool, which is what the mark promises."""
    if image.get("collection") in GENERATED_COLLECTIONS:
        return chrome.mark("ai-generated")
    return ""


def _provenance(images):
    """The gallery's disclosure, computed from the records it is rendering."""
    present = {i.get("collection") for i in images if i.get("collection")}
    generated = sorted(present & GENERATED_COLLECTIONS)
    human = sorted(present - GENERATED_COLLECTIONS)
    if generated and not human:
        text = (f"Every image here was generated with "
                f"{', '.join(_label(g) for g in generated)} from the prompt "
                f"shown beside it.")
    elif generated and human:
        text = (f"Images in {', '.join(_label(g) for g in generated)} were "
                f"machine-generated from "
                f"the prompt shown beside them; the rest were not.")
    else:
        text = "Nothing here was machine-generated."
    # The mark leads only when it is TRUE OF EVERYTHING here. A mixed
    # collection gets the sentence alone, which says which part is which.
    lead = (chrome.mark("ai-generated") + " " if generated and not human else "")
    return f'<p class="sm-disclosure">{lead}{esc(text)}</p>'


def _collection_mark(images):
    """The gallery header's mark, shown only when it is true of every picture."""
    if spec.MARKS_SHOWN and images and all(_mark(i) for i in images):
        return f'<p class="sm-meta sm-gallery-mark">{chrome.mark("ai-generated")}</p>'
    return ""


# ------------------------------------------------------------ one at random

# Which facet groups are worth a word under the picture. The rest (year,
# shape, model version, aspect ratio) are how a grid is FILTERED, and there is
# no grid: under one picture they are noise.
ONE_TAG_GROUPS = ("tag", "subject", "material", "condition", "light", "style")


def one_order(images):
    """The published images in the order their pages are numbered: by id.

    NOT BY DATE. The number is an address the Worker picks at random and
    nobody else ever sees, so the only thing asked of the order is that it
    does not depend on how the list arrived."""
    return sorted(images, key=lambda i: i["id"])


def fixed_pick(images):
    """The one image the STATIC /gallery/ page shows: what a visitor gets where
    there is no Worker to choose (the GitHub Pages mirror), or when it fails.

    The lowest hash of the id, so it is arbitrary, the same on every build,
    and does not move when an unrelated image is published or archived."""
    if not images:
        return None
    return min(images, key=lambda i: (
        hashlib.sha256(i["id"].encode("utf-8")).hexdigest(), i["id"]))


def one_tags(image, labels=None):
    """The words under the picture: its theme, then its hand tags and what the
    lexicon found in its prompt. Plain words, in a fixed order, no duplicates."""
    out = []
    theme = image.get("theme")
    if theme and theme != "unsorted":
        out.append(theme_label(theme, labels))
    found = facets.for_image(image)
    for group in ONE_TAG_GROUPS:
        for value in found.get(group, ()):
            if value.lower() not in {o.lower() for o in out}:
                out.append(value)
    return out


def render_one(image, labels=None, words=""):
    """THE WHOLE PUBLIC GALLERY: a hero shot of one picture, and a way to ask
    for another.

    THE PROMPT IS THERE AND CLOSED. It sits with the tags inside a <details>
    that the visitor has to open: the page is the picture first, and the words
    that made it are for whoever asks. No script does this; a closed <details>
    is the browser's own. The mark stays in the open, because how a thing was
    made is said with it and not on request.

    NOTHING HERE LEADS ANYWHERE BUT BACK TO /gallery/. The tags are words and
    not links, there is no previous or next, no count and no address for the
    picture: the visitor gets a slice, never the collection.

    `words` is the authored block shown under every picture (the musings
    fragment, already rendered with its own mark), or "".
    """
    prompt = image.get("prompt") or ""
    alt = image.get("title") or clause(prompt, 120)
    img = (f'<img src="{esc("/gallery/images/" + _best_file(image))}" '
           f'alt="{esc(alt)}" width="{image["width"]}" height="{image["height"]}" '
           f'decoding="async">')
    tags = "".join(f"<li>{esc(t)}</li>" for t in one_tags(image, labels))
    meta = [f'<h1 class="sm-one-name">{esc(spec.GALLERY_NAME)}</h1>']
    if _mark(image):
        meta.append(_mark(image))
        meta.append(esc(_label(image["collection"])))
    again = (f'<a class="sm-one-again" href="{esc(spec.url_for("gallery"))}">'
             f'{site_words.get("musings.another")}</a>')
    reveal = ""
    if prompt or tags:
        reveal = (
            '<details class="sm-one-reveal"><summary>'
            f'<span class="sm-one-show">{site_words.get("musings.show_prompt")}</span>'
            f'<span class="sm-one-hide">{site_words.get("musings.hide_prompt")}</span></summary>'
            + (f'<p class="sm-one-prompt">{esc(prompt)}</p>' if prompt else "")
            + (f'<ul class="sm-one-tags">{tags}</ul>' if tags else "")
            + '</details>')
    body = (
        '<article class="sm-one">'
        f'<figure class="sm-one-figure">{img}</figure>'
        '<div class="sm-one-words">'
        f'<div class="sm-meta sm-one-meta">{" <span>&middot;</span> ".join(meta)}</div>'
        f'<p class="sm-one-nav">{again}</p>'
        + reveal
        + '</div>'
        + words
        + '</article>')
    # The canonical address is /gallery/ on every one of these, and none of
    # them names its picture in the head: no description, no share image.
    return chrome.page(title=spec.GALLERY_NAME, body=body, current="gallery",
                       url=spec.url_for("gallery"), wide="full")


def render_gallery(corpus, include_unpublished=False):
    images = load(include_unpublished)
    if not images:
        body = ('<h1 class="sm-title">Gallery</h1>'
                '<p class="sm-lede">Nothing published yet.</p>')
        return chrome.page(title="Gallery", body=body, current="gallery",
                           url=spec.url_for("gallery"), wide=True)

    groups, per_image = facets.panel(images)

    # THE FACETS ARE RENDERED SERVER-SIDE AS REAL LINKS. Each pill is an <a>
    # to the gallery with a filter in the fragment, so with JavaScript off it
    # is still a readable, linkable index of what the collection contains -- it
    # just does not filter in place. The script upgrades them to buttons.
    #
    # THEY USED TO LIVE IN A 210px SIDEBAR, which is why they were capped at
    # twelve values a group with the rest folded into a <details>, and why the
    # secondary groups were folded away entirely. Across the full width of the
    # page there is room to show all of it at once, so the caps are gone: the
    # header is now the whole filter, and the page below it is nothing but
    # pictures.
    # More values than this and the group is given the whole row.
    WIDE_GROUP = 12

    labels = theme_labels()

    def pill(group, value, count):
        # A THEME PRINTS ITS LABEL, not its slug. Every other group's values
        # are the facet's own vocabulary (`x-men`, `hyper-realistic`) and
        # print as written.
        text = theme_label(value, labels) if group["key"] == "theme" else value
        return (f'<li><a class="sm-pill" data-group="{esc(group["key"])}" '
                f'data-value="{esc(value)}" '
                f'href="{esc(spec.url_for("gallery"))}#{esc(group["key"])}='
                f'{esc(value)}">{esc(text)}<span>{count}</span></a></li>')

    def render_group(group, values=None, label=None):
        pills = "".join(pill(group, v, c)
                        for v, c in (group["values"] if values is None
                                     else values))
        lead = ' data-primary="1"' if group.get("primary") else ""
        # A GROUP WITH MANY VALUES GETS THE FULL WIDTH. Theme has 25 and in a
        # two-column box it stood 407px tall, which set the height of the whole
        # first row and pushed the random image below the fold. Across the page
        # the same 25 pills take two lines.
        if len(group["values"]) > WIDE_GROUP:
            lead += ' data-wide="1"'
        return (f'<section class="sm-facet" data-kind="{esc(group["kind"])}"'
                f'{lead}>'
                f'<h2>{esc(label or group["label"])}</h2>'
                f'<ul class="sm-pills sm-facet-pills">{pills}</ul>'
                f'</section>')

    # A CLEAN HEADER, and it took three tries to get there. Showing all 76
    # values made a 587px band; folding the secondary groups away still left
    # 437px, because Theme alone has 25 values and wrapped into four rows.
    #
    # So the header is a ROW: the title and controls on the left, and the
    # commonest themes filling the horizontal space beside them. The long tail
    # of every group, Theme included, is one <details> away -- and when it
    # opens, nothing inside it is capped.
    LEAD_VALUES = 10

    primary = [g for g in groups if g.get("primary")]
    lead_bits, tail = [], []
    for group in primary:
        values = group["values"]
        lead_bits.append(render_group(group, values[:LEAD_VALUES]))
        if len(values) > LEAD_VALUES:
            # The rest of a group that already has a heading above the fold
            # says so, rather than a second "Theme" with no hint that the
            # first ten are missing from it.
            plural = {"Theme": "themes", "Year": "years"}
            tail.append((group, values[LEAD_VALUES:],
                         "More " + plural.get(group["label"], group["label"].lower())))
    tail += [(g, g["values"], None) for g in groups if not g.get("primary")]

    lead = "".join(lead_bits)
    rest = ""
    if tail:
        n = sum(len(v) for _g, v, _l in tail)
        rest = (f'<details class="sm-more-facets"><summary>All filters '
                f'<span>{n} more</span></summary>'
                f'<div class="sm-facets">'
                + "".join(render_group(g, v, l) for g, v, l in tail)
                + '</div></details>')

    data = json.dumps(_client_index_with_facets(images, per_image),
                      separators=(",", ":"))

    body = (
        # THE HEADER IS THE FILTER. Title, count, controls and every facet in
        # one block across the top, so the rest of the page is pictures. The
        # sidebar it replaces was 210px of column that pushed the grid into a
        # narrow strip and hid most of the values behind two <details>.
        '<header class="sm-gallery-head">'

        '<div class="sm-gallery-bar">'

        '<div class="sm-gallery-titles">'
        '<h1 class="sm-title">Gallery</h1>'
        f'<p class="sm-dateline" id="sm-count" aria-live="polite">'
        f'{len(images)} images</p>'
        # WITH THE TITLE, not only at the foot of 500 pictures. Its own
        # element: the script rewrites #sm-count as filters change.
        + _collection_mark(images) +
        f'<div class="sm-panel-head">'
        f'<button class="sm-clear" type="button" hidden>Clear filters</button>'
        f'<button class="sm-play" type="button" hidden>Slideshow</button>'
        f'</div>'
        '</div>'

        f'<div class="sm-facets-lead">{lead}</div>'
        '</div>'

        f'{rest}'

        f'<noscript><p class="sm-meta">These are links: each one lists what '
        f'the collection holds. Filtering in place, the lightbox and the '
        f'slideshow need JavaScript.</p></noscript>'

        '</header>'

        # What is currently filtered, between the controls and the pictures.
        f'<div class="sm-active" id="sm-active" aria-live="polite" hidden></div>'

        # Filled in by the script with one random image. Empty and hidden in
        # the markup: the pick has to be random per visit, and a build that
        # chose it would no longer rebuild to the same bytes.
        f'<figure class="sm-hero" id="sm-hero" hidden></figure>'

        f'<div class="sm-grid" id="sm-grid">'
        + "".join(_tile(i, labels) for i in images)
        + '</div>'

        # THE WHOLE COLLECTION IS MACHINE-GENERATED, and the page says so once
        # rather than marking 2,431 tiles. Derived from the records, not
        # asserted: if a collection that is not generative ever lands here --
        # photographs, say -- this sentence stops being true and the test that
        # holds it to `collection` fails.
        + _provenance(images)

        + f'<script type="application/json" id="sm-gallery-data">{data}</script>'
        + _lightbox()
    )
    return chrome.page(title="Gallery", body=body, current="gallery",
                       description="Images, mostly made with Midjourney.",
                       url=spec.url_for("gallery"), wide="gallery",
                       scripts=[{"src": "/assets/" + s} for s in SCRIPTS])


def _lightbox():
    return (
        '<div class="sm-lightbox" id="sm-lightbox" role="dialog" aria-modal="true" '
        'aria-label="Image viewer" hidden>'
        '<button class="sm-lb-close" type="button" aria-label="Close">&times;</button>'
        '<button class="sm-lb-prev" type="button" aria-label="Previous">&#8249;</button>'
        '<figure class="sm-lb-fig"><img alt=""><figcaption></figcaption></figure>'
        '<button class="sm-lb-next" type="button" aria-label="Next">&#8250;</button>'
        '</div>')


def _params_text(image):
    params = image.get("parameters") or {}
    return " ".join(f"--{k} {v}" if v is not True else f"--{k}"
                    for k, v in sorted(params.items()))


def _theme_link(image, labels):
    if not image.get("theme") or image["theme"] == "unsorted":
        return ""
    return (f'<a href="{esc(spec.url_for("gallery"))}#theme={esc(image["theme"])}">'
            f'{esc(theme_label(image["theme"], labels))}</a>')


def render_series(corpus, key, images):
    """One prompt, every version of it, laid out together.

    This page reads like the rest of the site now: the prompt is set in the
    serif as the caption it is, the date is written the way an essay's is,
    and the parameters sit in a labelled list rather than a code box. The
    grid is the gallery's grid, with its lightbox, which the page did not
    load before -- a reader comparing seven versions is exactly who wants
    to see them large.
    """
    first = images[0]
    labels = theme_labels()
    prompt = first.get("prompt") or key
    dates = sorted({i.get("date") for i in images if i.get("date")})
    jobs = len({i.get("job_id") for i in images if i.get("job_id")})
    param_sets = sorted({_params_text(i) for i in images})
    param_sets = [p for p in param_sets if p]

    meta = [f"{len(images)} versions"]
    if jobs > 1:
        meta.append(f"{jobs} separate runs")
    if dates:
        meta.append(when(dates[0]) if dates[0] == dates[-1]
                    else f"{when(dates[0])} \u2013 {when(dates[-1])}")
    theme = _theme_link(first, labels)
    if theme:
        meta.append(theme)
    if _mark(first):
        meta.append(_mark(first))
    meta.append(f'<a href="{esc(spec.url_for("gallery"))}">all images</a>')

    params = ""
    if len(param_sets) > 1:
        rows = "".join(f"<dd><code>{esc(p)}</code></dd>" for p in param_sets)
        params = (f'<dl class="sm-params"><dt>Parameters that varied</dt>{rows}</dl>')
    elif param_sets:
        params = (f'<dl class="sm-params"><dt>Parameters</dt>'
                  f'<dd><code>{esc(param_sets[0])}</code></dd></dl>')

    groups_, per_image = facets.panel(images)
    data = json.dumps(_client_index_with_facets(images, per_image),
                      separators=(",", ":"))

    body = (f'<h1 class="sm-title sm-title-series">'
            f'{esc(first.get("title") or clause(prompt, 80))}</h1>'
            f'<p class="sm-dateline">{" &middot; ".join(meta)}</p>'
            f'<p class="sm-prompt">{esc(prompt)}</p>'
            + params
            + '<h2 class="sm-section-head">Every version</h2>'
            # `data-all-versions` tells the script this grid shows a run in
            # full: it must not collapse the run to one tile, which on the
            # gallery page is the whole point and here would leave one picture.
            + '<div class="sm-grid" id="sm-grid" data-all-versions="1">'
            + "".join(_tile(i, labels) for i in images)
            + '</div>'
            + '<noscript><p class="sm-meta">Each picture is a link to its own '
              'page. The lightbox needs JavaScript.</p></noscript>'
            + f'<script type="application/json" id="sm-gallery-data">{data}</script>'
            + _lightbox())
    return chrome.page(title=(first.get("title") or clause(prompt, 70)),
                       body=body, current="gallery", wide=True,
                       description=f"{len(images)} versions of one prompt.",
                       url=spec.url_for("series", slug=series_slug(key)),
                       image="/gallery/images/" + first["file"],
                       scripts=[{"src": "/assets/" + s} for s in SCRIPTS])


def render_image(corpus, image, neighbours):
    """One picture, as a page: a title, a dateline, the picture at its own
    size, the prompt as its caption, and the facts in a list.

    It had no title at all, showed the prompt in a monospace box, and said
    "1 of N takes" on every version. It reads like a catalogue entry now.
    """
    s = slug_for(image)
    labels = theme_labels()
    prev_img, next_img = neighbours
    prompt = image.get("prompt") or ""
    title = image.get("title") or clause(prompt, 70) or "Untitled"

    meta = []
    if image.get("date"):
        meta.append(f'<time datetime="{esc(image["date"])}">{esc(when(image["date"]))}</time>')
    theme = _theme_link(image, labels)
    if theme:
        meta.append(theme)
    if image.get("collection"):
        meta.append(f'<a href="{esc(spec.url_for("gallery"))}#collection='
                    f'{esc(image["collection"])}">{esc(_label(image["collection"]))}</a>')
    if _mark(image):
        meta.append(_mark(image))

    facts = [("Size", f'{image["width"]}&times;{image["height"]}')]
    params = _params_text(image)
    if params:
        facts.append(("Parameters", f"<code>{esc(params)}</code>"))
    details = ('<dl class="sm-params">'
               + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in facts)
               + "</dl>")

    pills = "".join(
        f'<li><a href="{esc(spec.url_for("gallery"))}#tag={esc(t)}">{esc(t)}</a></li>'
        for t in image.get("tags", []))

    nav = []
    if image.get("_series"):
        key, n, pos = image["_series"]
        nav.append(f'<a href="{esc(spec.url_for("series", slug=series_slug(key)))}">'
                   f'{pos} of {n} versions &rarr;</a>')
    if prev_img:
        nav.append(f'<a href="{esc(spec.url_for("image", slug=slug_for(prev_img)))}">'
                   f'&larr; previous</a>')
    nav.append(f'<a href="{esc(spec.url_for("gallery"))}">all images</a>')
    if next_img:
        nav.append(f'<a href="{esc(spec.url_for("image", slug=slug_for(next_img)))}">'
                   f'next &rarr;</a>')

    full = (IMAGES / image["file"]).exists()
    img = (f'<img src="{esc("/gallery/images/" + _best_file(image))}" '
           f'alt="{esc(image.get("title") or clause(prompt, 120))}" '
           f'width="{image["width"]}" height="{image["height"]}">')
    if full:
        # The full-size file, for a reader who wants every pixel.
        img = f'<a href="{esc("/gallery/images/" + image["file"])}">{img}</a>'

    body = (
        f'<article class="sm-prose">'
        f'<h1 class="sm-title sm-title-series">{esc(title)}</h1>'
        + (f'<p class="sm-dateline">{" &middot; ".join(meta)}</p>' if meta else "")
        + f'<figure class="sm-image-full">{img}'
        + (f'<figcaption>{esc(image["caption"])}</figcaption>'
           if image.get("caption") else "")
        + ("" if full else
           '<figcaption>Shown at thumbnail size \u2014 the full-size file is '
           'generated when this image is published.</figcaption>')
        + '</figure>'
        + (f'<p class="sm-prompt">{esc(prompt)}</p>' if prompt else "")
        + details
        + (f'<ul class="sm-pills">{pills}</ul>' if pills else "")
        + f'<p class="sm-dateline sm-image-nav">{" &middot; ".join(nav)}</p>'
        + '</article>')

    return chrome.page(title=title, body=body, current="gallery",
                       description=prompt[:160],
                       url=spec.url_for("image", slug=s), kind="article",
                       image="/gallery/images/" + image["file"])
