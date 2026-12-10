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


def _dateline(entry, link_category=True):
    bits = [f'<time datetime="{esc(entry.date)}">{esc(human_date(entry.date))}</time>']
    if entry.category and link_category:
        bits.append(f'<a href="{esc(spec.url_for("category", category=entry.category))}">'
                    f'{esc(spec.CATEGORY_LABELS[entry.category])}</a>')
    if entry.meta.get("updated"):
        bits.append(f"revised {esc(month_year(entry.meta['updated']))}")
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

def _disclosure(entry, scope="page"):
    """The provenance note. Rendered at the END of the article, in the position
    a colophon goes -- it is a signature on the piece, not a warning label.

    A page with an empty `disclosure` gets the STRONGEST sentence on the site,
    which is the point of requiring the field: the claim is made deliberately by
    a person, once, in a file, and a reader can check it against the repository.
    """
    declared = [d for d in spec.DISCLOSURES if d in entry.meta.get("disclosure", [])]
    if declared:
        text = " ".join(spec.DISCLOSURE_NOTES[d] for d in declared)
    elif scope == "intro":
        text = spec.DISCLOSURE_NONE_INTRO
    else:
        text = spec.DISCLOSURE_NONE
    return (f'<p class="sm-disclosure">{esc(text)} '
            f'<a href="{esc(spec.url_for("about"))}#{spec.DISCLOSURE_ANCHOR}">'
            f'Why this is here</a>.</p>')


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


def _byline(corpus):
    """The one-line bio, read off the About page so it exists once."""
    bio = (corpus.about.meta.get("bio") if corpus.about else None)
    if not bio:
        return ""
    return (f'<p class="sm-byline">{esc(bio)} '
            f'<a href="{esc(spec.url_for("about"))}">More about me</a>.</p>')


def render_essay(corpus, entry, check_internal=None):
    body = (f'<article class="sm-prose">'
            f'<h1 class="sm-title">{esc(entry.title)}</h1>'
            + _dateline(entry)
            + (f'<p class="sm-lede">{esc(entry.meta["summary"])}</p>'
               if entry.meta.get("summary") else "")
            + _noscript_fallback(entry)
            + _body_html(entry, check_internal)
            + _tag_pills(entry)
            + _disclosure(entry)
            + "</article>"
            # OUTSIDE the <article>. A stranger arriving from a search result or
            # a shared link used to finish the piece and find tags, a provenance
            # note and the exit -- eleven published essays, eleven dead ends.
            # This is not part of the essay, so it sits after it.
            + _byline(corpus)
            + _read_next(corpus, entry))
    return chrome.page(
        title=entry.title, body=body, description=entry.meta.get("summary", ""),
        url=entry.url, current="writing", kind="article",
        image=entry.meta.get("hero"), noindex=entry.meta.get("noindex", False),
        styles=entry.meta.get("styles", ()), scripts=entry.meta.get("scripts", ()))


def render_project(corpus, entry, check_internal=None):
    body = (f'<article class="sm-prose">'
            f'<h1 class="sm-title">{esc(entry.title)}</h1>'
            # No category link: categories are a WRITING taxonomy living under
            # /writing/, and a project does not belong in one.
            + _dateline(entry, link_category=False)
            + (f'<p class="sm-lede">{esc(entry.meta["summary"])}</p>'
               if entry.meta.get("summary") else "")
            + _body_html(entry, check_internal)
            + _tag_pills(entry)
            + _disclosure(entry)
            + "</article>")
    return chrome.page(
        title=entry.title, body=body, description=entry.meta.get("summary", ""),
        url=entry.url, current="projects", kind="article",
        styles=entry.meta.get("styles", ()), scripts=entry.meta.get("scripts", ()))


# ------------------------------------------------------------------ indexes

def _entry_row(entry):
    meta = [f'<time datetime="{esc(entry.date)}">{esc(month_year(entry.date))}</time>']
    if entry.category and entry.kind == "essay":
        meta.append(f'<a href="{esc(spec.url_for("category", category=entry.category))}">'
                    f'{esc(spec.CATEGORY_LABELS[entry.category])}</a>')
    summary = entry.meta.get("summary") or ""
    return (f'<li class="sm-item">'
            f'<h2><a href="{esc(entry.url)}">{esc(entry.title)}</a></h2>'
            f'<p class="sm-meta">{" &middot; ".join(meta)}</p>'
            + (f"<p>{esc(summary)}</p>" if summary else "")
            + "</li>")


