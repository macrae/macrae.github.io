"""THE PUBLIC GALLERY: one picture at random, and nothing else.

A visitor is shown a single image with its prompt and can ask for another.
They are never shown the collection, cannot search it, and cannot choose where
they go. Every test here holds one of those three, against the release plan --
the bytes that are deployed. The grid in test_gallery.py is the preview build,
which is how the archive is curated and is never published.
"""

import json
import pathlib
import random
import re

import pytest

from sitegen import build, chrome, content, gallery, sitemap, spec

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORKER = (ROOT / "worker" / "src" / "index.js").read_text(encoding="utf-8")
PRIVATE = spec.GALLERY_PRIVATE.lstrip("/")          # "gallery/_one/"
OPEN = spec.GALLERY_OPEN.lstrip("/")                # "gallery/images/"
PICTURE = re.compile(r'/gallery/images/[^"\'\s)<>]+')


def _ones(site):
    return {p: b.decode("utf-8") for p, b in site.items()
            if p.startswith(PRIVATE) and p.endswith(".html")}


# ------------------------------------------------------------ what is written

def test_there_is_one_page_per_published_image_numbered_densely(site):
    """The Worker picks an integer below the count and reads that page. A gap
    in the numbering is a visit that gets the fallback instead of a picture;
    a count that is too high is the same thing more often."""
    published = gallery.load()
    assert published, "nothing published to test with"
    pages = _ones(site)
    assert sorted(pages) == sorted(
        spec.path_for("one", n=n) for n in range(len(published)))
    assert json.loads(site[spec.path_for("one_count")]) == {"n": len(published)}


def test_every_published_image_is_shown_by_exactly_one_page(site):
    """Nothing published is unreachable and nothing is twice as likely."""
    shown = []
    for html in _ones(site).values():
        found = PICTURE.findall(html)
        assert len(found) == 1, f"a page shows {len(found)} pictures"
        shown.append(found[0].rsplit("/", 1)[1])
    assert sorted(shown) == sorted(gallery._best_file(i) for i in gallery.load())


def test_nothing_under_the_gallery_but_the_pages_and_their_pictures(site):
    """No grid, no per-image page, no series page, no thumbnail, no index of
    any kind. The picture files shipped are exactly the ones the pages show."""
    under = [p for p in site if p.startswith("gallery/")]
    stray = [p for p in under
             if p != "gallery/index.html" and not p.startswith((PRIVATE, OPEN))]
    assert stray == []
    files = {p[len(OPEN):] for p in under if p.startswith(OPEN)}
    assert files == {gallery._best_file(i) for i in gallery.load()}, (
        "a picture file is shipped that no page shows, or the reverse")


def test_an_unpublished_image_is_not_on_the_server(site):
    """A staged or archived image must not be sitting there for anyone who
    guesses its filename."""
    raw = json.loads(gallery.INDEX.read_text(encoding="utf-8"))["images"]
    kept = {gallery._best_file(i) for i in gallery.load()}
    text = "".join(_ones(site).values())
    checked = 0
    for image in raw:
        if image.get("status") == "published":
            continue
        for key in ("file", "thumb"):
            if image[key] in kept:          # two records can share a file
                continue
            assert OPEN + image[key] not in site, f"{image[key]} was shipped"
            assert "/" + image[key] + '"' not in text, f"{image[key]} is shown"
        checked += 1
    assert checked == sum(1 for i in raw if i.get("status") != "published")


# ------------------------------------------------- never the whole collection

def test_no_public_page_shows_more_than_one_gallery_picture(site):
    """THE RULE. Two pictures side by side is where a grid starts. This reads
    every page of the deployed site, not only the gallery's."""
    checked = 0
    for path, blob in site.items():
        if not path.endswith(".html"):
            continue
        found = set(PICTURE.findall(blob.decode("utf-8")))
        assert len(found) <= 1, f"{path} shows {len(found)} gallery pictures"
        checked += 1
    assert checked == sum(1 for p in site if p.endswith(".html")) > len(gallery.load())


def test_the_collection_is_not_shipped_as_data_or_script(site):
    """A JSON island, the grid's script or the sitemap would each hand over
    the list the page is built to withhold."""
    for path, html in {**_ones(site), "gallery/index.html":
                       site["gallery/index.html"].decode("utf-8")}.items():
        assert "<script" not in html, f"{path} carries a script"
    for name in gallery.SCRIPTS:
        assert f"assets/{name}" not in site, f"{name} is deployed"
    assert spec.url_for("gallery") in sitemap.render_sitemap(content.load())
    assert spec.GALLERY_PRIVATE not in site["sitemap.xml"].decode("utf-8")
    assert "/gallery/images/" not in site["sitemap.xml"].decode("utf-8")


