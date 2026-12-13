"""The shell every page goes through.

One funnel, so that `lang`, the viewport, the canonical URL, the OpenGraph
block and the hashed stylesheet link cannot
be forgotten on one page out of thirty. A page that skips the funnel is a page
where one of those is missing and nobody notices for a year.

NO JSON-LD, DELIBERATELY. Structured data would mean a
<script type="application/ld+json">, and the moment the validator's no-script
rule carries one exception it stops being a rule and becomes a negotiation.
OpenGraph and Twitter cards are plain <meta> tags and get most of the benefit.
"""

import hashlib
import html as _html
from pathlib import Path

from . import design, spec, words

ASSETS = Path(__file__).resolve().parent.parent.parent / "content" / "assets"

# The site's icon and the picture a share card falls back to. Both are
# committed files under content/assets/, never drawn at build time: an image
# rendered during `make site` would tie the byte-identical gate to a font
# and a raster library.
FAVICON_SVG = "/assets/favicon.svg"
TOUCH_ICON = "/assets/apple-touch-icon.png"
DEFAULT_SHARE_IMAGE = "/assets/share-default.png"

# One per colour scheme, so the browser chrome around the page matches the
# paper it is showing. The values are the two --sm-paper tokens.
THEME_COLOR_LIGHT = "#fbfaf7"
THEME_COLOR_DARK = "#161513"


def asset_version(src):
    """Content hash for a local asset, or "" if it is not one of ours.

    THE STYLESHEET HAD THIS AND THE SCRIPTS DID NOT, so every change to
    gallery.js reached a first-time visitor and nobody else: the browser served
    the copy it already had, against a freshly built page that expected the new
    one. It cost a real debugging detour -- a feature measured as working from
    curl and broken in the browser, on the same bytes.
    """
    if not src.startswith("/assets/"):
        return ""
    path = ASSETS / src[len("/assets/"):]
    if not path.exists():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


def esc(text):
    return _html.escape(str(text), quote=True)


def _meta(name, content, prop=False):
    if not content:
        return ""
    key = "property" if prop else "name"
    return f'<meta {key}="{esc(name)}" content="{esc(content)}">'


def head(*, title, description="", url="/", kind="website", image=None,
         noindex=False, styles=(), scripts=()):
    full_title = title if title == spec.TITLE else f"{title} — {spec.TITLE}"
    parts = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{esc(full_title)}</title>",
        _meta("description", description),
        f'<link rel="canonical" href="{esc(spec.absolute(url))}">',
        # The content hash IS the cache-buster; there is no integer to forget.
        f'<link rel="stylesheet" href="{esc(spec.url_for("stylesheet"))}'
        f'?v={design.stylesheet_version()}">',
        f'<link rel="icon" href="{esc(FAVICON_SVG)}" type="image/svg+xml">',
        f'<link rel="apple-touch-icon" href="{esc(TOUCH_ICON)}">',
        # Without these, a dark-scheme reader gets light scrollbars and form
        # controls, and a browser that tints its chrome tints it white.
        '<meta name="color-scheme" content="light dark">',
        f'<meta name="theme-color" media="(prefers-color-scheme: light)" '
        f'content="{THEME_COLOR_LIGHT}">',
        f'<meta name="theme-color" media="(prefers-color-scheme: dark)" '
        f'content="{THEME_COLOR_DARK}">',
        _meta("og:site_name", spec.TITLE, prop=True),
        _meta("og:title", title, prop=True),
        _meta("og:description", description, prop=True),
        _meta("og:type", kind, prop=True),
        _meta("og:url", spec.absolute(url), prop=True),
        # A page with a picture of its own gets the large card; everything
        # else shares one wordmark image rather than an empty preview.
        _meta("twitter:card", "summary_large_image" if image else "summary"),
        _meta("og:image", spec.absolute(image or DEFAULT_SHARE_IMAGE), prop=True),
    ]
    if noindex:
        parts.append(_meta("robots", "noindex"))
    for href in styles:
        parts.append(f'<link rel="stylesheet" href="{esc(href)}">')
    for entry in scripts:
        # DEFER IS THE DEFAULT, and opting out is the thing you have to say.
        #
        # Scripts are emitted in <head>, so without `defer` they execute
        # before the document they are about exists. The gallery shipped
        # exactly like that: getElementById returned null, the script's own
        # guard returned early, and nothing filtered, errored or logged. A
        # render-blocking head script is almost never what a content site
        # wants, so the safe behaviour is the one you get for free.
        blocking = str(entry.get("defer", "true")).lower() == "false"
        attr = "" if blocking else " defer"
        version = asset_version(entry["src"])
        src = entry["src"] + (f"?v={version}" if version else "")
        parts.append(f'<script src="{esc(src)}"{attr}></script>')
    return "".join(p for p in parts if p)


