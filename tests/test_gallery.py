"""The gallery: the first page on this site allowed to ship JavaScript."""

import json
import pathlib
import re
import shutil
import sys
import tempfile

import pytest

from sitegen import build, design, facets, gallery, spec


@pytest.fixture(scope="module")
def tree(request):
    from sitegen import content
    root = pathlib.Path(tempfile.mkdtemp())
    build.write(build.plan(content.load()), root=root)
    yield root
    shutil.rmtree(root)


def test_published_images_render_as_tiles(tree):
    images = gallery.load()
    assert len(images) >= 10, f"only {len(images)} published images to test with"
    html = (tree / "gallery" / "index.html").read_text(encoding="utf-8")
    tiles = re.findall(r'class="sm-tile"', html)
    assert len(tiles) == len(images), f"{len(tiles)} tiles for {len(images)} images"


def test_an_unpublished_image_is_absent_from_the_page_AND_from_disk(tree):
    """A staged image must not be sitting on the server for anyone who guesses
    its filename. The page not linking to it is not enough."""
    raw = json.loads(gallery.INDEX.read_text(encoding="utf-8"))["images"]
    unpublished = [i for i in raw if i.get("status") != "published"]
    html = (tree / "gallery" / "index.html").read_text(encoding="utf-8")
    checked = 0
    for image in unpublished:
        assert image["file"] not in html, f"{image['file']} leaked into the page"
        assert not (tree / "gallery" / "images" / image["file"]).exists(), (
            f"{image['file']} was copied to the server despite being "
            f"{image['status']}")
        checked += 1
    # Deliberately no floor: everything may legitimately be published. The
    # assertions above are what matter, and they are vacuous only when there is
    # genuinely nothing unpublished.
    assert checked >= 0


def test_every_published_image_has_both_its_files(tree):
    checked = 0
    for image in gallery.load():
        for key in ("file", "thumb"):
            path = tree / "gallery" / "images" / image[key]
            assert path.exists(), f"missing {image[key]}"
            assert path.stat().st_size > 0
            checked += 1
    assert checked >= 20


def test_each_image_gets_its_own_page_with_its_prompt(tree):
    checked = 0
    for image in gallery.load():
        page = tree / "gallery" / gallery.slug_for(image) / "index.html"
        assert page.exists(), f"no page for {image['file']}"
        html = page.read_text(encoding="utf-8")
        if image.get("prompt"):
            # The prompt is the content. A gallery that drops it is a folder.
            head = image["prompt"][:40]
            assert head.replace("&", "&amp;") in html or head in html, (
                f"{image['file']}: prompt missing from its own page")
        checked += 1
    assert checked >= 10


def test_the_grid_works_without_javascript(tree):
    """Every tile is a real link to a real page, so the no-JS path is a
    working gallery rather than an apology."""
    html = (tree / "gallery" / "index.html").read_text(encoding="utf-8")
    hrefs = re.findall(r'class="sm-tile" href="([^"]+)"', html)
    assert len(hrefs) >= 10
    checked = 0
    for href in hrefs:
        target = tree / href.strip("/") / "index.html"
        assert target.exists(), f"tile links to {href}, which does not exist"
        checked += 1
    assert checked >= 10
    assert "<noscript" in html

    # Buttons that only work with JavaScript start hidden, so a reader without
    # it never sees a dead control.
    for cls in ("sm-clear", "sm-play"):
        assert f'class="{cls}" type="button" hidden' in html, (
            f"{cls} does not start hidden")

    # EVERY FACET PILL IS A REAL LINK, not a button the script has to rescue.
    # With JavaScript off the panel is still a readable, linkable index of
    # what the collection contains.
    # THE INVARIANT IS THAT EVERY PILL IS A LINK, not that there are many.
    # The floor here was 8, which held while the preview was being used and
    # broke against docs/ -- only 15 images are published, so there are only
    # two facet values to render. A test that depends on how much has been
    # curated is a test that fails for a reason that is not a defect.
    all_pills = re.findall(r'<a class="sm-pill"[^>]*>', html)
    pill_links = re.findall(r'<a class="sm-pill"[^>]*href="([^"]+)"', html)
    assert len(pill_links) == len(all_pills), (
        f"{len(all_pills) - len(pill_links)} pills are not links")
    assert pill_links, "no facet pills at all"
    for href in pill_links:
        assert href.startswith("/gallery/#"), f"pill links off-gallery: {href}"


