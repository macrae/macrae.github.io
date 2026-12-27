"""One function per page kind, each returning a string.

build.py iterates spec.PAGE_KINDS and dispatches here, so adding a page means
adding a registry row and a function — and forgetting the function is a
KeyError at build time rather than a page that quietly never appears.

GENERATED pages that need human words take them from a FRAGMENT
(content/fragments/<name>.md). The fragment is its own file with its own key,
so regenerating a list can never overwrite an edited sentence. That is the
whole of the authored/generated escape hatch.
"""

import re
from html import unescape

from . import _imgsize, activity, chrome, content, markdown, spec, words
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
    return finish_images(html_out, entry.directory)


_IMG = re.compile(r"<img\b[^>]*?(/?)>")


def finish_images(html_out, directory):
    """Every <img> in a body loads late, decodes off the main thread and says
    its size.

    A markdown image already did (markdown.py). A HAND-WRITTEN <img> did not:
    the three animations in Hyperreality (2 MB between them) loaded with the
    page, far below the first screen, and with no width or height the text
    jumped as each arrived. Fourteen of ComicsNet's fifteen pictures loaded
    eagerly too.

    The first picture of a body is left to load at once: it is likely on the
    first screen, where `lazy` only delays it. An attribute the author wrote
    is never changed. The size is read from the file's header.
    """
    seen = 0

    def one(match):
        nonlocal seen
        tag, close = match.group(0), match.group(1)
        first, seen = seen == 0, seen + 1
        add = ""
        src = re.search(r'\bsrc="([^"]*)"', tag)
        if src and not re.search(r"\b(?:width|height)=", tag):
            rel = unescape(src.group(1)).split("?")[0]
            if rel and not re.match(r"(?:[a-z][a-z0-9+.-]*:|/)", rel, re.I):
                local = directory / rel
                wh = local.is_file() and _imgsize.size(local)
                if wh:
                    add += f' width="{wh[0]}" height="{wh[1]}"'
        if not first and not re.search(r"\bloading=", tag):
            add += ' loading="lazy"'
        if not re.search(r"\bdecoding=", tag):
            add += ' decoding="async"'
        end = len(tag) - 1 - len(close)
        return tag[:end].rstrip() + add + tag[end:]

    return _IMG.sub(one, html_out)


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
        bits.append(words.get("reading.revised",
                              when=esc(month_year(entry.meta['updated']))))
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
            f'<h2 class="sm-section-head">{words.get("reading.read_next")}</h2>'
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
        url=entry.url, current="essays", kind="article",
        image=share_image(entry), noindex=entry.meta.get("noindex", False),
        styles=entry.meta.get("styles", ()), scripts=entry.meta.get("scripts", ()))


# `layout:` in a piece's front matter -> chrome.page's `wide` argument.
PIECE_LAYOUTS = {"prose": False, "wide": True, "full": "full"}


def render_piece(corpus, entry, check_internal=None):
    """A piece's landing page. ITS HEAD IS FIXED, ITS BODY IS ITS OWN.

    The head, always in this order (Sean, 12 December 2026): the title, the
    subtitle, the date, the trail to its pages, the abstract (`summary`).
    The front-matter gate requires the subtitle and the abstract to publish,
    and content.load a trail on any piece with pages. Below the head there are
    no required sections, no category link, no byline and no "read next": the
    body is the piece's own markdown or hand-written HTML, at the width it asks
    for, with the styles and scripts it declares. An interactive piece still
    owes a <noscript> fallback.
    """
    summary = shown_summary(entry)
    subtitle = entry.meta.get("subtitle")
    layout = entry.meta.get("layout", "prose")
    body = (f'<article class="sm-prose sm-piece sm-piece-{esc(layout)}">'
            f'<h1 class="sm-title">{esc(entry.title)}</h1>'
            + (f'<p class="sm-subtitle">{esc(subtitle)}</p>' if subtitle else "")
            + _dateline(entry, link_category=False)
            + _trail(corpus, entry, entry)
            + (f'<p class="sm-lede sm-abstract">{esc(summary)}</p>' if summary else "")
            + _noscript_fallback(entry)
            + _body_html(entry, check_internal)
            + _tag_pills(entry)
            + _onward(corpus, entry, entry)
            + "</article>"
            + chrome.viewer(entry) + chrome.cardtip(entry))
    return chrome.page(
        title=entry.title, body=body, description=summary,
        url=entry.url, current="work", kind="article",
        image=share_image(entry), noindex=entry.meta.get("noindex", False),
        wide=PIECE_LAYOUTS[layout],
        styles=entry.meta.get("styles", ()), scripts=chrome.viewer_scripts(entry))