MAIN_ID = "main"

# THE PICTURE VIEWER. One shared script, asked for with `viewer: true` in a
# piece's or a chapter's front matter. It is NOT declared under `scripts:`,
# which is for a page's own interactive figure and demands a static picture
# as its fallback; here the fallback is the page itself, whose links open the
# pictures with the script off.
VIEWER_SCRIPT = "viewer.js"
# CARD PREVIEWS, the same way: `card_previews: true` adds one shared script
# that shows a card's picture beside a link carrying `data-card`, as Mana Map
# does on hover. Without it the link still opens the card on the map.
CARDTIP_SCRIPT = "cardtip.js"


def viewer_scripts(entry):
    """The page's declared scripts, plus the shared ones it asked for."""
    scripts = list(entry.meta.get("scripts", ()))
    if entry.meta.get("viewer"):
        scripts.append({"src": "/assets/" + VIEWER_SCRIPT})
    if entry.meta.get("card_previews"):
        scripts.append({"src": "/assets/" + CARDTIP_SCRIPT})
    return scripts


def viewer(entry):
    """The viewer's markup, inert until the script clones it, and the line
    for a visitor without scripts. EVERY WORD COMES FROM site.toml; the
    script holds none."""
    if not entry.meta.get("viewer"):
        return ""
    return (
        '<template id="sm-viewer">'
        f'<dialog class="sm-viewer" aria-label="{words.get("viewer.label")}">'
        '<div class="sm-viewer-stage">'
        '<img class="sm-viewer-img" alt="" decoding="async">'
        '</div>'
        '<div class="sm-viewer-bar">'
        f'<button class="sm-viewer-prev" type="button" aria-label="{words.get("viewer.previous")}">'
        '<span aria-hidden="true">&larr;</span></button>'
        '<p class="sm-viewer-caption"><span class="sm-viewer-name"></span>'
        # Whatever link the picture's own caption holds, repeated here.
        '<a class="sm-viewer-more sm-external" rel="noopener" hidden></a>'
        '<span class="sm-viewer-count"></span></p>'
        f'<button class="sm-viewer-next" type="button" aria-label="{words.get("viewer.next")}">'
        '<span aria-hidden="true">&rarr;</span></button>'
        '</div>'
        f'<button class="sm-viewer-close" type="button" aria-label="{words.get("viewer.close")}">'
        '<span aria-hidden="true">&times;</span></button>'
        '</dialog></template>'
        f'<noscript><p class="sm-meta">{words.get("viewer.noscript")}</p></noscript>')


def cardtip(entry):
    """Card previews need no markup of their own (the script builds the
    panel from the links), only the line for a visitor without scripts."""
    if not entry.meta.get("card_previews"):
        return ""
    return f'<noscript><p class="sm-meta">{words.get("cardtip.noscript")}</p></noscript>'


