"""One function per page kind, each returning a string.

build.py iterates spec.PAGE_KINDS and dispatches here, so adding a page means
adding a registry row and a function — and forgetting the function is a
KeyError at build time rather than a page that quietly never appears.

GENERATED pages that need human words take them from a FRAGMENT
(content/fragments/<name>.md). The fragment is its own file with its own key,
so regenerating a list can never overwrite an edited sentence. That is the
whole of the authored/generated escape hatch.
"""

from . import chrome, content, gallery, markdown, spec
from .chrome import esc

MONTHS = ("January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December")


def human_date(iso):
    """'2020-04-15' -> '15 April 2020'. Pure string work; never reads a clock."""
    y, m, d = iso.split("-")
    return f"{int(d)} {MONTHS[int(m) - 1]} {y}"


def month_year(iso):
    y, m, _ = iso.split("-")
    return f"{MONTHS[int(m) - 1]} {y}"


def _body_html(entry, check_internal=None):
    """An entry's markdown, with its own directory as the asset root."""
    html_out, _ = markdown.render(
        entry.body,
        where=str(entry.directory / "index.md"),
        ns=entry.slug,
        resolve=lambda rel: entry.directory / rel,
        check_internal=check_internal,
    )
    return html_out


def _fragment_html(corpus, name):
    html_out, _ = markdown.render(content.fragment(corpus, name),
                                  where=f"fragments/{name}.md")
    return html_out


def shown_summary(entry):
    """An entry's summary, or "" if a model drafted it.

    THE ONLY WAY A SUMMARY REACHES A PAGE. The migrated essays are their
    author's words, but their one-sentence summaries were drafted by a model
    (`disclosure: [summary]`). Rendering one as the lede under a "Written
    without AI" mark would make the mark false on its first line, so a flagged
    summary is shown nowhere: not as the lede, not in a list, not in a
    <meta> tag. It appears the day its author writes one and removes the flag.
    """
    if "summary" in entry.meta.get("disclosure", ()):
        return ""
    return entry.meta.get("summary") or ""


def _mark(entry):
    """The entry's provenance mark, or "" if it declares none (a staged entry
    in a preview may not have decided yet; a published one cannot get here
    without one)."""
    mark = entry.meta.get("mark")
    if not mark:
        return ""
    return chrome.mark(mark, entry.meta.get("disclosure", ()))


def _dateline(entry, link_category=True):
    """Date, category, and THE MARK -- directly under the title, which is where
    the mark has to be. It used to be a note at the foot of the article, after
    the tags, where a reader who had already formed a view of the piece might
    or might not find it."""
    bits = [f'<time datetime="{esc(entry.date)}">{esc(human_date(entry.date))}</time>']
    if entry.category and link_category:
        bits.append(f'<a href="{esc(spec.url_for("category", category=entry.category))}">'
                    f'{esc(spec.CATEGORY_LABELS[entry.category])}</a>')
    if entry.meta.get("updated"):
        bits.append(f"revised {esc(month_year(entry.meta['updated']))}")
    if _mark(entry):
        bits.append(_mark(entry))
    return f'<p class="sm-dateline">{" &middot; ".join(bits)}</p>'


def _tag_pills(entry):
    if not entry.tags:
        return ""
    items = "".join(
        f'<li><a href="{esc(spec.url_for("tag", tag=t))}">{esc(t)}</a></li>'
        for t in entry.tags)
    return f'<ul class="sm-pills">{items}</ul>'


def _noscript_fallback(entry):
    """Every interactive page carries one. The build refuses otherwise."""
    fb = entry.meta.get("fallback")
    if not entry.interactive or not fb:
        return ""
    return (f'<noscript><figure class="sm-fallback">'
            f'<img src="{esc(fb)}" alt="Static view of the interactive figure.">'
            f'<figcaption>This figure is interactive. '
            f'Shown here as a static image.</figcaption>'
            f'</figure></noscript>')


# ------------------------------------------------------------------ entries