def _stops(corpus, piece):
    """[(entry, label)] for a piece that asked for a trail, else []. The
    piece first, then its released pages in order."""
    label = piece.meta.get("trail")
    pages = corpus.pages_of(piece)
    if not label or not pages:
        return []
    return [(piece, label)] + [(p, p.meta.get("trail") or p.title) for p in pages]


def _trail(corpus, piece, here):
    """One line under the date: every stop, the current one as plain text."""
    stops = _stops(corpus, piece)
    if not stops:
        return ""
    items = " &middot; ".join(
        f'<span aria-current="page">{esc(label)}</span>' if entry is here
        else f'<a href="{esc(entry.url)}">{esc(label)}</a>'
        for entry, label in stops)
    return (f'<nav class="sm-dateline sm-trail" '
            f'aria-label="{words.get("pieces.trail")}">{items}</nav>')


def _onward(corpus, piece, here):
    """One link at the foot: the next stop, or from the last one back to the
    piece. A reader is never offered two directions."""
    stops = _stops(corpus, piece)
    if not stops:
        return ""
    n = [entry for entry, _ in stops].index(here)
    if n + 1 < len(stops):
        # The name the next page goes by in the trail, not its title: a
        # chapter may share the piece's title ("Next: ComicsNet" on ComicsNet).
        nxt, label = stops[n + 1]
        text, url = words.get("pieces.next", label=esc(label)), nxt.url
    else:
        label = stops[0][1]
        # "The cards" reads "back to the cards"; a name ("Mana Map") keeps its
        # capital. A label with a capital after its first letter is a name.
        if label[1:] == label[1:].lower():
            label = label[:1].lower() + label[1:]
        text = words.get("pieces.back", label=esc(label))
        url = piece.url
    return f'<p class="sm-dateline sm-page-nav"><a href="{esc(url)}">{text}</a></p>'


def render_piece_page(corpus, piece, page, check_internal=None):
    """One page of a piece: a chapter, a section. Its own title and its own
    mark, the piece's trail under the date and one link onward at the foot."""
    summary = shown_summary(page)
    layout = page.meta.get("layout", "prose")
    body = (f'<article class="sm-prose sm-piece sm-piece-{esc(layout)}">'
            f'<h1 class="sm-title">{esc(page.title)}</h1>'
            + _dateline(page, link_category=False)
            + _trail(corpus, piece, page)
            + (f'<p class="sm-lede">{esc(summary)}</p>' if summary else "")
            + _noscript_fallback(page)
            + _body_html(page, check_internal)
            + _onward(corpus, piece, page)
            + "</article>"
            + chrome.viewer(page) + chrome.cardtip(page))
    return chrome.page(
        title=f"{page.title} — {piece.title}", body=body, description=summary,
        url=page.url, current="work", kind="article",
        image=page.meta.get("hero"), noindex=page.meta.get("noindex", False),
        wide=PIECE_LAYOUTS[layout],
        styles=page.meta.get("styles", ()), scripts=chrome.viewer_scripts(page))


# ------------------------------------------------------------------ indexes

def share_image(entry):
    """`hero:` as an address: the picture a shared link shows, and the one
    beside the entry in a list. It names a file beside the entry's index.md,
    so it resolves against the entry's own URL. It was passed on as written,
    which made a relative name an address at the top of the site."""
    hero = entry.meta.get("hero")
    return entry.url + hero if hero else None


def _picture(entry, eager=False):
    """An entry's `hero:` as a link to it, or "" if it has none. The link is
    out of the tab order and hidden from a screen reader: the title beside it
    is the same link, with words."""
    hero = entry.meta.get("hero")
    if not hero:
        return ""
    size = _imgsize.size(entry.directory / hero)
    dims = f' width="{size[0]}" height="{size[1]}"' if size else ""
    return (f'<a class="sm-item-picture" href="{esc(entry.url)}" tabindex="-1" '
            f'aria-hidden="true"><img src="{esc(share_image(entry))}" alt=""{dims}'
            + ("" if eager else ' loading="lazy"') + ' decoding="async"></a>')