def test_a_page_says_nothing_of_how_many_there_are_or_which_it_is(site):
    """No count, no position, no number that could be walked. The page for
    image n must not contain n's address, and no page names the total."""
    total = str(len(gallery.load()))
    checked = 0
    for path, html in _ones(site).items():
        main = html.split("<main")[1].split("</main>")[0]
        assert spec.GALLERY_PRIVATE not in html, f"{path} names a numbered page"
        words = re.sub(r"<[^>]+>", " ", main.split("<details")[0])
        assert total not in words, f"{path} gives the size of the collection"
        checked += 1
    assert checked == len(gallery.load())


# ------------------------------------------------------ never a way to steer

def test_the_only_way_on_is_another_and_it_goes_to_the_gallery(site):
    """Every link inside the page body goes to /gallery/. The tags are words,
    the picture is not a link, there is no previous and no next."""
    top = spec.url_for("gallery")
    checked = 0
    for path, html in _ones(site).items():
        main = html.split("<main")[1].split("</main>")[0]
        hrefs = re.findall(r'<a [^>]*href="([^"]+)"', main)
        assert hrefs == [top], f"{path}: links {hrefs}"
        assert "Another" in main
        assert f'<link rel="canonical" href="{spec.absolute(top)}">' in html, path
        checked += 1
    assert checked == len(gallery.load())


def test_the_head_does_not_name_the_picture(site):
    """A share image or a description would give every picture an address in
    whatever unfurls the link."""
    checked = 0
    for path, html in _ones(site).items():
        head = html.split("</head>")[0]
        assert "/gallery/images/" not in head, f"{path}: the picture is in the head"
        checked += 1
    assert checked == len(gallery.load())


# ---------------------------------------------------------------- the picture

def test_a_page_is_the_picture_its_prompt_its_tags_and_its_mark():
    labels = gallery.theme_labels()
    checked = 0
    for image in gallery.load():
        html = gallery.render_one(image, labels)
        main = html.split("<main")[1].split("</main>")[0]
        assert main.count("<img ") == 1 and main.count("<h1") == 1
        tag = main.split("<img ")[1].split(">")[0]
        assert f'width="{image["width"]}" height="{image["height"]}"' in tag
        assert "loading=" not in tag, "the only picture on the page is lazy"
        assert 'alt="' in tag and 'alt=""' not in tag
        assert chrome.esc(image["prompt"]) in main, image["id"]
        for word in gallery.one_tags(image, labels):
            assert f"<li>{chrome.esc(word)}</li>" in main
        assert main.index("<img ") < main.index('class="sm-one-again"') \
            < main.index('class="sm-one-prompt"')
        assert f">{spec.GALLERY_NAME}</h1>" in main
        checked += 1
    assert checked == len(gallery.load()) >= 1


@pytest.mark.needs_marks
def test_the_prompt_is_closed_until_the_visitor_opens_it():
    """A HERO SHOT. The page is the picture; the words that made it are for
    whoever asks. The prompt and the tags are inside a <details> that is not
    open, nothing of either is outside it, and no script is involved. The mark
    is NOT hidden: how a thing was made is said with it, not on request."""
    labels = gallery.theme_labels()
    checked = 0
    for image in gallery.load():
        main = gallery.render_one(image, labels).split("<main")[1].split("</main>")[0]
        assert main.count("<details") == 1
        tag = main.split("<details")[1].split(">")[0]
        assert "open" not in tag, "the prompt is shown without being asked for"
        before, rest = main.split("<details", 1)
        inside, after = rest.split("</details>", 1)
        assert "<summary>" in inside and "Show the prompt" in inside
        for cls in ("sm-one-prompt", "sm-one-tags"):
            assert cls not in before + after, f"{cls} is outside the reveal"
        shown = re.sub(r"<[^>]+>", " ", before + after)
        assert chrome.esc(image["prompt"]) not in shown, image["id"]
        assert 'data-mark="ai-generated"' in before, "the mark is hidden too"
        checked += 1
    assert checked == len(gallery.load()) >= 1
    bare = dict(gallery.load()[0], prompt="", theme="unsorted", tags=[])
    if not gallery.one_tags(bare, labels):
        assert "<details" not in gallery.render_one(bare, labels), "an empty reveal"


@pytest.mark.needs_marks
def test_his_words_appear_with_their_own_mark_or_not_at_all(released, site):
    """content/fragments/musings.md is optional. Absent: no words, no heading,
    no placeholder. Present: under every picture, with a mark of its own,
    because it sits beside a picture marked AI-generated."""
    import dataclasses
    from sitegen import render
    none = dataclasses.replace(released, fragments={
        k: v for k, v in released.fragments.items() if k != spec.GALLERY_FRAGMENT})
    assert render.musings(none) == ""
    empty = dataclasses.replace(none, fragments={
        **none.fragments, spec.GALLERY_FRAGMENT: content.Fragment(meta={"mark": "no-ai"}, body=" \n")})
    assert render.musings(empty) == ""

    said = dataclasses.replace(none, fragments={
        **none.fragments, spec.GALLERY_FRAGMENT: content.Fragment(
            meta={"mark": "no-ai", "disclosure": []}, body="I like old paperbacks.")})
    block = render.musings(said)
    assert "I like old paperbacks." in block and 'data-mark="no-ai"' in block
    image = gallery.load()[0]
    page = gallery.render_one(image, None, block)
    main = page.split("<main")[1].split("</main>")[0]
    assert main.index("</details>") < main.index("I like old paperbacks.")
    assert main.count("data-mark=") == 2, "the picture's mark and the words' mark"

    unmarked = dataclasses.replace(none, fragments={
        **none.fragments, spec.GALLERY_FRAGMENT: content.Fragment(meta={}, body="Words.")})
    with pytest.raises(content.ContentError, match="needs `mark:`"):
        render.musings(unmarked)

    # And the deployed pages carry exactly what the corpus holds.
    expected = render.musings(released)
    checked = 0
    for html in _ones(site).values():
        assert ("sm-one-musing" in html) == bool(expected)
        checked += 1
    assert checked == len(gallery.load())