def _read_next(corpus, entry, limit=3):
    """Related essays, scored and DETERMINISTIC.

    Shared tags first, then the same category, then recency. The ordering must be
    total or the byte-identical rebuild fails on a tie, so the final key is the
    slug -- there is no dict ordering or set iteration anywhere in it.

    Scoped to essays. A project is not "more reading".
    """
    tags, cat = set(entry.tags), entry.category
    scored = []
    for other in corpus.essays:
        if other.slug == entry.slug:
            continue
        score = 2 * len(tags & set(other.tags)) + (1 if cat and other.category == cat else 0)
        scored.append((-score, _neg_date(other.date), other.slug, other))
    if not scored:
        return ""
    picks = [row[-1] for row in sorted(scored)[:limit]]
    items = "".join(
        f'<li><a href="{esc(o.url)}">{esc(o.title)}</a>'
        f'<span class="sm-next-meta">{esc(month_year(o.date))}'
        + (f' &middot; {esc(spec.CATEGORY_LABELS[o.category])}' if o.category else "")
        + '</span></li>'
        for o in picks)
    return (f'<nav class="sm-read-next" aria-label="More reading">'
            f'<h2 class="sm-section-head">Read next</h2>'
            f'<ul>{items}</ul></nav>')


def _neg_date(date):
    """A sort key that puts the NEWEST first inside an ascending sort, without
    reversing the whole tuple and thereby flipping the slug tie-break too."""
    return tuple(-int(part) for part in date.split("-"))


def render_essay(corpus, entry, check_internal=None):
    summary = shown_summary(entry)
    body = (f'<article class="sm-prose">'
            f'<h1 class="sm-title">{esc(entry.title)}</h1>'
            + _dateline(entry)
            + (f'<p class="sm-lede">{esc(summary)}</p>' if summary else "")
            + _noscript_fallback(entry)
            + _body_html(entry, check_internal)
            + _tag_pills(entry)
            + "</article>"
            # OUTSIDE the <article>. A stranger arriving from a search result or
            # a shared link used to finish the piece and find tags and the
            # exit -- eleven published essays, eleven dead ends. This is not
            # part of the essay, so it sits after it.
            #
            # THERE IS NO BYLINE HERE ANY MORE. It printed one line about the
            # author under every essay, read off an About page; the site now
            # says nothing about its author that the work does not.
            + _read_next(corpus, entry))
    return chrome.page(
        title=entry.title, body=body, description=summary,
        url=entry.url, current="work", kind="article",
        image=entry.meta.get("hero"), noindex=entry.meta.get("noindex", False),
        styles=entry.meta.get("styles", ()), scripts=entry.meta.get("scripts", ()))


# `layout:` in a piece's front matter -> chrome.page's `wide` argument.
PIECE_LAYOUTS = {"prose": False, "wide": True, "full": "full"}


def render_piece(corpus, entry, check_internal=None):
    """A piece. THE SITE ADDS A TITLE, THE MARK AND THE SHELL, AND NOTHING ELSE.

    No required sections: the summary is optional, there is no category link,
    no byline and no "read next". The body is the piece's own markdown or
    hand-written HTML, at the width it asks for, with the styles and scripts it
    declares. An interactive piece still owes a <noscript> fallback -- the
    front-matter gate refuses `scripts` without one.
    """
    summary = shown_summary(entry)
    layout = entry.meta.get("layout", "prose")
    body = (f'<article class="sm-prose sm-piece sm-piece-{esc(layout)}">'
            f'<h1 class="sm-title">{esc(entry.title)}</h1>'
            + _dateline(entry, link_category=False)
            + (f'<p class="sm-lede">{esc(summary)}</p>' if summary else "")
            + _noscript_fallback(entry)
            + _body_html(entry, check_internal)
            + _tag_pills(entry)
            + _contents(corpus, entry)
            + "</article>")
    return chrome.page(
        title=entry.title, body=body, description=summary,
        url=entry.url, current="work", kind="article",
        image=entry.meta.get("hero"), noindex=entry.meta.get("noindex", False),
        wide=PIECE_LAYOUTS[layout],
        styles=entry.meta.get("styles", ()), scripts=entry.meta.get("scripts", ()))


