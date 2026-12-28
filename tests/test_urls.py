"""The migration safety net: nobody's bookmarks break."""

import pathlib

import pytest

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
    migrated = sum(1 for e in corpus.essays if e.meta.get("wp_link"))
    assert checked == migrated >= 1, f"only {checked} posts carry a wp_link"


def test_no_ESSAY_claims_a_reserved_path(corpus):
    """Scoped to essays on purpose. RESERVED_SLUGS protects the TOP-LEVEL
    namespace, because essays live at /<slug>/. A piece lives at
    /projects/<slug>/ and cannot collide with it -- which is why there is a
    piece legitimately called mana-map sitting at /projects/mana-map/ while
    the top-level /mana-map/ stays reserved.

    The first version of this test asserted over every entry and failed on
    exactly that piece: a check firing on correct data."""
    checked = 0
    for entry in corpus.essays:
        assert entry.slug not in spec.RESERVED_SLUGS, f"{entry.slug} is reserved"
        checked += 1
    assert checked == len(corpus.essays) >= 1

    for entry in corpus.pieces:
        assert entry.output_path.startswith("projects/"), f"{entry.slug} escaped /projects/"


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


def test_the_piece_page_link_matches_spec():
    """The Mana Map piece's hand-off is RAW HTML inside markdown, so it bypasses
    the renderer's link handling entirely — nothing rewrites it, nothing checks
    it, and it cannot read spec.MANAMAP_URL. Two copies of one URL is how a
    subdomain change fixes one and leaves the piece pointing at the old
    address.

    Prove it by re-introducing the bug: change either copy alone."""
    page = (pathlib.Path(__file__).resolve().parent.parent
            / "content" / "work" / "mana-map" / "index.md")
    body = page.read_text(encoding="utf-8")
    assert f'href="{spec.MANAMAP_URL}"' in body, (
        f"the piece does not link to {spec.MANAMAP_URL}")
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


# ------------------------------------------------------- addresses that moved

WORKER = (pathlib.Path(__file__).resolve().parent.parent
          / "worker" / "src" / "index.js")


def test_the_worker_moved_table_matches_spec():
    """The Worker is JavaScript, so it holds a copy of spec.REDIRECTS. A row
    added to one and not the other is either a page that 404s at the address
    people hold, or a redirect over a page that still exists.

    Prove it by re-introducing the bug: change one row in index.js alone."""
    import re
    source = WORKER.read_text(encoding="utf-8")
    table = source.split("const MOVED = [")[1].split("];")[0]
    rows = re.findall(r'\["([^"]+)",\s*"([^"]+)",\s*"([^"]+)"\]', table)
    assert rows == [tuple(r) for r in spec.REDIRECTS], (
        "worker/src/index.js MOVED and spec.REDIRECTS disagree")
    assert len(rows) >= 1


def test_every_moved_address_lands_on_a_page_that_exists(released, site):
    checked = 0
    for old, new, how in spec.REDIRECTS:
        assert how in ("exact", "prefix", "all"), how
        assert old.startswith("/") and old.endswith("/"), old
        assert (new.lstrip("/") + "index.html") in site, (
            f"{old} redirects to {new}, which the build does not write")
        checked += 1
    assert checked == len(spec.REDIRECTS) >= 1
    # Every address a piece has had carries over, each in ONE hop: a chain
    # (/work/ -> /pieces/ -> /projects/) costs a visitor two round trips.
    prefixes = [(o, n) for o, n, how in spec.REDIRECTS if how == "prefix"]
    assert ("/pieces/", "/projects/") in prefixes and ("/work/", "/projects/") in prefixes
    olds = {o for o, _, _ in spec.REDIRECTS}
    for old, new, _ in spec.REDIRECTS:
        assert not any(new.startswith(o) for o in olds), f"{old} goes to {new}, which moves again"
    for piece in released.pieces:
        assert piece.url == "/projects/" + piece.slug + "/"


def test_no_redirect_shadows_another():
    olds = [o for o, _, _ in spec.REDIRECTS]
    for a in olds:
        for b in olds:
            assert a == b or not a.startswith(b), f"{b} shadows {a}"


@pytest.mark.parametrize("path, refused", [
    ("essays/index.html", True),             # exact: the index moved
    ("essays/extra/index.html", False),      # ...and nothing was beneath it
    ("pieces/index.html", True),
    ("pieces/mana-map/index.html", True),
    ("pieces/mana-map/media/a.png", True),
    ("work/mana-map/index.html", True),
    ("about/index.html", True),
    ("projects/mana-map/index.html", False),
    ("writing/index.html", False),
    ("writing/mathematics/index.html", False),
    ("about-time/index.html", False),        # a prefix of the NAME, not the path
])
def test_the_build_refuses_a_page_under_a_redirect(path, refused):
    """The Worker answers a moved address before it looks for a file, so such a
    page would be built, deployed and unreachable."""
    from sitegen import build, content
    if refused:
        with pytest.raises(content.ContentError, match="redirects"):
            build.refuse_shadowed({path: b""})
    else:
        build.refuse_shadowed({path: b""})


def test_essays_cannot_take_a_redirected_name():
    for old, _, _ in spec.REDIRECTS:
        assert old.strip("/") in spec.RESERVED_SLUGS, old


# ----------------------------------------------- look and leave, and no biography

def test_there_is_no_about_page_and_no_feed(site):
    for gone in ("about/index.html", "feed.xml", "pieces/index.html",
                 "essays/index.html", "work/index.html"):
        assert gone not in site, f"{gone} is still built"
    for kind in ("about", "feed", "writing", "projects", "project"):
        assert kind not in spec.KIND_PATHS, f"page kind {kind!r} still exists"


def test_no_page_offers_a_way_to_write_in_or_subscribe(site):
    """Visitors read and explore. No mailto:, no feed link, no form."""
    checked = 0
    for path, blob in site.items():
        if not path.endswith(".html"):
            continue
        html = blob.decode("utf-8")
        for trace in ("mailto:", "application/atom+xml", "application/rss+xml",
                      "<form", "feed.xml"):
            assert trace not in html, f"{path} contains {trace!r}"
        checked += 1
    assert checked >= len(spec.PAGE_KINDS)


def test_the_plan_itself_is_checked_against_the_redirects(released, monkeypatch):
    """`refuse_shadowed` only matters if the build calls it. Move /projects/ and
    the real plan must refuse to be made."""
    from sitegen import build, content
    monkeypatch.setattr(spec, "REDIRECTS", spec.REDIRECTS + (("/projects/", "/", "all"),))
    with pytest.raises(content.ContentError, match="projects/"):
        build.plan(released)