def test_the_public_page_is_not_called_a_gallery(site):
    html = site["gallery/index.html"].decode("utf-8")
    assert f"<title>{spec.GALLERY_NAME}" in html
    main = html.split("<main")[1].split("</main>")[0]
    assert "Gallery" not in re.sub(r"<[^>]+>", " ", main)
    assert ">Gallery<" not in site["work/index.html"].decode("utf-8")
    assert ">Gallery<" not in site["404.html"].decode("utf-8")
    assert ">Gallery<" not in site["index.html"].decode("utf-8")


def test_tags_are_the_theme_then_the_chosen_groups_without_repeats():
    image = {"id": "x", "theme": "game-boy", "tags": ["gameboy", "Brands"],
             "prompt": "", "width": 10, "height": 10, "collection": "midjourney"}
    words = gallery.one_tags(image, {"game-boy": "Game Boy"})
    assert words[0] == "Game Boy"
    assert "gameboy" in words and "Brands" in words
    assert len({w.lower() for w in words}) == len(words)
    # What a grid is filtered by is not what a picture is described by.
    assert not {"midjourney", "square", "2023"} & {w.lower() for w in words}
    assert gallery.one_tags(dict(image, theme="unsorted", tags=[]), {}) == []


def test_the_numbering_and_the_fixed_picture_do_not_depend_on_arrival_order():
    """`make site` must write the same bytes whatever order the index is in."""
    images = gallery.load()
    shuffled = images[:]
    random.Random(7).shuffle(shuffled)
    assert shuffled != images
    assert gallery.one_order(shuffled) == gallery.one_order(images)
    assert gallery.fixed_pick(shuffled) is gallery.fixed_pick(images)
    assert gallery.fixed_pick([]) is None


def test_the_static_page_is_one_of_the_pages(site):
    """What the mirror shows, and what the Worker falls back to: a real page
    for a real picture, the same on every build."""
    static = site["gallery/index.html"].decode("utf-8")
    assert static in _ones(site).values()
    assert static == gallery.render_one(gallery.fixed_pick(gallery.load()),
                                        gallery.theme_labels())


# ------------------------------------------------------------------ the gates

def test_the_build_refuses_any_other_page_under_the_gallery():
    ok = {"gallery/index.html": b"", spec.path_for("one", n=0): b"",
          OPEN + "a.webp": b"", "index.html": b""}
    build.refuse_shadowed(ok)
    for stray in ("gallery/some-picture/index.html", "gallery/series/x/index.html",
                  "gallery/all.json"):
        with pytest.raises(content.ContentError, match="one picture"):
            build.refuse_shadowed({**ok, stray: b""})
        build.refuse_shadowed({**ok, stray: b""}, preview=True)   # the grid


def test_the_worker_holds_the_same_addresses_as_the_registry():
    """The Worker serves pictures from one prefix and reads pages from the
    other. A copy that drifted would redirect the pictures or publish the
    numbered pages."""
    assert f'const GALLERY = "{spec.url_for("gallery")}";' in WORKER
    assert f'const GALLERY_OPEN = "{spec.GALLERY_OPEN}";' in WORKER
    assert f'const GALLERY_PRIVATE = "{spec.GALLERY_PRIVATE}";' in WORKER
    assert spec.path_for("one", n=3) == PRIVATE + "3.html"
    assert "${GALLERY_PRIVATE}${pick(galleryCount)}.html" in WORKER
    assert spec.path_for("one_count") == PRIVATE + "count.json"
    assert 'GALLERY_PRIVATE + "count.json"' in WORKER


def test_the_worker_never_lets_a_picture_be_kept_or_addressed():
    assert '"Cache-Control", "no-store"' in WORKER
    # Everything under /gallery/ that is not a picture file goes back to it.
    assert ("path.startsWith(GALLERY) && !path.startsWith(GALLERY_OPEN)" in WORKER)
    gate = WORKER.index("path.startsWith(GALLERY) && !path.startsWith(GALLERY_OPEN)")
    assert gate < WORKER.index("return serveAsset(request, env, path);")
