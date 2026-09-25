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