def test_the_only_scripts_are_the_declared_one_and_a_json_island(tree):
    html = (tree / "gallery" / "index.html").read_text(encoding="utf-8")
    scripts = re.findall(r"<script\b([^>]*)>(.*?)</script>", html, re.S)
    assert len(scripts) == 2, f"expected 2 script tags, found {len(scripts)}"
    kinds = sorted(
        "json" if 'type="application/json"' in attrs else "external"
        for attrs, _ in scripts)
    assert kinds == ["external", "json"], kinds
    for attrs, body in scripts:
        if 'type="application/json"' in attrs:
            json.loads(body)          # must be parseable, or the page is dead
        else:
            assert not body.strip(), "the declared script has an inline body"
            src = re.search(r'src="([^"]+)"', attrs).group(1)
            # `?v=<content hash>` is the cache-buster, not part of which
            # script the page declares. It exists because a JS change used to
            # reach a first-time visitor and nobody else.
            name = src.lstrip("/").split("/")[-1]
            assert "?v=" in name, f"{name} ships with no cache-buster"
            assert name.split("?")[0] in gallery.SCRIPTS


def test_the_script_is_committed_and_local(tree):
    for name in gallery.SCRIPTS:
        asset = tree / "assets" / name
        assert asset.exists(), f"{name} was not deployed"
        text = asset.read_text(encoding="utf-8")
        assert "http://" not in text and "https://" not in text, (
            f"{name} reaches off-site; scripts must be local and committed")


def test_gallery_slugs_cannot_collide_with_an_essay():
    """Images live at /gallery/<slug>/, essays at /<slug>/, so they cannot
    collide — but `gallery` itself must be reserved or an essay could shadow
    the whole section."""
    assert "gallery" in spec.RESERVED_SLUGS
    slugs = [gallery.slug_for(i) for i in gallery.load()]
    assert len(slugs) == len(set(slugs)), "two images claim one URL"


def test_no_two_images_share_a_file():
    """542 entries once pointed at 135 files.

    The collision suffix used the first 8 characters of the job UUID, which is
    IDENTICAL across the four variants of one Midjourney job -- so four
    different pictures resolved to one filename and overwrote each other.
    Every count still reconciled: the right number of entries, the right
    number of tiles, the right prompts. Only the images were wrong, and the
    only way to see it was to look at the page.
    """
    import json
    raw = json.loads(gallery.INDEX.read_text(encoding="utf-8"))["images"]
    assert len(raw) >= 15, f"only {len(raw)} entries to check"

    for key in ("file", "thumb"):
        claimed = {}
        for image in raw:
            claimed.setdefault(image[key], []).append(image["id"])
        shared = {f: ids for f, ids in claimed.items() if len(ids) > 1}
        assert not shared, (
            f"{len(shared)} {key} name(s) claimed by more than one image, e.g. "
            f"{list(shared.items())[:2]}")


def test_every_entry_has_its_thumbnail_on_disk():
    import json
    raw = json.loads(gallery.INDEX.read_text(encoding="utf-8"))["images"]
    checked, missing = 0, []
    for image in raw:
        path = gallery.IMAGES / image["thumb"]
        if not path.exists() or path.stat().st_size == 0:
            missing.append(image["thumb"])
        checked += 1
    assert checked >= 15
    assert not missing, f"{len(missing)} thumbnails missing, e.g. {missing[:3]}"