def _brief_row(entry):
    """A row on the LANDING page: the title and one line, with the picture
    small beside them if there is one. A piece's line is its subtitle; an
    essay's is its date and category. The full blurb is on the list's own
    page, one click on, and no longer printed twice."""
    if entry.kind == "piece" and entry.meta.get("subtitle"):
        line = f'<p>{esc(entry.meta["subtitle"])}</p>'
    else:
        line = f'<p class="sm-meta">{" &middot; ".join(_row_meta(entry))}</p>'
    words_ = (f'<div class="sm-item-words"><h3><a href="{esc(entry.url)}">'
              f'{esc(entry.title)}</a></h3>{line}</div>')
    picture = _picture(entry)
    cls = "sm-item sm-item-brief" + (" sm-item-beside" if picture else "")
    return f'<li class="{cls}">{picture}{words_}</li>'


def _row_meta(entry):
    meta = [f'<time datetime="{esc(entry.date)}">{esc(month_year(entry.date))}</time>']
    if entry.category and entry.kind == "essay":
        meta.append(f'<a href="{esc(spec.url_for("category", category=entry.category))}">'
                    f'{esc(spec.CATEGORY_LABELS[entry.category])}</a>')
    if _mark(entry):
        meta.append(_mark(entry))
    return meta


def _entry_row(entry, eager=False):
    """A row on a list's own page: the picture (if the entry has a `hero:`)
    across the top, then title, date and blurb."""
    summary = shown_summary(entry)
    return (f'<li class="sm-item">'
            + _picture(entry, eager)
            + f'<h2><a href="{esc(entry.url)}">{esc(entry.title)}</a></h2>'
            f'<p class="sm-meta">{" &middot; ".join(_row_meta(entry))}</p>'
            + (f"<p>{esc(summary)}</p>" if summary else "")
            + "</li>")


def _entry_list(entries, brief=False):
    if brief:
        rows = "".join(_brief_row(e) for e in entries)
    else:
        # The first row's picture is on the first screen; the rest load late.
        rows = "".join(_entry_row(e, eager=(n == 0)) for n, e in enumerate(entries))
    if not rows:
        return '<p class="sm-meta">Nothing here yet.</p>'
    return f'<ul class="sm-list">{rows}</ul>'


def featured(corpus):
    """What the landing page leads with: EVERY PIECE IN THIS BUILD, without
    anyone listing it. A new piece appears here the moment it is in the corpus
    (staged work in the preview, released work on the site).

    `featured: [slug, ...]` in fragments/home.md only PINS: those entries come
    first, in that order, and the remaining pieces follow, newest first. An
    essay appears only if pinned. A PINNED SLUG THAT IS NOT IN THE BUILD FAILS
    IT: it was set by hand, so a renamed or withdrawn piece would otherwise
    drop off the top of the page without a word.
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
    pinned = {e.slug for e in picks}
    picks.extend(p for p in corpus.pieces if p.slug not in pinned)
    return picks


def _portrait(home):
    """The photograph, if fragments/home.md names one. Its dimensions are read
    from the file so the page does not jump as it loads; it is the first thing
    on the page, so it is NOT lazy."""
    name = home.meta.get("portrait") if home is not None else None
    if not name:
        return ""
    size = _imgsize.size(content.ASSETS / name)
    dims = f' width="{size[0]}" height="{size[1]}"' if size else ""
    return (f'<figure class="sm-portrait"><img src="{esc("/assets/" + name)}" '
            f'alt="{esc(home.meta["portrait_alt"])}"{dims} decoding="async">'
            f'</figure>')


def _emblem(home):
    """His drawn mark, if home.md names one: an alpha mask painted by CSS in
    the page's own ink, so one file is right in light and in dark. It is
    DECORATION beside the heading, hidden from a screen reader; the name
    stays the page's <h1> as text (render_home hides it from sight only)."""
    name = home.meta.get("emblem") if home is not None else None
    if not name:
        return ""
    size = _imgsize.size(content.ASSETS / name) or (1, 1)
    return (f'<span class="sm-emblem" aria-hidden="true" '
            f'style="--sm-emblem:url({esc("/assets/" + name)});'
            f'aspect-ratio:{size[0]}/{size[1]}"></span>')


