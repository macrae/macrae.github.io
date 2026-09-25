"""Prove the validator by re-introducing each bug it exists for.

A validator nobody has seen fail is a validator nobody knows works. The other
half matters just as much: a clean tree must produce ZERO errors, or the check
fires on correct data and is worse than nothing.
"""

import pathlib
import shutil
import tempfile

import pytest

from sitegen import build, validate


@pytest.fixture
def tree(corpus):
    root = pathlib.Path(tempfile.mkdtemp())
    build.write(build.plan(corpus), root=root)
    yield root
    shutil.rmtree(root)


def run(root, corpus):
    report = validate.Report()
    validate.check_tree(root, corpus, report)
    return report


def test_a_clean_tree_produces_zero_errors(tree, corpus):
    report = run(tree, corpus)
    assert report.errors == [], f"fires on correct data: {report.errors[:3]}"


def _inject(tree, fragment):
    page = tree / "index.html"
    page.write_text(page.read_text(encoding="utf-8").replace("</body>", fragment + "</body>"),
                    encoding="utf-8")


@pytest.mark.parametrize("fragment,expect", [
    ('<script src="evil.js"></script><noscript>x</noscript>', "undeclared script"),
    ('<script>alert(1)</script><noscript>x</noscript>',       "inline <script> body"),
    ('<script src="https://cdn.example.com/x.js"></script><noscript>x</noscript>',
     "remote script"),
    ('<div onclick="go()">x</div>',                            "inline event handler"),
    ('<a href="javascript:void(0)">x</a>',                     "javascript: URL"),
    ('<img src="nope.png">',                                   "has no alt"),
    ('<a href="/does-not-exist/">x</a>',                       "broken link"),
    ('<a href="#nowhere">x</a>',                               "no matching id"),
])
def test_each_injected_fault_is_caught(tree, corpus, fragment, expect):
    _inject(tree, fragment)
    report = run(tree, corpus)
    assert any(expect in e for e in report.errors), (
        f"{expect!r} not caught; got {report.errors}")


def test_a_script_with_no_noscript_is_caught(tree, corpus):
    _inject(tree, '<script src="x.js"></script>')
    assert any("no <noscript>" in e for e in run(tree, corpus).errors)


def test_a_cname_before_cutover_is_caught(tree, corpus):
    """A CNAME file IS what tells GitHub the custom domain is live, and from
    that moment macrae.github.io redirects to seanmacrae.com -- which still
    serves WordPress. Shipping it early takes the preview down."""
    from sitegen import spec
    assert not spec.CUSTOM_DOMAIN_LIVE, "cutover has happened; update this test"
    (tree / "CNAME").write_text("seanmacrae.com\n")
    assert any("still serves WordPress" in e for e in run(tree, corpus).errors)


def test_a_wrong_cname_is_caught_after_cutover(tree, corpus, monkeypatch):
    from sitegen import spec, validate
    monkeypatch.setattr(spec, "CUSTOM_DOMAIN_LIVE", True)
    (tree / "CNAME").write_text("example.com\n")
    report = validate.Report()
    validate.check_tree(tree, corpus, report)
    assert any("expected" in e for e in report.errors)


def test_a_missing_nojekyll_is_caught(tree, corpus):
    (tree / ".nojekyll").unlink()
    assert any("Jekyll" in e for e in run(tree, corpus).errors)


def test_a_hand_edited_stylesheet_is_caught(tree, corpus):
    css = tree / "site.css"
    css.write_text(css.read_text(encoding="utf-8") + "\n.hand{color:red}\n",
                   encoding="utf-8")
    assert any("hand-edited" in e for e in run(tree, corpus).errors)


def test_there_is_no_link_allowlist_at_all():
    """EXTERNAL_REPO_PATHS let `/mana-map/` through the link checker unchecked,
    because the deploy assembled that repo in at that path. Mana Map moved to
    its own origin, so the hole is closed and EVERY root-relative link is
    checked. Re-adding an allowlist is how a broken internal link becomes
    invisible again."""
    assert not hasattr(validate, "EXTERNAL_REPO_PATHS")


def test_an_oversized_asset_is_an_error(tree, corpus):
    """Cloudflare REJECTS a deploy carrying any asset at or over 25 MiB. This
    check was carried by tools/assemble.py, which is deleted; without it here,
    nothing in the repo would notice until wrangler refused the whole site.

    A publishing run is the realistic way in — the gallery holds ~560 kept
    images and every published one becomes an asset."""
    fat = tree / "assets" / "huge.webp"
    fat.parent.mkdir(parents=True, exist_ok=True)
    fat.write_bytes(b"\0" * (validate.ASSET_MAX_BYTES + 1))
    errors = run(tree, corpus).errors
    assert any("per-asset cap" in e for e in errors), errors

    fat.write_bytes(b"\0" * (validate.ASSET_MAX_BYTES - 1))
    assert not any("per-asset cap" in e for e in run(tree, corpus).errors)