def _contents(corpus, piece):
    """The piece's released pages, in order. Absent when there are none: a
    piece with every chapter still staged shows no empty list, and says
    nothing about how many are to come."""
    pages = corpus.pages_of(piece)
    if not pages:
        return ""
    items = "".join(f'<li><a href="{esc(p.url)}">{esc(p.title)}</a></li>'
                    for p in pages)
    return f'<ol class="sm-contents">{items}</ol>'


def render_piece_page(corpus, piece, page, neighbours, check_internal=None):
    """One page of a piece: a chapter, a section. Its own title and its own
    mark; previous, next and the way back up to the piece."""
    prev_page, next_page = neighbours
    summary = shown_summary(page)
    layout = page.meta.get("layout", "prose")
    nav = []
    if prev_page:
        nav.append(f'<a href="{esc(prev_page.url)}">&larr; {esc(prev_page.title)}</a>')
    nav.append(f'<a href="{esc(piece.url)}">{esc(piece.title)}</a>')
    if next_page:
        nav.append(f'<a href="{esc(next_page.url)}">{esc(next_page.title)} &rarr;</a>')
    body = (f'<article class="sm-prose sm-piece sm-piece-{esc(layout)}">'
            f'<h1 class="sm-title">{esc(page.title)}</h1>'
            + _dateline(page, link_category=False)
            + (f'<p class="sm-lede">{esc(summary)}</p>' if summary else "")
            + _noscript_fallback(page)
            + _body_html(page, check_internal)
            + f'<p class="sm-dateline sm-page-nav">{" &middot; ".join(nav)}</p>'
            + "</article>")
    return chrome.page(
        title=f"{page.title} — {piece.title}", body=body, description=summary,
        url=page.url, current="work", kind="article",
        image=page.meta.get("hero"), noindex=page.meta.get("noindex", False),
        wide=PIECE_LAYOUTS[layout],
        styles=page.meta.get("styles", ()), scripts=page.meta.get("scripts", ()))


# ------------------------------------------------------------------ indexes

def _entry_row(entry):
    meta = [f'<time datetime="{esc(entry.date)}">{esc(month_year(entry.date))}</time>']
    if entry.category and entry.kind == "essay":
        meta.append(f'<a href="{esc(spec.url_for("category", category=entry.category))}">'
                    f'{esc(spec.CATEGORY_LABELS[entry.category])}</a>')
    if _mark(entry):
        meta.append(_mark(entry))
    summary = shown_summary(entry)
    return (f'<li class="sm-item">'
            f'<h2><a href="{esc(entry.url)}">{esc(entry.title)}</a></h2>'
            f'<p class="sm-meta">{" &middot; ".join(meta)}</p>'
            + (f"<p>{esc(summary)}</p>" if summary else "")
            + "</li>")


def _gallery_row(include_unpublished=False):
    """The gallery's line in the Work list, with its size COMPUTED.

    The gallery is generated, not authored, so it has no entry to make a row
    from. The figure is the PUBLISHED count, deliberately, so the row and the
    page it opens agree: the archive holds ~2,400 images, and a row promising
    2,400 pictures would be a row that lies.
    """
    images = gallery.load(include_unpublished)
    if not images:
        return ""
    prompts = len({gallery.series_of(i) for i in images})
    count = f"{len(images)} {'image' if len(images) == 1 else 'images'}"
    return (f'<li class="sm-item">'
            f'<h2><a href="{esc(spec.url_for("gallery"))}">Gallery</a></h2>'
            f'<p class="sm-meta">{esc(count)} &middot; '
            f'{chrome.mark("ai-generated")}</p>'
            f'<p>{prompts} prompts and what a model made of each, '
            f'with the prompt beside every picture.</p></li>')