def _banner(home):
    """The picture behind the opening, if home.md names one. THE FIRST PAINT,
    so not lazy. Any `<stem>-<width>.<ext>` beside the file is offered as a
    smaller candidate, so a phone does not fetch the large one; the tool that
    writes the banner writes those too."""
    name = home.meta.get("banner") if home is not None else None
    if not name:
        return ""
    path = content.ASSETS / name
    size = _imgsize.size(path)
    candidates = []
    for other in sorted(path.parent.glob(f"{path.stem}-*{path.suffix}")):
        width = other.stem.rsplit("-", 1)[1]
        if width.isdigit():
            rel = other.relative_to(content.ASSETS).as_posix()
            candidates.append((int(width), "/assets/" + rel))
    srcset = ""
    if candidates and size:
        candidates.append((size[0], "/assets/" + name))
        srcset = (' srcset="' + ", ".join(f"{esc(u)} {w}w" for w, u in sorted(candidates))
                  + '" sizes="100vw"')
    dims = f' width="{size[0]}" height="{size[1]}"' if size else ""
    focus = home.meta.get("banner_focus")
    style = f' style="object-position:{esc(focus)}"' if focus else ""
    return (f'<img class="sm-banner" src="{esc("/assets/" + name)}"{srcset} '
            f'alt="{esc(home.meta["banner_alt"])}"{dims}{style} '
            # No `decoding="async"`: this is the first screen, and a banner
            # that arrives a frame after the words is a flash of bare page.
            f'fetchpriority="high">')


def _intro(corpus, name):
    """A list page's opening words, from fragments/<name>.md; absent, nothing."""
    if name not in corpus.fragments:
        return ""
    return f'<div class="sm-prose sm-section-intro">{_fragment_html(corpus, name)}</div>'


def _section(corpus, fragment, heading, entries):
    """One of the landing page's lists: a heading linking to the full page,
    the page's opening words, the entries."""
    kind = {"work": "work", "essays": "essays"}[fragment]
    return (f'<section class="sm-featured">'
            f'<h2 class="sm-section-head"><a href="{esc(spec.url_for(kind))}">'
            f'{heading}</a></h2>'
            + _intro(corpus, fragment) + _entry_list(entries, brief=True) + "</section>")


def render_home(corpus, include_unpublished=False):
    """TOP TO BOTTOM: the opening (a banner if there is one, his name, the
    site in his words), what he chose to show first, and what
    is moving. Then the way to everything else.

    THE OPENING IS DECLARED IN fragments/home.md and drawn from files in
    content/assets/: `banner`, `emblem`, `intro`, `portrait`. Each is
    optional and absent means absent, with no placeholder. With a banner the
    opening is a full-screen stage and the lists begin on scroll; without
    one the page is a single column, as it was."""
    home = corpus.fragments.get("home")
    banner = _banner(home)
    emblem = _emblem(home)
    # With an emblem the name is not printed over the opening a second time
    # (the header carries it); it is still the heading, for a screen reader,
    # a search engine and a browser that cannot paint the mask.
    title = "sm-title sm-home-title" + (" sm-home-title-quiet" if emblem else "")
    opening = [_portrait(home), emblem,
               f'<h1 class="{title}">{esc(spec.AUTHOR)}</h1>']
    if home is not None:
        entry = " sm-entry" if home.meta.get("intro") == "entry" else ""
        opening.append(f'<div class="sm-prose sm-intro{entry}">'
                       f'{_fragment_html(corpus, "home")}</div>')
        # ONLY IF THE FRAGMENT DECLARES. A fragment with no front matter has
        # said nothing, and silence must not be promoted into a claim.
        if home.meta.get("mark") and spec.MARKS_SHOWN:
            opening.append('<p class="sm-meta sm-intro-mark">'
                           + chrome.mark(home.meta["mark"], home.meta.get("disclosure", ()))
                           + '</p>')
    # TWO SECTIONS, PIECES THEN ESSAYS (Sean, 15 December 2026), each with
    # a line saying what you are looking at: the same fragment as the top of
    # its own page, so the two never disagree.
    rest = []
    picks = featured(corpus)
    if picks:
        rest.append(_section(corpus, "work", words.get("landing.pieces_heading"), picks))
    if corpus.essays:
        rest.append(_section(corpus, "essays", words.get("landing.essays_heading"),
                             corpus.essays))
    rest.append(activity.render(corpus, activity.load(), human_date))
    if banner:
        marked = " sm-with-emblem" if emblem else ""
        body = (f'<div class="sm-stage">{banner}'
                f'<div class="sm-stage-words{marked}">{"".join(opening)}</div></div>'
                f'<div class="sm-trim sm-stage-rest">{"".join(rest)}</div>')
    else:
        body = "".join(opening + rest)
    return chrome.page(title=spec.TITLE, body=body,
                       description=words.raw("landing.description"),
                       url=spec.url_for("home"), stage=bool(banner))


