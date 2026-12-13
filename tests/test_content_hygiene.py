"""The migrated essays carry nothing WordPress left behind.

Four essays reached the site with `wp-block-image` classes, `data-full-url`
attributes pointing at wp-content/uploads, inline `style=` on <strong>, 81
non-breaking spaces between ordinary words and paragraphs holding nothing
but one. Each pattern here is one that was found in the rendered tree; a
new essay pasted from a rich-text editor fails the same way.
"""

import pathlib
import re
import shutil
import tempfile

import pytest

from sitegen import build, spec


@pytest.fixture(scope="module")
def tree(corpus):
    root = pathlib.Path(tempfile.mkdtemp())
    build.write(build.plan(corpus), root=root)
    yield root
    shutil.rmtree(root)


RESIDUE = {
    "wp-block-image": "a WordPress block class",
    "data-full-url": "a wp-content attachment attribute",
    "data-link=": "a WordPress attachment link",
    "data-preserver-spaces": "a rich-text editor's paste marker",
    'style="color': "an inline colour from a paste",
    "\u00a0": "a non-breaking space between words",
    "<p></p>": "an empty paragraph",
}


def _essay_pages(tree, corpus):
    """Every page that came from WordPress or is written like one: the essays
    and the chapters of pieces (four essays became chapters in December 2026,
    and must not leave these checks by moving)."""
    return [(e.slug, tree / e.output_path) for e in corpus.every_page()
            if e.kind in ("essay", "piece_page")]


def test_no_essay_carries_wordpress_residue(tree, corpus):
    checked = 0
    for slug, page in _essay_pages(tree, corpus):
        html = page.read_text(encoding="utf-8")
        for pattern, what in RESIDUE.items():
            assert pattern not in html, f"{slug}: {what} ({pattern!r})"
        checked += 1
    assert checked == len(_essay_pages(tree, corpus)) >= 2


def test_heading_levels_never_skip(tree, corpus):
    """h3 under h1, h4 under h2: three essays did it, from the WordPress
    editor's habit of picking a heading by its size."""
    checked = 0
    for slug, page in _essay_pages(tree, corpus):
        html = page.read_text(encoding="utf-8")
        article = html.split("<article", 1)[1].split("</article>", 1)[0]
        # Pygments and code samples can hold a literal '#'; only real tags count.
        levels = [int(h) for h in re.findall(r"<h([1-6])\b", article)]
        assert levels and levels[0] == 1, slug
        for a, b in zip(levels, levels[1:]):
            assert b <= a + 1, f"{slug}: h{a} is followed by h{b}"
        checked += 1
    assert checked == len(_essay_pages(tree, corpus)) >= 2


def test_no_essay_is_revised_before_it_was_published(corpus):
    checked = 0
    for e in corpus.essays:
        if e.meta.get("updated"):
            assert e.meta["updated"] >= e.date, (
                f"{e.slug}: revised {e.meta['updated']} before {e.date}")
            checked += 1
    assert checked >= 1


def test_every_video_has_a_poster(tree, corpus):
    """A <video> with no poster is a black box until it is played."""
    checked = 0
    for slug, page in _essay_pages(tree, corpus):
        html = page.read_text(encoding="utf-8")
        for tag in re.findall(r"<video\b[^>]*>", html):
            m = re.search(r'poster="([^"]+)"', tag)
            assert m, f"{slug}: {tag[:80]} has no poster"
            assert (page.parent / m.group(1)).exists(), f"{slug}: poster {m.group(1)} missing"
            checked += 1
    # Koch's Snowflake was the only page with video until its six clips became
    # one looping GIF (12 December 2026). Say so rather than pass on nothing.
    if not checked:
        pytest.skip("no published essay has a <video>")


def test_the_tags_index_exists_and_links_every_tag(tree, corpus):
    html = (tree / spec.path_for("tags")).read_text(encoding="utf-8")
    tags = corpus.by_tag()
    assert tags
    for tag in tags:
        assert f'href="{spec.url_for("tag", tag=tag)}"' in html, tag
    # And a tag page's h1 agrees with its <title>.
    page = (tree / spec.path_for("tag", tag=next(iter(tags)))).read_text(encoding="utf-8")
    h1 = re.search(r"<h1[^>]*>([^<]+)</h1>", page).group(1)
    assert f"<title>{h1} — " in page