def _entry_list(entries):
    if not entries:
        return '<p class="sm-meta">Nothing here yet.</p>'
    return f'<ul class="sm-list">{"".join(_entry_row(e) for e in entries)}</ul>'


def _doors(corpus, include_unpublished=False):
    """The three entrances, with their sizes COMPUTED.

    A hand-written "11 essays" goes stale the first time one is published and
    nobody notices, because nothing renders a number twice. Every count here is
    read off the corpus.

    The gallery's figure is the PUBLISHED count, deliberately, so the door and
    the page it opens agree. The archive holds ~2,400 images; the site shows
    what has been published, and a door promising 2,400 pictures would be a door
    that lies.
    """
    images = gallery.load(include_unpublished)
    prompts = len({gallery.series_of(i) for i in images})
    # The three he writes MOST, not all five alphabetically -- "culture, data
    # science, machine learning, mathematics and practice" is every category in
    # the vocabulary and so describes nothing. Ties break on the label, so the
    # order cannot depend on dict insertion.
    by_cat = corpus.by_category()
    top = sorted(by_cat, key=lambda c: (-len(by_cat[c]), spec.CATEGORY_LABELS[c]))[:3]
    cats = [spec.CATEGORY_LABELS[c].lower() for c in top]

    doors = [
        ("writing", "Writing",
         f"{len(corpus.essays)} "
         f"{'essay' if len(corpus.essays) == 1 else 'essays'}",
         "Worked problems and arguments — " + _commas(cats) + "."),
        ("projects", "Projects",
         f"{len(corpus.projects)} "
         f"{'project' if len(corpus.projects) == 1 else 'projects'}",
         "Things built far enough to be used rather than described."),
        ("gallery", "Gallery",
         f"{len(images)} {'image' if len(images) == 1 else 'images'}",
         f"{prompts} pictures with their variations, grouped by theme."),
    ]
    cards = "".join(
        f'<a class="sm-door" href="{esc(spec.url_for(kind))}">'
        f'<strong>{esc(label)}</strong>'
        f'<span class="sm-door-count">{esc(count)}</span>'
        f'<span class="sm-door-blurb">{esc(blurb)}</span></a>'
        for kind, label, count, blurb in doors)
    return f'<nav class="sm-doors" aria-label="Sections">{cards}</nav>'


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


def _commas(items):
    """"a, b and c". Oxford comma deliberately absent; the site's prose does not
    use one."""
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def render_home(corpus, include_unpublished=False):
    # THE ORDER IS THE ARGUMENT. This page used to open on a bare "Recent
    # writing" heading with no statement of whose site it is, which made Writing
    # the default section and left the Gallery reachable only through the nav.
    # Now: who this is, then three equal doors, then what is newest.
    intro = _fragment_html(corpus, "home") if "home" in corpus.fragments else ""
    # THE PAGE HAS A NAME AND A ONE-LINE ANSWER. It had no h1 at all, and the
    # first screen never said what Sean does: that sentence lived in the byline
    # under every essay and nowhere a visitor lands. The standfirst is read off
    # the About page, like the byline, so it exists once.
    standfirst = (corpus.about.meta.get("standfirst") if corpus.about else None)
    body = [f'<h1 class="sm-title sm-home-title">{esc(spec.AUTHOR)}</h1>']
    if standfirst:
        body.append(f'<p class="sm-dateline sm-standfirst">{esc(standfirst)}</p>')
    body.append(f'<div class="sm-prose sm-intro">{intro}</div>' if intro else "")
    body.append(_doors(corpus, include_unpublished))
    body.append(_strip(corpus, include_unpublished))

    # ONLY IF THE FRAGMENT DECLARES. `_disclosure` renders the strongest claim
    # on the site when it finds nothing, which is right for a page that must
    # declare and wrong here: a fragment with no front matter has said nothing,
    # and silence must not be promoted into "written by hand".
    home = corpus.fragments.get("home")
    # scope="intro": this page is a COMPOSITE. The claim covers the authored
    # introduction, not the essay summaries rendered in Latest below it.
    note = (_disclosure(home, scope="intro") if home is not None
            and "disclosure" in home.meta else "")

    recent = corpus.essays[:4]
    body.append('<h2 class="sm-section-head">Latest</h2>')
    body.append(_entry_list(recent))
    if len(corpus.essays) > len(recent):
        body.append(f'<p class="sm-meta" style="margin-top:1rem">'
                    f'<a href="{esc(spec.url_for("writing"))}">All writing '
                    f'&rarr;</a></p>')
    if note:
        body.append(note)
    # The hand-off to the other site, drawn as a departure. The URL comes from
    # spec so this and the nav entry cannot drift apart.
    body.append(
        f'<a class="sm-depart-card" href="{esc(spec.MANAMAP_URL)}" rel="noopener">'
        '<strong>Mana Map &#8599;</strong>'
        '<span>A workbench for designing and measuring Commander decks: a '
        '34,900-card atlas, a seeded simulator, and every claim carrying the '
        'experiment behind it.</span></a>')
    return chrome.page(title=spec.TITLE, body="".join(body),
                       description=spec.TAGLINE, url=spec.url_for("home"))