def _entry_list(entries, extra=""):
    """A list of entries. `extra` is further <li> rows appended after them."""
    rows = "".join(_entry_row(e) for e in entries) + extra
    if not rows:
        return '<p class="sm-meta">Nothing here yet.</p>'
    return f'<ul class="sm-list">{rows}</ul>'


def featured(corpus):
    """The landing page's hand-set slots, resolved to entries.

    `featured: [slug, ...]` in fragments/home.md. A SLUG THAT IS NOT A RELEASED
    ENTRY FAILS THE BUILD: the slot is set by hand, so the day a featured piece
    is renamed or pulled back into staging, the landing page would otherwise
    quietly feature nothing.
    """
    home = corpus.fragments.get("home")
    picks = []
    for slug in (home.meta.get("featured", ()) if home is not None else ()):
        entry = corpus.find(slug)
        if entry is None:
            raise content.ContentError(
                f"fragments/home.md: featured names {slug!r}, which is not a "
                "released essay or piece")
        picks.append(entry)
    return picks


STRIP_SIZE = 6


def strip_pick(images, size=STRIP_SIZE):
    """Six pictures for the landing page, chosen so the build stays the same.

    One per theme, the biggest themes first, the newest picture of each. A
    random pick would be more fun and would break the byte-identical rebuild
    the moment CI ran it twice (`notes/PLAN.md` said as much); this rotates
    only when the gallery itself changes, which is when it should.
    """
    by_theme = {}
    for i in images:                       # images arrive newest first
        t = i.get("theme")
        if not t or t == "unsorted":
            continue
        by_theme.setdefault(t, []).append(i)
    biggest = sorted(by_theme, key=lambda t: (-len(by_theme[t]), t))
    return [by_theme[t][0] for t in biggest[:size]]


def _strip(corpus, include_unpublished=False):
    """The gallery, shown rather than counted: a row of pictures under the
    doors, each a link to its own page."""
    picks = strip_pick(gallery.load(include_unpublished))
    if len(picks) < 3:
        return ""
    labels = gallery.theme_labels()
    tiles = "".join(
        f'<a class="sm-strip-tile" href="{esc(spec.url_for("image", slug=gallery.slug_for(i)))}" '
        f'title="{esc(gallery.theme_label(i["theme"], labels))}">'
        f'<img src="{esc("/gallery/images/" + i["thumb"])}" '
        f'alt="{esc(i.get("title") or gallery.clause(i.get("prompt") or "", 100))}" '
        f'width="{i["width"]}" height="{i["height"]}" loading="lazy" decoding="async">'
        f'</a>'
        for i in picks)
    return f'<div class="sm-strip" aria-label="From the gallery">{tiles}</div>'


def render_home(corpus, include_unpublished=False):
    """Whose site this is, in his words; what he chose to show first; and the
    way to everything else. The portrait and the list of what is moving belong
    here too and are not built yet."""
    home = corpus.fragments.get("home")
    body = [f'<h1 class="sm-title sm-home-title">{esc(spec.AUTHOR)}</h1>']
    if home is not None:
        body.append(f'<div class="sm-prose sm-intro">{_fragment_html(corpus, "home")}</div>')
        # ONLY IF THE FRAGMENT DECLARES. A fragment with no front matter has
        # said nothing, and silence must not be promoted into a claim.
        if home.meta.get("mark"):
            body.append('<p class="sm-meta sm-intro-mark">'
                        + chrome.mark(home.meta["mark"], home.meta.get("disclosure", ()))
                        + '</p>')
    picks = featured(corpus)
    if picks:
        body.append(f'<div class="sm-featured">{_entry_list(picks)}</div>')
    body.append(_strip(corpus, include_unpublished))
    body.append(f'<p class="sm-meta sm-all-work">'
                f'<a href="{esc(spec.url_for("work"))}">All work &rarr;</a></p>')
    return chrome.page(title=spec.TITLE, body="".join(body),
                       description=spec.TAGLINE, url=spec.url_for("home"))


