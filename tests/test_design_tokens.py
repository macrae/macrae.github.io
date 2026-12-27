"""The fork is enforceable, not documentary."""

import re

from sitegen import design


def test_every_token_is_sm_namespaced():
    """The sibling repo carries two token sets with a comment insisting one is
    'a port, not a fork'. That comment is a scar from syncing them by hand
    twice. Across two repositories not even grep reaches both copies, so the
    namespace is what makes the decision hold."""
    css = design.stylesheet()
    tokens = set(re.findall(r"(--[a-z0-9-]+)", css))
    stray = sorted(t for t in tokens if not t.startswith("--sm-"))
    assert not stray, f"tokens not namespaced --sm-: {stray}"


def test_every_token_used_is_defined_and_every_token_defined_is_used():
    css = design.stylesheet()
    used = set(re.findall(r"var\((--sm-[a-z0-9-]+)", css))
    defined = set(re.findall(r"^\s*(--sm-[a-z0-9-]+)\s*:", css, re.M))
    assert not (used - defined), f"used but never defined: {sorted(used - defined)}"
    assert not (defined - used), f"defined but never used: {sorted(defined - used)}"
    assert len(used) >= 10


def test_colour_values_are_well_formed():
    """#16151338 is an 8-digit hex, which makes a background 22% transparent.
    That shipped once and was invisible until a dark-mode page looked wrong."""
    css = design.stylesheet()
    checked = 0
    for m in re.finditer(r"(--sm-[a-z0-9-]+)\s*:\s*(#[0-9a-fA-F]+)\s*;", css):
        name, value = m.groups()
        assert len(value) in (4, 7, 9), f"{name}: {value} is not a valid hex colour"
        if len(value) == 9:
            raise AssertionError(
                f"{name}: {value} carries an alpha channel. If translucency is "
                "intended, say so explicitly rather than hiding it in a hex.")
        checked += 1
    assert checked >= 8


def test_the_version_changes_when_the_stylesheet_does(monkeypatch):
    before = design.stylesheet_version()
    monkeypatch.setattr(design, "_CODE", design._CODE + "\n.sm-extra{color:red}\n")
    assert design.stylesheet_version() != before


def test_print_rules_exist_and_force_ink_on_white():
    """A dark page that prints as heavy grey is worse at the one job it has."""
    css = design.stylesheet()
    assert "@page" in css, "no real @page rule — this is print-register design"
    assert "@media print" in css
    printed = css[css.index("@media print"):]
    assert "--sm-paper: #fff" in printed or "--sm-paper:#fff" in printed


def test_the_hidden_attribute_actually_hides():
    """`hidden` works only because the BROWSER's stylesheet says
    [hidden]{display:none}. Any author rule setting display on the same
    element beats it, because author origin outranks user-agent origin.

    That is not hypothetical here: .sm-lightbox { display: flex } left a
    fixed, full-screen, 94%-opaque overlay permanently on top of the gallery,
    .sm-tile { display: block } made filtering do nothing visible, and
    .sm-controls { display: flex } showed the controls to readers with no
    JavaScript. One missing line, three broken features, all of which looked
    like JavaScript bugs."""
    import re
    css = design.stylesheet()
    rule = re.search(r"\[hidden\]\s*\{[^}]*display:\s*none\s*!important", css)
    assert rule, "no [hidden] { display: none !important } rule in the stylesheet"

    # And every class the renderers ship with a `hidden` attribute must be
    # covered by it rather than relying on having no display rule of its own.
    for cls in ("sm-lightbox", "sm-tile", "sm-viewer-more",):
        assert f".{cls}" in css, f"{cls} vanished; update this test"


def test_the_stylesheet_carries_no_control_bytes():
    """`"\\2212 "` was written inside a plain Python string, where \\221 is an
    OCTAL escape, so the open-filters marker shipped as a C1 control
    character followed by a literal "2". Every CSS escape in design.py needs
    a doubled backslash, and this reads the output rather than trusting it."""
    import re
    css = design.stylesheet()
    bad = [hex(ord(c)) for c in css if "\x80" <= c <= "\x9f"]
    assert not bad, f"control bytes in site.css: {bad}"


def test_focus_motion_and_scheme_are_handled():
    css = design.stylesheet()
    assert ":focus-visible {" in css, "no focus ring; keyboard readers get the browser default"
    assert "prefers-reduced-motion: reduce" in css
    assert "color-scheme: light dark" in css


def _luminance(colour):
    h = colour.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    parts = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast(a, b):
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_every_text_colour_holds_aa_contrast_on_both_grounds():
    """--sm-ink-faint was 3.4:1 on the paper (4.1:1 in the dark scheme) and it
    carries datelines, captions and the footer. WCAG AA is 4.5:1 for text."""
    light, dark = design._TOKENS.split("@media (prefers-color-scheme: dark)")
    checked = 0
    for name, block in (("light", light), ("dark", dark)):
        tokens = dict(re.findall(r"^\s*(--sm-[a-z-]+):\s*(#[0-9a-fA-F]{3,6});", block, re.M))
        for ink in ("--sm-ink", "--sm-ink-soft", "--sm-ink-faint", "--sm-accent",
                    "--sm-accent-soft", "--sm-depart"):
            for ground in ("--sm-paper", "--sm-paper-sunk"):
                ratio = _contrast(tokens[ink], tokens[ground])
                assert ratio >= 4.5, f"{name}: {ink} on {ground} is {ratio:.2f}:1"
                checked += 1
    assert checked == 24


def test_every_class_in_the_stylesheet_is_used_somewhere():
    """Rules outlive what they styled: the gallery left, and its hand-off card
    and "all work" link stayed in the stylesheet for weeks. A class must be
    written by the renderer, by a script, or in the content (staged pages
    included). Prove it by adding a rule for a class nothing writes."""
    import pathlib
    from sitegen import build, content, render
    root = pathlib.Path(__file__).resolve().parent.parent
    css = re.sub(r"/\*.*?\*/", "", design.stylesheet(), flags=re.S)
    classes = set(re.findall(r"\.(sm-[a-z0-9-]+)", css))
    assert len(classes) > 100

    corpus = content.load(include_unpublished=True)
    site = build.plan(corpus, include_unpublished=True)
    hay = [v.decode("utf-8", "ignore") if isinstance(v, bytes) else v
           for k, v in site.items() if str(k).endswith((".html", ".js"))]
    hay += [p.read_text(encoding="utf-8") for p in (root / "src" / "sitegen").glob("*.py")
            if p.name != "design.py"]
    hay += [p.read_text(encoding="utf-8") for p in (root / "tools").glob("*.py")]
    hay = "\n".join(hay)
    # Written by a format string, so the whole name appears nowhere.
    built = {f"sm-piece-{layout}" for layout in render.PIECE_LAYOUTS}
    # The fourth series colour: the palette is c1..c4 whether or not a chart
    # has four series today.
    palette = {"sm-d-c4"}
    unused = sorted(c for c in classes - built - palette
                    if not re.search(rf"(?<![a-z0-9-]){re.escape(c)}(?![a-z0-9-])", hay))
    assert not unused, f"styled and never written: {unused}"