def render_writing_index(corpus):
    intro = (f'<div class="sm-prose">{_fragment_html(corpus, "writing")}</div>'
             if "writing" in corpus.fragments else "")
    cats = corpus.by_category()
    pills = "".join(
        f'<li><a href="{esc(spec.url_for("category", category=c))}">'
        f'{esc(spec.CATEGORY_LABELS[c])} ({len(v)})</a></li>'
        for c, v in cats.items())
    body = (f'<h1 class="sm-title">Writing</h1>'
            + intro
            + (f'<ul class="sm-pills">{pills}</ul>' if pills else "")
            + '<h2 class="sm-section-head">All posts</h2>'
            + _entry_list(corpus.essays))
    return chrome.page(title="Writing", body=body, current="writing",
                       description="Essays on data science, mathematics and culture.",
                       url=spec.url_for("writing"))


def render_category_index(corpus, category):
    entries = corpus.by_category().get(category, ())
    label = spec.CATEGORY_LABELS[category]
    body = (f'<h1 class="sm-title">{esc(label)}</h1>'
            f'<p class="sm-dateline">{len(entries)} '
            f'{"post" if len(entries) == 1 else "posts"} &middot; '
            f'<a href="{esc(spec.url_for("writing"))}">all writing</a></p>'
            + _entry_list(entries))
    return chrome.page(title=label, body=body, current="writing",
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
            f'<a href="{esc(spec.url_for("writing"))}">all writing</a></p>'
            + _entry_list(entries))
    return chrome.page(title=title, body=body, current="writing",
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
            f'<a href="{esc(spec.url_for("writing"))}">all writing</a></p>'
            + (f'<ul class="sm-pills">{pills}</ul>' if pills else
               '<p class="sm-meta">Nothing tagged yet.</p>'))
    return chrome.page(title="Tags", body=body, current="writing",
                       description="Every tag on the site, with its posts.",
                       url=spec.url_for("tags"))


def render_projects(corpus):
    intro = (f'<div class="sm-prose">{_fragment_html(corpus, "projects")}</div>'
             if "projects" in corpus.fragments else "")
    body = (f'<h1 class="sm-title">Projects</h1>' + intro
            + _entry_list(corpus.projects))
    return chrome.page(title="Projects", body=body, current="projects",
                       description="Things built, and what they were for.",
                       url=spec.url_for("projects"))


def render_about(corpus):
    about = corpus.about
    if about is None:
        body = ('<h1 class="sm-title">About</h1>'
                '<p class="sm-meta">Not written yet.</p>')
    else:
        body = (f'<article class="sm-prose"><h1 class="sm-title">'
                f'{esc(about.title)}</h1>{_body_html(about)}'
                f'{_disclosure(about)}</article>')
    # The authored summary if there is one. "About Sean MacRae." is what a
    # search result and every social card showed while a real page existed.
    description = (about.meta.get("summary") if about else None) or f"About {spec.AUTHOR}."
    return chrome.page(title="About", body=body, current="about",
                       description=description,
                       url=spec.url_for("about"))


def render_404(corpus):
    body = ('<h1 class="sm-title">Not found</h1>'
            '<p class="sm-lede">There is nothing at this address.</p>'
            f'<p><a href="{esc(spec.url_for("writing"))}">All writing</a> '
            f'&middot; <a href="{esc(spec.url_for("gallery"))}">Gallery</a> '
            f'&middot; <a href="{esc(spec.url_for("home"))}">Home</a></p>')
    return chrome.page(title="Not found", body=body, url=spec.url_for("notfound"),
                       noindex=True)
