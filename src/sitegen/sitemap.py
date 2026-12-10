"""sitemap.xml and robots.txt.

No <lastmod> unless the entry declares `updated`. An invented lastmod is a
claim about a date nobody recorded — absent means absent.
"""

from . import gallery, spec
from .chrome import esc


def render_sitemap(corpus):
    urls = [spec.url_for("home"), spec.url_for("work")]
    urls += [spec.url_for("category", category=c) for c in corpus.by_category()]
    urls += [spec.url_for("tag", tag=t) for t in corpus.by_tag()]
    # THE GALLERY IS ONE ADDRESS. It shows one picture at random and no
    # picture has a page of its own, so there is nothing below it to list.
    if gallery.load():
        urls.append(spec.url_for("gallery"))
    rows = []
    for u in urls:
        rows.append(f"<url><loc>{esc(spec.absolute(u))}</loc></url>")
    # Mana Map is on this domain and built elsewhere. It is listed here
    # because this is the domain's only sitemap, and only while the piece that
    # introduces it is released.
    if any(e.slug == "mana-map" and e.published for e in corpus.pieces):
        rows.append(f"<url><loc>{esc(spec.MANAMAP_URL)}</loc></url>")
    for e in corpus.every_page():
        if e.meta.get("noindex"):
            continue
        mod = e.meta.get("updated")
        lastmod = f"<lastmod>{esc(mod)}</lastmod>" if mod else ""
        rows.append(f"<url><loc>{esc(spec.absolute(e.url))}</loc>{lastmod}</url>")
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(rows) + "\n</urlset>\n")


def render_robots(corpus):
    return ("User-agent: *\n"
            "Allow: /\n\n"
            f"Sitemap: {spec.absolute(spec.url_for('sitemap'))}\n")