def mark(name, disclosure=()):
    """A provenance mark, as it is shown beside a title.

    ONE FUNCTION, so an essay, a piece, a list row, the landing page and the
    gallery cannot each grow their own wording for the same four claims. The
    label comes from spec.MARK_LABELS; `disclosure` adds a qualifier for the
    parts a reader can see (generated images, assisted code).

    It links to the standing piece on how the site uses AI once that exists
    (spec.PROVENANCE_PIECE), and is plain text until then.
    """
    if not spec.MARKS_SHOWN:
        return ""     # suspended; see spec.MARKS_SHOWN. Every caller drops "".
    label = esc(spec.MARK_LABELS[name])
    if spec.PROVENANCE_PIECE:
        href = spec.url_for("piece", slug=spec.PROVENANCE_PIECE)
        label = f'<a href="{esc(href)}">{label}</a>'
    extra = [spec.DISCLOSURE_QUALIFIERS[d] for d in spec.DISCLOSURES
             if d in disclosure and d in spec.DISCLOSURE_QUALIFIERS]
    tail = "".join(f", {esc(q)}" for q in extra)
    return f'<span class="sm-mark" data-mark="{esc(name)}">{label}{tail}</span>'

def nav(current=None):
    items = []
    for key, label, kind, target in spec.NAV:
        if kind == "internal":
            href = spec.url_for(target)
            cur = ' aria-current="page"' if key == current else ""
            items.append(f'<a href="{esc(href)}"{cur}>{esc(label)}</a>')
        else:
            # A DEPARTURE. Mana Map is a different site, on a different origin,
            # in a different visual world; the class and the arrow say you are
            # leaving rather than navigating. `rel="noopener"` because this is
            # now genuinely cross-origin, matching the footer's outbound links.
            items.append(f'<a class="sm-depart" href="{esc(target)}" '
                         f'rel="noopener">{esc(label)}</a>')
    # The skip link is the first thing in the tab order and invisible until
    # it has focus; `#main` is the <main> every page renders.
    return (f'<a class="sm-skip" href="#{MAIN_ID}">{words.get("chrome.skip")}</a>'
            f'<header class="sm-head"><div class="sm-head-inner">'
            f'<a class="sm-wordmark" href="{esc(spec.url_for("home"))}">'
            f'{esc(words.get("chrome.home"))}</a>'
            f'<nav class="sm-nav" aria-label="Site">{"".join(items)}</nav>'
            f'</div></header>')


def footer():
    years = (f"{spec.COPYRIGHT_FROM}–{spec.COPYRIGHT_TO}"
             if spec.COPYRIGHT_TO != spec.COPYRIGHT_FROM else str(spec.COPYRIGHT_FROM))
    return (f'<footer class="sm-foot"><div class="sm-foot-inner">'
            f'<span>© {years} {esc(spec.AUTHOR)}</span>'
            # Without this the © reads as "all rights reserved", which is the
            # opposite of the repository's LICENSE.
            f'<a href="{esc(spec.LICENSE_URL)}" rel="license noopener">'
            f'CC BY 4.0</a>'
            # LOOK AND LEAVE. There was a Feed link and an Email link here;
            # a visitor to this site reads and explores, and cannot subscribe
            # or write in. A test refuses a `mailto:` anywhere in the tree.
            f'<a href="https://github.com/macrae" rel="noopener">GitHub</a>'
            f'</div></footer>')


def page(*, title, body, description="", url="/", current=None, kind="website",
         image=None, noindex=False, wide=False, styles=(), scripts=(),
         stage=False):
    # `wide` is False for prose, True for a wide page, or "full" for a piece
    # that takes the whole window and lays itself out.
    # `stage`: the page opens on a full-screen stage it lays out itself (the
    # landing page with a banner). <main> takes the window and the header
    # floats over the picture; the page puts its own columns inside.
    trim = ("sm-stage-page" if stage
            else "sm-full" if wide == "full"
            else "sm-wide" if wide else "sm-trim")
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n<head>'
        + head(title=title, description=description, url=url, kind=kind,
               image=image, noindex=noindex, styles=styles, scripts=scripts)
        + ("</head>\n<body class=\"sm-has-stage\">" if stage else "</head>\n<body>")
        + nav(current)
        + f'<main class="{trim}" id="{MAIN_ID}">{body}</main>'
        + footer()
        + "</body>\n</html>\n"
    )