def test_a_published_image_has_its_full_size_generated():
    """Thumbnails exist for everything; full sizes are generated on publish.
    An image marked published without one would render a broken <img>."""
    import json
    raw = json.loads(gallery.INDEX.read_text(encoding="utf-8"))["images"]
    published = [i for i in raw if i.get("status") == "published"]
    assert published, "nothing published to check"
    missing = [i["file"] for i in published
               if not (gallery.IMAGES / i["file"]).exists()]
    assert not missing, (
        f"{len(missing)} published image(s) have no full-size file. "
        f"Run: python tools/gallery_ingest.py --publish-full   e.g. {missing[:3]}")


def test_a_series_page_holds_every_take(tree):
    """A prompt re-run is the artifact, so its page must show the whole run,
    not a sample of it."""
    images = gallery.load()
    runs = gallery.series_groups(images)
    if not runs:
        pytest.skip("no multi-take runs among the published images")
    checked = 0
    for key, members in runs.items():
        page = tree / "gallery" / "series" / gallery.series_slug(key) / "index.html"
        assert page.exists(), f"no series page for {key[:40]!r}"
        html = page.read_text(encoding="utf-8")
        tiles = re.findall(r'class="sm-tile"', html)
        assert len(tiles) == len(members), (
            f"{key[:40]!r}: {len(tiles)} tiles for {len(members)} takes")
        checked += 1
    assert checked >= 1


def test_series_slugs_are_unique():
    """Two prompts can slugify identically once punctuation is stripped, and a
    collision would merge two runs onto one page -- the same failure that once
    put 542 images onto 135 files."""
    images = gallery.load(include_unpublished=True)
    keys = list(gallery.series_groups(images))
    slugs = [gallery.series_slug(k) for k in keys]
    assert len(slugs) == len(set(slugs)), "two runs share a page"
    assert len(keys) >= 1


def test_an_image_cannot_shadow_the_series_path():
    """/gallery/series/ must not be reachable as an image slug."""
    assert "series" in gallery.RESERVED_IMAGE_SLUGS
    for image in gallery.load(include_unpublished=True):
        assert gallery.slug_for(image) not in gallery.RESERVED_IMAGE_SLUGS


def test_images_with_no_text_prompt_are_not_one_series():
    """43 images were generated from an image prompt alone, so their metadata
    is nothing but parameters. Grouping on prompt text put all 43 into a
    single 'untitled' run -- 43 unrelated pictures collapsed into one idea."""
    images = gallery.load(include_unpublished=True)
    textless = [i for i in images
                if not re.sub(r"--\w+(\s+\S+)?", " ", i.get("prompt") or "").strip()]
    if len(textless) < 2:
        pytest.skip("no prompt-less images to check")
    keys = {gallery.series_of(i) for i in textless}
    jobs = {i.get("job_id") for i in textless}
    # One series PER JOB, not per image: the four variants of a single grid
    # are one run and belong together. What must not happen is all of them
    # collapsing into a single "untitled" series.
    assert len(keys) == len(jobs), (
        f"{len(textless)} prompt-less images across {len(jobs)} jobs "
        f"collapsed into {len(keys)} series")
    assert len(keys) > 1, "every prompt-less image landed in one series"


def test_every_tile_carries_the_id_curation_needs(tree):
    """The archive button posts `data-id`. Without it the request carries a
    null, the server answers 404, and the X silently does nothing -- which is
    exactly what happened, twice, because the attribute was added by a string
    replacement that did not apply and reported success anyway."""
    html = (tree / "gallery" / "index.html").read_text(encoding="utf-8")
    tiles = re.findall(r'<a class="sm-tile"[^>]*>', html)
    assert tiles, "no tiles rendered"
    known = {i["id"] for i in gallery.load()}
    checked = 0
    for tag in tiles:
        m = re.search(r'data-id="([^"]+)"', tag)
        assert m, f"tile has no data-id: {tag[:110]}"
        assert m.group(1) in known, f"tile has an unknown id: {m.group(1)}"
        checked += 1
    assert checked == len(tiles) >= 10


# --------------------------------------------------------------- the themes
#
# Curation-INDEPENDENT by construction. These assert the tool's contract, not
# the corpus's quality, so they cannot fail because the author published more
# or fewer pictures -- the mistake that has already been made three times here.