def render_work(corpus, include_unpublished=False):
    """EVERY RELEASED PIECE, ON ONE PAGE. Pieces and the gallery first, then
    the essays. Finished and unfinished work sit side by side and nothing here
    says which is which."""
    intro = (f'<div class="sm-prose">{_fragment_html(corpus, "work")}</div>'
             if "work" in corpus.fragments else "")
    cats = corpus.by_category()
    pills = "".join(
        f'<li><a href="{esc(spec.url_for("category", category=c))}">'
        f'{esc(spec.CATEGORY_LABELS[c])} ({len(v)})</a></li>'
        for c, v in cats.items())
    body = (f'<h1 class="sm-title">Work</h1>'
            + intro
            + _entry_list(corpus.pieces, extra=_gallery_row(include_unpublished)))
    if corpus.essays:
        body += ('<h2 class="sm-section-head" id="essays">Essays</h2>'
                 + (f'<ul class="sm-pills">{pills}</ul>' if pills else "")
                 + f'<div class="sm-essays">{_entry_list(corpus.essays)}</div>')
    return chrome.page(title="Work", body=body, current="work",
                       description="Everything released here: things built, "
                                   "pictures, and essays.",
                       url=spec.url_for("work"))


def render_category_index(corpus, category):
    entries = corpus.by_category().get(category, ())
    label = spec.CATEGORY_LABELS[category]
    body = (f'<h1 class="sm-title">{esc(label)}</h1>'
            f'<p class="sm-dateline">{len(entries)} '
            f'{"post" if len(entries) == 1 else "posts"} &middot; '
            f'<a href="{esc(spec.url_for("work"))}">all work</a></p>'
            + _entry_list(entries))
    return chrome.page(title=label, body=body, current="work",
                       description=f"Posts about {label.lower()}.",
                       url=spec.url_for("category", category=category))


def render_tag_index(corpus, tag):
    entries = corpus.by_tag().get(tag, ())
    # The h1 and the <title> agreed on nothing: "comics" on the page and
    # "Tagged comics" in the tab. One phrase, both places.
    title = f"Tagged {tag}"
    body = (f'<h1 class="sm-title">{esc(title)}</h1>'
            f'<p class="sm-dateline">{len(entries)} '
            f'{"post" if len(entries) == 1 else "posts"} &middot; '
            f'<a href="{esc(spec.url_for("tags"))}">all tags</a> &middot; '
            f'<a href="{esc(spec.url_for("work"))}">all work</a></p>'
            + _entry_list(entries))
    return chrome.page(title=title, body=body, current="work",
                       description=f"Posts tagged {tag}.",
                       url=spec.url_for("tag", tag=tag))


def render_tags_index(corpus):
    """Every tag with its count. Fourteen of fifteen tags hold one post, so
    the page is small; it exists because /tags/ was a 404 one level above
    fifteen pages that were there."""
    tags = corpus.by_tag()
    pills = "".join(
        f'<li><a href="{esc(spec.url_for("tag", tag=t))}">{esc(t)} ({len(v)})</a></li>'
        for t, v in sorted(tags.items(), key=lambda kv: (-len(kv[1]), kv[0])))
    body = (f'<h1 class="sm-title">Tags</h1>'
            f'<p class="sm-dateline">{len(tags)} tags &middot; '
            f'<a href="{esc(spec.url_for("work"))}">all work</a></p>'
            + (f'<ul class="sm-pills">{pills}</ul>' if pills else
               '<p class="sm-meta">Nothing tagged yet.</p>'))
    return chrome.page(title="Tags", body=body, current="work",
                       description="Every tag on the site, with its posts.",
                       url=spec.url_for("tags"))


def render_404(corpus):
    body = ('<h1 class="sm-title">Not found</h1>'
            '<p class="sm-lede">There is nothing at this address.</p>'
            f'<p><a href="{esc(spec.url_for("work"))}">All work</a> '
            f'&middot; <a href="{esc(spec.url_for("gallery"))}">Gallery</a> '
            f'&middot; <a href="{esc(spec.url_for("home"))}">Home</a></p>')
    return chrome.page(title="Not found", body=body, url=spec.url_for("notfound"),
                       noindex=True)
