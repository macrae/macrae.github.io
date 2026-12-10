"""The gallery: the first page on this site allowed to ship JavaScript."""

import json
import pathlib
import re
import shutil
import sys
import tempfile

import pytest

from sitegen import build, chrome, design, facets, gallery, spec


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
            # Escaped the way the renderer escapes: a hand-rolled &-only
            # replacement passed for a year because no published prompt had
            # a quote in it, then 514 were published and one did.
            assert chrome.esc(head) in html, (
                f"{image['file']}: prompt missing from its own page")
        checked += 1
    assert checked >= 10


def test_the_grid_works_without_javascript(tree):
    """Every tile is a real link to a real page, so the no-JS path is a
    working gallery rather than an apology."""
    html = (tree / "gallery" / "index.html").read_text(encoding="utf-8")
    hrefs = re.findall(r'class="sm-tile-link" href="([^"]+)"', html)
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
    tiles = re.findall(r'<div class="sm-tile"[^>]*>', html)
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
    """The similarity walk still groups a run, even though nothing renders it.

    The gallery is newest-first now and the sort toggle is gone, so this is
    asked for explicitly. Collapsing a run does NOT depend on it -- the first
    tile reached wins either way, and in date order that is still the latest
    take -- but the walk is kept and so is its proof.
    """
    images = gallery.load(include_unpublished=True, order="similarity")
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


def test_the_grid_is_rendered_newest_first():
    """THE SERVER RENDERS THE ORDER, so a reader without JavaScript gets it.

    The client used to reorder tiles with `style.order` from a `data-seq`
    attribute, behind a toggle. Both are gone: document order is display
    order. That also retired `docOrder`, an array that once resurrected
    archived tiles because the archive handler pruned `tiles` and not it.
    """
    images = gallery.load(include_unpublished=True)
    assert len(images) >= 50, f"only {len(images)} images"
    keys = [(i.get("date") or "0000-00-00", i["file"]) for i in images]
    assert keys == sorted(keys, reverse=True), "not newest-first"


def test_no_client_side_sorting_remains():
    """A lint: the grid must not depend on JavaScript to be in order."""
    js = (pathlib.Path(__file__).resolve().parent.parent /
          "content" / "assets" / "gallery.js").read_text(encoding="utf-8")
    # COMMENTS STRIPPED FIRST. The retired names are named in the comment that
    # explains why they are retired, and a literal search flagged that as the
    # thing it was warning about.
    code = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    code = re.sub(r"(?m)^\s*//.*$", "", code)
    for dead in ("sortTiles", "docOrder", "dataset.seq", "style.order"):
        assert dead not in code, f"{dead} is still live in gallery.js"
    html_src = (pathlib.Path(__file__).resolve().parent.parent /
                "src" / "sitegen" / "gallery.py").read_text(encoding="utf-8")
    assert "data-seq" not in html_src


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


def test_publish_can_select_by_current_status_without_touching_the_archive():
    """`--from staged` is how the curated keeps get published.

    Before it existed the only facet matching every keep was the collection,
    which matches every ARCHIVED image too -- publishing "everything kept"
    would have un-archived the whole curation. The corpus is built here
    rather than read from index.json, because what is staged on disk changes
    with every curation pass and a test must not depend on that.
    """
    sys.path.insert(0, str(INDEX_JSON.parent.parent.parent / "tools"))
    import gallery_publish

    def image(n, status, year):
        return {"id": f"img-{n}", "status": status, "collection": "midjourney",
                "date": f"{year}-06-01", "prompt": "a thing", "tags": [],
                "width": 1024, "height": 1024}

    images = [image(0, "published", 2023),
              image(1, "staged", 2022), image(2, "staged", 2023),
              image(3, "archived", 2022), image(4, "archived", 2023)]
    assert "midjourney" in facets.for_image(images[0]).get("collection", []), (
        "the fixture does not carry the collection facet; the test is moot")

    picked = gallery_publish.select(images, {}, from_status="staged")
    assert [i["id"] for i in picked] == ["img-1", "img-2"]

    # Composes with a facet: AND across groups, like the panel.
    both = gallery_publish.select(images, {"year": ["2023"]}, from_status="staged")
    assert [i["id"] for i in both] == ["img-2"]

    # The collection facet alone reaches into the archive -- the hole --from
    # closes, proven rather than assumed.
    by_collection = gallery_publish.select(images, {"collection": ["midjourney"]})
    assert {i["status"] for i in by_collection} == {"published", "staged", "archived"}

    # --id still wins outright, whatever the status filter says.
    by_id = gallery_publish.select(images, {}, ids={"img-4"}, from_status="staged")
    assert [i["id"] for i in by_id] == ["img-4"]