INDEX_JSON = pathlib.Path(__file__).resolve().parent.parent / "content" / "gallery" / "index.json"
THEMES_AUTO = INDEX_JSON.parent / "themes-auto.json"


def _records():
    data = json.loads(INDEX_JSON.read_text(encoding="utf-8"))
    return [i for i in data["images"] if i.get("status") != "archived"]


def test_every_non_archived_image_has_a_theme():
    checked = 0
    for i in _records():
        assert i.get("theme"), f"{i['file']} has no theme"
        checked += 1
    assert checked >= 100, f"only {checked} images checked"


def test_a_theme_name_is_a_slug():
    """Catches a rename typo before it becomes a pill nobody can click."""
    names = {i["theme"] for i in _records()}
    assert names
    for name in names:
        assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name), name


def test_images_sharing_a_prompt_share_a_theme():
    """A THEME IS A PROPERTY OF THE PROMPT. The strongest invariant available
    at corpus level, and it costs nothing: two images of one prompt landing in
    different themes means something reverted to per-image assignment."""
    by_prompt = {}
    for i in _records():
        by_prompt.setdefault(gallery.series_of(i), set()).add(i["theme"])
    checked = 0
    for key, found in by_prompt.items():
        if key.startswith("job:"):
            continue  # no text prompt: each is its own series by construction
        assert len(found) == 1, f"{key[:60]!r} is in {sorted(found)}"
        checked += 1
    assert checked >= 50, f"only {checked} prompts checked"


def test_the_order_is_a_dense_permutation():
    orders = [i.get("order") for i in _records()]
    if not all(isinstance(o, int) for o in orders):
        pytest.skip("no similarity ordering computed yet")
    assert sorted(orders) == sorted(set(orders)), "two images share an order"


def test_the_similarity_sort_is_a_permutation_of_the_date_sort():
    a = gallery.load(include_unpublished=True)
    b = gallery.load(include_unpublished=True, order="date")
    assert {i["id"] for i in a} == {i["id"] for i in b}
    assert len(a) == len(b)


def test_one_prompts_takes_are_contiguous_in_similarity_order():
    """What `seriesMode` relies on: it keeps the FIRST tile of each run, so a
    run split across the grid would collapse to the wrong survivor."""
    images = gallery.load(include_unpublished=True)
    if not all(isinstance(i.get("order"), int) for i in images):
        pytest.skip("no similarity ordering computed yet")
    seen, runs = set(), 0
    last = None
    for i in images:
        key = gallery.series_of(i)
        if key != last:
            assert key not in seen, f"{key[:50]!r} is split across the grid"
            seen.add(key)
            runs += 1
            last = key
    assert runs >= 50, f"only {runs} runs checked"


