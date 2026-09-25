"""The gallery: a few hundred images, filtered in the browser.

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

import json
import re
from pathlib import Path

from . import chrome, facets, spec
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


def _tile(image):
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
    theme = f' data-theme="{esc(image["theme"])}"' if image.get("theme") else ""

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
    return (f'<a class="sm-tile" href="{esc(spec.url_for("image", slug=s))}" '
            f'data-slug="{esc(s)}" data-id="{esc(image["id"])}"{staged}{theme}{cap}>'
            f'<img src="{esc("/gallery/images/" + image["thumb"])}" '
            f'alt="{esc(alt)}" width="{image["width"]}" height="{image["height"]}" '
            f'loading="lazy" decoding="async">'
            f'</a>')


# Collections whose images a model produced. A collection absent from this map
# is NOT assumed to be generated -- that is the point of naming them.
GENERATED_COLLECTIONS = {"midjourney"}

# `collection` is a lowercase slug; a sentence naming a company should spell it
# the way the company does.
COLLECTION_LABELS = {"midjourney": "Midjourney"}


def _label(key):
    return COLLECTION_LABELS.get(key, key)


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
    return (f'<p class="sm-disclosure">{esc(text)} '
            f'<a href="{esc(spec.url_for("about"))}#{spec.DISCLOSURE_ANCHOR}">'
            f'Why this is here</a>.</p>')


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

    def pill(group, value, count):
        return (f'<li><a class="sm-pill" data-group="{esc(group["key"])}" '
                f'data-value="{esc(value)}" '
                f'href="{esc(spec.url_for("gallery"))}#{esc(group["key"])}='
                f'{esc(value)}">{esc(value)}<span>{count}</span></a></li>')

    def render_group(group, values=None):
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
                f'<h2>{esc(group["label"])}</h2>'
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
            tail.append((group, values[LEAD_VALUES:]))
    tail += [(g, g["values"]) for g in groups if not g.get("primary")]

    lead = "".join(lead_bits)
    rest = ""
    if tail:
        n = sum(len(v) for _g, v in tail)
        rest = (f'<details class="sm-more-facets"><summary>All filters '
                f'<span>{n} more</span></summary>'
                f'<div class="sm-facets">'
                + "".join(render_group(g, v) for g, v in tail)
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
        f'<p class="sm-dateline" id="sm-count">{len(images)} images</p>'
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
        f'<div class="sm-active" id="sm-active" hidden></div>'

        # Filled in by the script with one random image. Empty and hidden in
        # the markup: the pick has to be random per visit, and a build that
        # chose it would no longer rebuild to the same bytes.
        f'<figure class="sm-hero" id="sm-hero" hidden></figure>'

        f'<div class="sm-grid" id="sm-grid">'
        + "".join(_tile(i) for i in images)
        + '</div>'

        # THE WHOLE COLLECTION IS MACHINE-GENERATED, and the page says so once
        # rather than marking 2,431 tiles. Derived from the records, not
        # asserted: if a collection that is not generative ever lands here --
        # photographs, say -- this sentence stops being true and the test that
        # holds it to `collection` fails.
        + _provenance(images)

        + f'<script type="application/json" id="sm-gallery-data">{data}</script>'

        f'<div class="sm-lightbox" id="sm-lightbox" hidden>'
        f'<button class="sm-lb-close" type="button" aria-label="Close">&times;</button>'
        f'<button class="sm-lb-prev" type="button" aria-label="Previous">&#8249;</button>'
        f'<figure class="sm-lb-fig"><img alt=""><figcaption></figcaption></figure>'
        f'<button class="sm-lb-next" type="button" aria-label="Next">&#8250;</button>'
        f'</div>'
    )
    return chrome.page(title="Gallery", body=body, current="gallery",
                       description="Images, mostly made with Midjourney.",
                       url=spec.url_for("gallery"), wide="gallery",
                       scripts=[{"src": "/assets/" + s} for s in SCRIPTS])


def render_series(corpus, key, images):
    """One prompt, every take of it, laid out together."""
    first = images[0]
    prompt = first.get("prompt") or key
    dates = sorted({i.get("date") for i in images if i.get("date")})
    jobs = len({i.get("job_id") for i in images if i.get("job_id")})
    param_sets = sorted({
        " ".join(f"--{k} {v}" if v is not True else f"--{k}"
                 for k, v in sorted((i.get("parameters") or {}).items()))
        for i in images})
    param_sets = [p for p in param_sets if p]

    meta = [f"{len(images)} takes"]
    if jobs > 1:
        meta.append(f"{jobs} separate runs")
    if dates:
        meta.append(dates[0] if dates[0] == dates[-1] else f"{dates[0]} \u2013 {dates[-1]}")

    varied = ""
    if len(param_sets) > 1:
        rows = "".join(f"<li><code>{esc(p)}</code></li>" for p in param_sets)
        varied = (f'<h2 class="sm-section-head">Parameters that varied</h2>'
                  f'<ul class="sm-param-list">{rows}</ul>')
    elif param_sets:
        varied = (f'<p class="sm-meta">Every take: <code>'
                  f'{esc(param_sets[0])}</code></p>')

    tiles = "".join(
        f'<a class="sm-tile" href="{esc(spec.url_for("image", slug=slug_for(i)))}">'
        f'<img src="{esc("/gallery/images/" + i["thumb"])}" '
        f'alt="{esc((i.get("title") or prompt)[:110])}" '
        f'width="{i["width"]}" height="{i["height"]}" loading="lazy" '
        f'decoding="async"></a>'
        for i in images)

    body = (f'<h1 class="sm-title" style="font-size:1.7rem">'
            f'{esc((first.get("title") or prompt)[:90])}</h1>'
            f'<p class="sm-dateline">{" &middot; ".join(esc(m) for m in meta)} '
            f'&middot; <a href="{esc(spec.url_for("gallery"))}">all images</a></p>'
            f'<p class="sm-prompt">{esc(prompt)}</p>'
            + varied
            + f'<h2 class="sm-section-head">Every take</h2>'
            + f'<div class="sm-grid">{tiles}</div>')
    return chrome.page(title=(first.get("title") or prompt)[:70],
                       body=body, current="gallery", wide="gallery",
                       description=f"{len(images)} takes of one prompt.",
                       url=spec.url_for("series", slug=series_slug(key)),
                       image="/gallery/images/" + first["file"])


def render_image(corpus, image, neighbours):
    s = slug_for(image)
    prev_img, next_img = neighbours
    title = image.get("title") or (image.get("prompt", "") or "Untitled")[:70]
    params = image.get("parameters") or {}

    nav = []
    if image.get("_series"):
        key, n = image["_series"]
        nav.append(f'<a href="{esc(spec.url_for("series", slug=series_slug(key)))}">'
                   f'1 of {n} takes &rarr;</a>')
    if prev_img:
        nav.append(f'<a href="{esc(spec.url_for("image", slug=slug_for(prev_img)))}">'
                   f'&larr; previous</a>')
    nav.append(f'<a href="{esc(spec.url_for("gallery"))}">all images</a>')
    if next_img:
        nav.append(f'<a href="{esc(spec.url_for("image", slug=slug_for(next_img)))}">'
                   f'next &rarr;</a>')

    meta = []
    if image.get("collection"):
        meta.append(f'<a href="{esc(spec.url_for("gallery"))}#c:{esc(image["collection"])}">'
                    f'{esc(image["collection"])}</a>')
    meta += [f'{image["width"]}&times;{image["height"]}']
    for k, v in sorted(params.items()):
        meta.append(f'--{esc(k)} {esc(v) if v is not True else ""}'.strip())

    pills = "".join(
        f'<li><a href="{esc(spec.url_for("gallery"))}#g:{esc(t)}">{esc(t)}</a></li>'
        for t in image.get("tags", []))

    body = (
        f'<article class="sm-prose">'
        f'<figure class="sm-image-full">'
        f'<img src="{esc("/gallery/images/" + _best_file(image))}" '
        f'alt="{esc(image.get("title") or image.get("prompt", "")[:120])}" '
        f'width="{image["width"]}" height="{image["height"]}">'
        + (f'<figcaption>{esc(image["caption"])}</figcaption>'
           if image.get("caption") else "")
        + ("" if (IMAGES / image["file"]).exists() else
           '<figcaption>Shown at thumbnail size \u2014 the full-size file is '
           'generated when this image is published.</figcaption>')
        + '</figure>'
        f'<p class="sm-dateline">{" &middot; ".join(meta)}</p>'
        + (f'<h1 class="sm-title" style="font-size:1.5rem">{esc(image["title"])}</h1>'
           if image.get("title") else "")
        + (f'<p class="sm-prompt">{esc(image["prompt"])}</p>'
           if image.get("prompt") else "")
        + (f'<ul class="sm-pills">{pills}</ul>' if pills else "")
        + f'<p class="sm-dateline">{" &middot; ".join(nav)}</p>'
        + '</article>')

    return chrome.page(title=title, body=body, current="gallery",
                       description=(image.get("prompt") or "")[:160],
                       url=spec.url_for("image", slug=s), kind="article",
                       image="/gallery/images/" + image["file"])