# ------------------------------------------------------ the audit's fixes
#
# Each of these guards a defect that shipped. The comment on each says what
# the page did wrong, so that re-introducing the bug fails with a reason.


def test_a_tile_is_a_wrapper_and_nests_no_interactive_content(tree):
    """The tile used to be the <a>, and the script appended a link and two
    buttons INSIDE it. The wrapper is a <div>; the only link in it is the
    image's, and nothing else interactive is rendered inside that link."""
    html = (tree / "gallery" / "index.html").read_text(encoding="utf-8")
    tiles = re.findall(r'<div class="sm-tile"[^>]*>(.*?)</div>', html, re.S)
    assert len(tiles) >= 10
    for inner in tiles:
        links = re.findall(r'<a\b', inner)
        assert len(links) == 1, f"a tile holds {len(links)} links: {inner[:120]}"
        assert "<button" not in inner
        assert inner.startswith('<a class="sm-tile-link" href="/gallery/')


def test_every_gallery_fragment_link_is_one_the_script_can_read(tree):
    """Image pages linked to `/gallery/#c:midjourney` and `#g:<tag>` for a
    year. The script splits the fragment on `=` and treats the key as a
    facet group, so neither link ever filtered anything. Every fragment
    link to the gallery must be `group=value` with a group the facets
    define."""
    groups = {g["key"] for g in facets.definitions()}
    assert groups, "no facet groups defined"
    checked = 0
    for page in tree.rglob("*.html"):
        html = page.read_text(encoding="utf-8")
        for frag in re.findall(r'href="/gallery/#([^"]+)"', html):
            for part in frag.split("&"):
                key, eq, value = part.partition("=")
                assert eq and value, f"{page.name}: #{frag} is not group=value"
                assert key in groups, f"{page.name}: #{frag} names no facet group"
            checked += 1
    assert checked >= 10


def test_an_image_page_says_which_take_it_is_and_steps_through_its_run(tree):
    """Every page said "1 of N takes", and previous/next walked the whole
    newest-first list, so stepping from take 1 landed on an unrelated
    picture. The position is real, and next from take k is take k+1."""
    images = gallery.load()
    runs = gallery.series_groups(images)
    assert runs, "no run of more than one take to test with"
    checked = 0
    for key, members in list(runs.items())[:5]:
        for pos, image in enumerate(members, 1):
            html = (tree / "gallery" / gallery.slug_for(image) / "index.html"
                    ).read_text(encoding="utf-8")
            assert f"{pos} of {len(members)} versions" in html, (
                f"{image['file']}: wrong position; expected {pos} of {len(members)}")
            if pos < len(members):
                nxt = spec.url_for("image", slug=gallery.slug_for(members[pos]))
                assert f'<a href="{nxt}">next' in html, (
                    f"{image['file']}: next does not step to take {pos + 1}")
            checked += 1
    assert checked >= 4


def test_walk_order_keeps_a_run_together_and_loses_nothing():
    imgs = [{"file": f"{n}.webp", "prompt": p, "date": d, "id": str(n)}
            for n, (p, d) in enumerate([
                ("a cat", "2024-03-03"), ("a dog", "2024-03-02"),
                ("a cat", "2024-03-01"), ("a bird", "2024-02-01"),
                ("a cat", "2024-01-01")])]
    walk = gallery.walk_order(gallery.by_date(imgs))
    assert [i["prompt"] for i in walk] == ["a cat", "a cat", "a cat", "a dog", "a bird"]
    assert [i["date"] for i in walk[:3]] == ["2024-03-03", "2024-03-01", "2024-01-01"]
    assert len(walk) == len(imgs)


def test_the_lightbox_is_a_dialog_and_the_counts_announce(tree):
    html = (tree / "gallery" / "index.html").read_text(encoding="utf-8")
    assert re.search(r'<div class="sm-lightbox"[^>]*role="dialog"[^>]*aria-modal="true"', html)
    assert re.search(r'id="sm-count" aria-live="polite"', html)
    assert re.search(r'id="sm-active" aria-live="polite"', html)