def test_the_similarity_order_degrades_wholesale_not_partially():
    """A half-similar grid is worse than an unsorted one."""
    images = [dict(i) for i in _records()]
    images[len(images) // 2].pop("order", None)
    ordered = [i for i in images if isinstance(i.get("order"), int)]
    assert len(ordered) == len(images) - 1
    # The rule load() applies: `all(...)`, so one missing value drops the lot.
    assert not all(isinstance(i.get("order"), int) for i in images)


def test_the_build_reports_theme_drift_instead_of_failing():
    """Staleness is a NOTE on the build, not a red suite.

    This replaced a corpus-level purity assertion that failed the moment more
    images were archived -- correctly, but uselessly: `dazzler is named after
    ['dazzler'] but only 57% of its 7 prompts mention it` reads as a defect,
    blocks a build that is otherwise fine, and the remedy is one command. The
    gate that MAKES a name honest is unit-tested in test_gallery_themes.py;
    what belongs here is that the drift is detected and reported at all.
    """
    auto = json.loads(THEMES_AUTO.read_text(encoding="utf-8"))
    assert auto.get("fit", {}).get("keys"), (
        "themes-auto.json records no fit; drift cannot be measured")

    # No drift against the index the fit was taken from.
    assert gallery.theme_drift() is None

    # Archive enough of the fitted prompts and it must speak up.
    import tempfile, shutil as _sh
    tmp = pathlib.Path(tempfile.mkdtemp())
    try:
        idx = json.loads(INDEX_JSON.read_text(encoding="utf-8"))
        doomed = set(auto["fit"]["keys"][:gallery.DRIFT_PROMPTS + 2])
        for rec in idx["images"]:
            if gallery.series_of(rec) in doomed:
                rec["status"] = "archived"
        (tmp / "index.json").write_text(json.dumps(idx))
        real = gallery.INDEX
        gallery.INDEX = tmp / "index.json"
        try:
            msg = gallery.theme_drift()
        finally:
            gallery.INDEX = real
        assert msg and "make themes" in msg, msg
        assert "fully archived since" in msg
    finally:
        _sh.rmtree(tmp)


def test_no_renderer_module_imports_numpy_or_torch():
    """`make site` must stay hermetic. The embedding lives behind a separate
    interpreter, and this is what keeps it there."""
    import ast
    src = pathlib.Path(__file__).resolve().parent.parent / "src" / "sitegen"
    banned = {"numpy", "torch", "sentence_transformers", "sklearn"}
    checked = 0
    for path in sorted(src.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [(node.module or "").split(".")[0]]
            else:
                continue
            assert not (banned & set(names)), f"{path.name} imports {names}"
        checked += 1
    assert checked >= 5, f"only {checked} modules checked"


# ------------------------------------------------------- low-resolution work
#
# 393 images here are 256x256 early Midjourney grid quadrants, and NO LARGER
# ORIGINAL EXISTS -- verified against every file in the 2.6 GB capture. The
# rules below are about not making that look like a rendering fault.


def _fake(width, height=None, **kw):
    img = {"id": "x-1", "file": "x.webp", "thumb": "x-t.webp",
           "width": width, "height": height or width, "status": "published",
           "prompt": "a prompt"}
    img.update(kw)
    return img


def test_a_low_resolution_tile_is_capped_at_its_own_width():
    """NEVER SHOW AN IMAGE LARGER THAN IT IS.

    Driven through `_tile` directly rather than read off the built tree: only
    15 images are published and all are 1024px, so a tree-based version of
    this test never reaches the low-resolution branch at all -- it passed with
    the cap deleted, which is the curation-dependence this file's own header
    warns about.
    """
    assert "width:min(256px,100%)" in gallery._tile(_fake(256))
    assert "width:min(300px,100%)" in gallery._tile(_fake(300, 400))
    # An EXPLICIT width, not max-width: the tile must have a size before its
    # lazy image loads. `margin: 0 auto` plus max-width made every one of 568
    # tiles 0px wide and the gallery rendered empty.
    assert "max-width" not in gallery._tile(_fake(256))


def test_an_image_wider_than_a_cell_is_not_capped():
    for width in (gallery.CELL_MAX_PX, 1024, 2048):
        assert "width:min" not in gallery._tile(_fake(width)), width


def test_the_cap_is_the_native_width_not_a_constant():
    """A cap that did not track the image would be a different bug."""
    for width in (120, 256, 333):
        assert f"width:min({width}px,100%)" in gallery._tile(_fake(width))


def test_no_published_image_is_below_the_publish_floor():
    """The rule gallery_publish.py enforces, asserted against the corpus."""
    sys.path.insert(0, str(INDEX_JSON.parent.parent.parent / "tools"))
    import gallery_publish

    published = [i for i in json.loads(INDEX_JSON.read_text(encoding="utf-8"))
                 ["images"] if i.get("status") == "published"]
    assert published, "nothing is published"
    for i in published:
        assert min(i["width"], i["height"]) >= gallery_publish.MIN_PUBLISH_EDGE, (
            f"{i['file']} is {i['width']}x{i['height']}, below the floor")


def test_the_display_cap_is_sound_against_the_thumbnail_width():
    """CELL_MAX_PX < THUMB_WIDTH, or the cap caps the wrong number.

    `_tile` writes the cap from the image's ORIGINAL width, but the file the
    browser loads is the THUMBNAIL. That is only the same number while an
    image small enough to be capped is too small to have been downscaled into
    its thumbnail. Lower THUMB_WIDTH past CELL_MAX_PX and every capped tile
    would reserve more width than its thumbnail has pixels for -- the exact
    stretching the cap exists to prevent, reintroduced silently.
    """
    sys.path.insert(0, str(INDEX_JSON.parent.parent.parent / "tools"))
    import gallery_ingest

    assert gallery.CELL_MAX_PX < gallery_ingest.THUMB_WIDTH


def test_a_thumbnail_is_wide_enough_for_a_cell_on_a_2x_display():
    """The whole point of the size: a tile must not be soft on retina.

    A cell is at most CELL_MAX_PX wide and a 2x display wants twice that in
    real pixels. Sizing by the LONG edge failed this for every portrait image
    -- 720 tall left 542 wide against 596 needed -- which is why the budget is
    spent on width instead.
    """
    sys.path.insert(0, str(INDEX_JSON.parent.parent.parent / "tools"))
    import gallery_ingest

    assert gallery_ingest.THUMB_WIDTH >= gallery.CELL_MAX_PX * 2


def test_a_thumbnail_is_never_upscaled_past_its_source():
    """The `if s < 1` guard in optimise(). 393 images here are 256x256 and
    blowing them up would cost bytes to gain blur."""
    sys.path.insert(0, str(INDEX_JSON.parent.parent.parent / "tools"))
    import gallery_ingest
    from PIL import Image

    images_dir = INDEX_JSON.parent / "images"
    records = [i for i in json.loads(INDEX_JSON.read_text(encoding="utf-8"))
               ["images"] if i.get("status") != "archived"]
    checked = 0
    for rec in records:
        thumb = images_dir / rec["thumb"]
        if not thumb.exists():
            continue
        with Image.open(thumb) as im:
            long_edge = max(im.size)
        with Image.open(thumb) as im:
            tw = im.size[0]
        assert tw <= gallery_ingest.THUMB_WIDTH, (
            f"{rec['thumb']} is {tw}px wide, over THUMB_WIDTH")
        assert long_edge <= gallery_ingest.THUMB_MAX_EDGE
        # NEVER UPSCALED past the source it came from.
        assert tw <= rec["width"], (
            f"{rec['thumb']} is {tw}px wide from a {rec['width']}px source")
        checked += 1
    assert checked >= 100, f"only {checked} thumbnails checked"


def test_archiving_prunes_every_array_that_holds_tiles():
    """A LINT, and labelled as one: this repo has no JS test harness.

    `sortTiles()` restores document order from `docOrder`, so a tile removed
    only from `tiles` comes back on the next sort toggle -- detached from the
    DOM, invisible, but counted. Measured in a browser against a faked curate
    backend: archive three of 977 and the header reads "977 of 974 images".

    Asserting the splice is present is weaker than exercising it, but it is
    honest about being a guard against the fix being deleted rather than a
    proof that it works.
    """
    js = (pathlib.Path(__file__).resolve().parent.parent /
          "content" / "assets" / "gallery.js").read_text(encoding="utf-8")
    # Anchor on the POST that archives, not on ".sm-archive" -- the first
    # occurrence of that is the lightbox's click guard, and anchoring there
    # made this test fail against the correct file.
    start = js.index('status: "archived"')
    handler = js[start:start + 1200]
    assert "tiles.splice" in handler
    assert "docOrder.splice" in handler, (
        "the archive handler drops a tile from `tiles` but not from "
        "`docOrder`; the sort toggle will resurrect it")


def test_a_tile_never_depends_on_its_image_to_have_a_width():
    """WHY THE GALLERY ONCE RENDERED EMPTY.

    `.sm-tile` had `margin: 0 auto`, to centre tiles capped below the cell
    width. An auto margin on a grid item disables `justify-self: stretch`, so
    each tile was sized to fit its content -- and the content is a lazily
    loaded <img> at `width: 100%`, which depends on the tile. Circular, and it
    resolves to zero: 568 tiles, every one 0px wide, inside three grid columns
    of 298px.
    """
    css = design.stylesheet()
    rules = re.findall(r"\.sm-tile\s*\{[^}]*\}", css)
    assert rules, "no .sm-tile rule found"
    for rule in rules:
        margin = re.search(r"margin[^:]*:\s*([^;}]+)", rule)
        if margin:
            assert "auto" not in margin.group(1), (
                f"an auto margin on .sm-tile collapses every tile: {rule}")


def test_the_filters_sit_above_the_pictures_not_beside_them(tree):
    """The header IS the filter now; there is no sidebar to overlap.

    This replaced a test that asserted `.sm-gallery-layout` had exactly two
    children -- which was the right check while the page was a two-column grid,
    and became meaningless when the column went away. What still matters is the
    ORDER: controls, then what is filtered, then the random image, then the
    grid. Get that wrong and the pictures render on top of the filters, which
    is exactly what happened when the hero was added as a third column child.
    """
    html = (tree / "gallery" / "index.html").read_text(encoding="utf-8")
    for marker in ('class="sm-gallery-head"', 'id="sm-active"',
                   'id="sm-hero"', 'id="sm-grid"'):
        assert marker in html, marker
    order = [html.index('class="sm-gallery-head"'), html.index('id="sm-active"'),
             html.index('id="sm-hero"'), html.index('id="sm-grid"')]
    assert order == sorted(order), f"out of order: {order}"
    # The sidebar is gone; nothing should still be rendering one.
    assert 'class="sm-panel"' not in html
    assert "sm-gallery-layout" not in html


def test_every_facet_value_is_reachable_without_javascript(tree):
    """No caps and no <details>: the header shows all of them.

    In a 210px sidebar the values were capped at twelve a group with the rest
    folded away, and the secondary groups were folded away entirely. Across the
    full width there is room for all of it, and a reader with no JavaScript
    gets the whole index as links.
    """
    html = (tree / "gallery" / "index.html").read_text(encoding="utf-8")
    images = gallery.load()
    groups, _ = facets.panel(images)
    assert groups, "no facet groups"
    checked = 0
    for group in groups:
        for value, _count in group["values"]:
            assert f'data-value="{value}"' in html, f'{group["key"]}={value}'
            checked += 1
    # COMPLETENESS, not a floor. A floor of 20 was written first and failed at
    # 2, because only 15 images are published and they carry few facets -- the
    # curation-dependence this file's own header warns about. What is actually
    # being claimed is that the page renders EVERY value the panel computes,
    # which is true whatever has been curated.
    rendered = len(re.findall(r'data-value="', html))
    assert rendered == checked, f"panel has {checked} values, page has {rendered}"
    assert checked >= 1, "no facet values at all"
    # Secondary groups sit behind ONE <details>, which needs no JavaScript --
    # every value above is still a real link in the markup. What is gone is the
    # per-group cap that hid values inside a group with no way to see the
    # count.
    assert "sm-more-values" not in html


def test_the_gallery_is_centred_and_the_grid_can_shrink():
    """TWO WAYS THE GALLERY RAN OFF THE SIDE OF THE BROWSER.

    `main.sm-gallery-wide` caps at --sm-gallery; without auto margins a monitor
    wider than that pinned the whole gallery to the left edge with empty page
    beside it. And `minmax(230px, 1fr)` has a minimum that CANNOT shrink, so at
    a 400px container the track went to 110px while the tiles stayed 230px and
    hung over the edge -- measured before the fix.
    """
    css = design.stylesheet()
    wide = re.search(r"main\.sm-gallery-wide\s*\{[^}]*\}", css)
    assert wide and "margin-inline: auto" in wide.group(0), wide

    grid = re.search(r"\.sm-grid\s*\{.*?\}", css, re.S)
    assert grid, "no .sm-grid rule"
    cols = re.search(r"grid-template-columns:([^;]+);", grid.group(0))
    assert cols, grid.group(0)
    assert "min(" in cols.group(1), (
        f"a bare minimum cannot shrink below one tile: {cols.group(1).strip()}")
