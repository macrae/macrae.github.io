"""The migration safety net: nobody's bookmarks break."""

import pathlib

from sitegen import spec


def test_every_migrated_post_keeps_its_wordpress_permalink(corpus):
    """WordPress served /<slug>/ with no date hierarchy, which a static site
    reproduces exactly as <slug>/index.html. This asserts we actually did,
    for every post that carries a recorded original URL."""
    checked = 0
    for entry in corpus.essays:
        original = entry.meta.get("wp_link")
        if not original:
            continue
        expected = spec.absolute(spec.url_for("essay", slug=entry.slug))
        assert original.rstrip("/") + "/" == expected, (
            f"{entry.slug}: was served at {original}, would now be at "
            f"{expected} — an inbound link would break")
        checked += 1
    assert checked >= 12, f"only {checked} posts carry a wp_link"


def test_no_ESSAY_claims_a_reserved_path(corpus):
    """Scoped to essays on purpose. RESERVED_SLUGS protects the TOP-LEVEL
    namespace, because essays live at /<slug>/. A project lives at
    /projects/<slug>/ and cannot collide with it -- which is why there is a
    project legitimately called mana-map sitting at /projects/mana-map/ while
    the top-level /mana-map/ stays reserved.

    The first version of this test asserted over every entry and failed on
    exactly that project: a check firing on correct data."""
    checked = 0
    for entry in corpus.essays:
        assert entry.slug not in spec.RESERVED_SLUGS, f"{entry.slug} is reserved"
        checked += 1
    assert checked >= 12

    for entry in corpus.projects:
        path = spec.path_for("project", slug=entry.slug)
        assert path.startswith("projects/"), f"{entry.slug} escaped /projects/"


def test_mana_map_is_never_emitted_by_this_renderer(corpus):
    """Nothing may occupy the top-level path the project is named after. The
    old reason was a collision with another repository's Pages site at this
    domain; now it is that a page there shadows spec.MANAMAP_URL, which is
    where every link in the site points."""
    from sitegen import build
    pages = build.plan(corpus)
    for path in pages:
        assert not path.startswith("mana-map/"), (
            f"this renderer emitted {path}, colliding with the other repository")


def test_the_project_page_link_matches_spec():
    """The project page's hand-off is RAW HTML inside markdown, so it bypasses
    the renderer's link handling entirely — nothing rewrites it, nothing checks
    it, and it cannot read spec.MANAMAP_URL. Two copies of one URL is how a
    subdomain change fixes the nav and leaves the project page pointing at the
    old address.

    Prove it by re-introducing the bug: change either copy alone."""
    page = (pathlib.Path(__file__).resolve().parent.parent
            / "content" / "projects" / "mana-map" / "index.md")
    body = page.read_text(encoding="utf-8")
    assert f'href="{spec.MANAMAP_URL}"' in body, (
        f"the project page does not link to {spec.MANAMAP_URL}")
    assert "/mana-map/\"" not in body.replace(spec.MANAMAP_URL, ""), (
        "a root-relative /mana-map/ link survives; it resolves nowhere now")


def test_the_worker_redirect_matches_spec():
    """The Worker 301s seanmacrae.com/mana-map/ to Mana Map, and it is
    JavaScript, so it holds a third copy of the URL. Same failure as above:
    move the subdomain, and the redirect keeps sending people to the old one.

    Prove it by re-introducing the bug: change the copy in index.js alone."""
    worker = (pathlib.Path(__file__).resolve().parent.parent
              / "worker" / "src" / "index.js").read_text(encoding="utf-8")
    assert f'const MANAMAP_URL = "{spec.MANAMAP_URL}";' in worker, (
        f"worker/src/index.js does not redirect to {spec.MANAMAP_URL}")


# ---------------------------------------------------------------- the About page

def test_about_is_a_page_and_not_a_project(corpus):
    """About used to have no home. `render_about` hunted `all_entries` for the
    slug, so the only way to write one was to file it under content/projects/
    and have build.py skip emitting /projects/about/ -- which left it in the
    Projects INDEX and on the home page, linking at a page that was never
    written. It lives in content/pages/ now and is reachable only as
    `corpus.about`."""
    assert corpus.about is not None, "content/pages/about/index.md is missing"
    assert corpus.about.kind == "about"
    assert "about" not in {e.slug for e in corpus.all_entries}, (
        "About is in all_entries, which drives by_tag() and the sitemap's "
        "per-entry loop -- it belongs in neither")
    assert "about" not in {p.slug for p in corpus.projects}


def test_about_is_emitted_once_and_never_under_projects(corpus):
    from sitegen import build
    pages = build.plan(corpus)
    assert "about/index.html" in pages
    assert "projects/about/index.html" not in pages


def test_the_about_page_says_something(corpus):
    """The placeholder shipped for the life of the site: the one page a
    portfolio exists to have read rendered 'Not written yet.' A build that can
    silently fall back to it is a build that can lose the page again."""
    from sitegen import render
    html = render.render_about(corpus)
    assert "Not written yet" not in html
    assert len(html) > 2000, f"the About page is {len(html)} bytes; that is a stub"
    assert corpus.about.meta.get("summary"), (
        "no summary -- the meta description falls back to 'About Sean MacRae.', "
        "which is what every search result and social card showed")
    assert corpus.about.meta["summary"] in html