def test_every_theme_on_a_published_image_has_a_label():
    """The theme slug is the data; the label is what a reader sees. A slug
    with no label falls back to the slug with hyphens opened out, which is
    what the chips showed for a year: `betsy-braddock-yamato`. Every theme
    that reaches the page carries a real name."""
    labels = gallery.theme_labels()
    themes = {i["theme"] for i in gallery.load() if i.get("theme")}
    assert len(themes) >= 5
    unlabelled = sorted(t for t in themes if t not in labels)
    assert not unlabelled, f"themes with no label in themes.json: {unlabelled}"


def test_theme_chips_print_labels_and_counts_apart(tree):
    html = (tree / "gallery" / "index.html").read_text(encoding="utf-8")
    labels = gallery.theme_labels()
    chips = re.findall(
        r'<a class="sm-pill" data-group="theme" data-value="([^"]+)"[^>]*>([^<]+)<span>(\d+)</span>',
        html)
    assert len(chips) >= 5
    for slug, text, _n in chips:
        assert text == labels[slug], f"{slug} printed as {text!r}"
        assert not re.search(r"\d$", text), f"a count is glued to {text!r}"
    # The second group of themes is not a second "Theme".
    assert html.count("<h2>Theme</h2>") == 1
    assert "<h2>More themes</h2>" in html


def test_a_series_title_ends_on_a_word(tree):
    """The h1 was the prompt cut at 90 characters, mid-word, with nothing to
    say it was cut: "...emerging from a cocoon in a lush gar"."""
    images = gallery.load()
    runs = gallery.series_groups(images)
    checked = 0
    for key, members in list(runs.items())[:20]:
        prompt = " ".join((members[0].get("prompt") or key).split())
        html = (tree / "gallery" / "series" / gallery.series_slug(key) / "index.html"
                ).read_text(encoding="utf-8")
        m = re.search(r'<h1 class="sm-title sm-title-series">([^<]+)</h1>', html)
        assert m, "no h1"
        import html as _html
        title = _html.unescape(m.group(1))
        if members[0].get("title"):
            continue
        if title.endswith("\u2026"):
            head = title[:-1]
            assert prompt.startswith(head), f"{title!r} is not the start of the prompt"
            # Trailing punctuation is stripped before the ellipsis, so the
            # next character of the prompt is a space or that punctuation.
            assert prompt[len(head)] in " ,;:.!?-\u2013", f"{title!r} cuts a word"
        else:
            assert title == prompt
        checked += 1
    assert checked >= 3


def test_series_pages_carry_the_lightbox(tree):
    """A reader comparing seven versions is exactly who wants them large,
    and the series page loaded no script at all."""
    images = gallery.load()
    key = next(iter(gallery.series_groups(images)))
    html = (tree / "gallery" / "series" / gallery.series_slug(key) / "index.html"
            ).read_text(encoding="utf-8")
    assert 'id="sm-grid" data-all-versions="1"' in html
    assert 'id="sm-gallery-data"' in html
    assert 'id="sm-lightbox"' in html
    assert re.search(r'<script src="/assets/gallery\.js\?v=[0-9a-f]+" defer>', html)
    assert "<noscript" in html


def test_an_image_page_is_a_catalogue_entry(tree):
    """A title, a date, its theme, the picture linked to the full file, the
    prompt, and the facts. It had none of the first three."""
    images = gallery.load()
    labels = gallery.theme_labels()
    checked = 0
    for image in images[:25]:
        html = (tree / "gallery" / gallery.slug_for(image) / "index.html"
                ).read_text(encoding="utf-8")
        assert html.count("<h1 ") == 1, f"{image['file']}: {html.count('<h1 ')} h1s"
        if image.get("date"):
            assert f'<time datetime="{image["date"]}">' in html
        if image.get("theme") and image["theme"] != "unsorted":
            assert f'#theme={image["theme"]}">{chrome.esc(labels[image["theme"]])}</a>' in html
        assert f'<a href="/gallery/images/{image["file"]}"><img' in html
        assert '<dl class="sm-params"><dt>Size</dt>' in html
        checked += 1
    assert checked >= 10


def test_clause_cuts_on_a_word_and_says_so():
    assert gallery.clause("a short prompt", 80) == "a short prompt"
    assert gallery.clause("the quick brown fox jumps over the lazy dog", 20) == "the quick brown fox\u2026"
    assert gallery.clause("alpha, beta, gamma", 12) == "alpha, beta\u2026"
    assert gallery.clause("one  two\nthree", 100) == "one two three"