def render_work(corpus, include_unpublished=False):
    """EVERY RELEASED PIECE, ON ONE PAGE. Finished and unfinished work sit
    side by side and nothing here says which is which. The essays have their
    own page (render_essays) since 15 December 2026."""
    body = (f'<h1 class="sm-title">{words.get("work.title")}</h1>'
            + _intro(corpus, "work")
            + _entry_list(corpus.pieces))
    return chrome.page(title=words.raw("work.title"), body=body, current="work",
                       description=words.raw("work.description"),
                       url=spec.url_for("work"))


def category_pills(corpus):
    """The category filters, or "" while they would be thin: a category is
    offered once it holds spec.CATEGORY_PILLS_MIN essays, and the row only
    when two are (one filter is no choice)."""
    cats = [(c, v) for c, v in corpus.by_category().items()
            if len(v) >= spec.CATEGORY_PILLS_MIN]
    if len(cats) < 2:
        return ""
    pills = "".join(
        f'<li><a href="{esc(spec.url_for("category", category=c))}">'
        f'{esc(spec.CATEGORY_LABELS[c])} ({len(v)})</a></li>' for c, v in cats)
    return f'<ul class="sm-pills">{pills}</ul>'


def render_essays(corpus, include_unpublished=False):
    """EVERY RELEASED ESSAY, newest first."""
    body = (f'<h1 class="sm-title">{words.get("essays.title")}</h1>'
            + _intro(corpus, "essays")
            + category_pills(corpus)
            + f'<div class="sm-essays">{_entry_list(corpus.essays)}</div>')
    return chrome.page(title=words.raw("essays.title"), body=body, current="essays",
                       description=words.raw("essays.description"),
                       url=spec.url_for("essays"))


def render_category_index(corpus, category):
    entries = corpus.by_category().get(category, ())
    label = spec.CATEGORY_LABELS[category]
    body = (f'<h1 class="sm-title">{esc(label)}</h1>'
            f'<p class="sm-dateline">{len(entries)} '
            f'{"post" if len(entries) == 1 else "posts"} &middot; '
            f'<a href="{esc(spec.url_for("essays"))}">{words.get("essays.all")}</a></p>'
            + _entry_list(entries))
    return chrome.page(title=label, body=body, current="essays",
                       description=words.raw("tags.category_description", label=label.lower()),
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
            f'<a href="{esc(spec.url_for("work"))}">{words.get("work.all")}</a></p>'
            + _entry_list(entries))
    return chrome.page(title=title, body=body, current="work",
                       description=words.raw("tags.tag_description", tag=tag),
                       url=spec.url_for("tag", tag=tag))


def render_tags_index(corpus):
    """Every tag with its count. Fourteen of fifteen tags hold one post, so
    the page is small; it exists because /tags/ was a 404 one level above
    fifteen pages that were there."""
    tags = corpus.by_tag()
    pills = "".join(
        f'<li><a href="{esc(spec.url_for("tag", tag=t))}">{esc(t)} ({len(v)})</a></li>'
        for t, v in sorted(tags.items(), key=lambda kv: (-len(kv[1]), kv[0])))
    body = (f'<h1 class="sm-title">{words.get("tags.title")}</h1>'
            f'<p class="sm-dateline">{len(tags)} tags &middot; '
            f'<a href="{esc(spec.url_for("work"))}">{words.get("work.all")}</a></p>'
            + (f'<ul class="sm-pills">{pills}</ul>' if pills else
               f'<p class="sm-meta">{words.get("tags.empty")}</p>'))
    return chrome.page(title=words.raw("tags.title"), body=body, current="work",
                       description=words.raw("tags.description"),
                       url=spec.url_for("tags"))


def render_404(corpus):
    body = (f'<h1 class="sm-title">{words.get("notfound.title")}</h1>'
            f'<p class="sm-lede">{words.get("notfound.lede")}</p>'
            f'<p><a href="{esc(spec.url_for("work"))}">{words.get("notfound.all_work")}</a> '
            f'&middot; <a href="{esc(spec.url_for("home"))}">{words.get("notfound.home")}</a></p>')
    return chrome.page(title=words.raw("notfound.title"), body=body, url=spec.url_for("notfound"),
                       noindex=True)
