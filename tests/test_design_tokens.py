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
    for cls in ("sm-lightbox", "sm-tile", "sm-clear", "sm-play"):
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
    assert '"\\2212 "' in css, "the open-filters minus sign is gone"


def test_focus_motion_and_scheme_are_handled():
    css = design.stylesheet()
    assert ":focus-visible {" in css, "no focus ring; keyboard readers get the browser default"
    assert "prefers-reduced-motion: reduce" in css
    assert "color-scheme: light dark" in css


def test_the_image_page_never_scales_a_picture_past_its_pixels():
    """`.sm-image-full img { width: 100% }` stretched every 512px image to
    the 688px measure. The rule must cap, never stretch."""
    import re
    css = design.stylesheet()
    m = re.search(r"\.sm-image-full img \{([^}]*)\}", css)
    assert m, ".sm-image-full img rule is gone"
    assert "max-width: 100%" in m.group(1)
    assert not re.search(r"(?<!max-)width: 100%", m.group(1)), m.group(1)
