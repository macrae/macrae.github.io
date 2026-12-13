"""Front matter: a closed vocabulary, parsed by hand.

NOT PyYAML, and the reason is determinism. YAML coerces `no` to False, coerces
`2019-03-04` to a datetime.date, treats `1.10` as a float that round-trips as
`1.1`, and has changed those semantics between releases. This build's entire
claim is that the same content produces the same bytes, so the content layer is
the last place to accept a parser that decides what a string means.

Everything here stays `str` until the SCHEMA says otherwise, and an unknown key
is a build ERROR rather than a warning. A closed vocabulary is what lets the
validator build its script allowlist from the corpus instead of from a second
hand-maintained list that can drift.

Supported grammar, deliberately small:

    key: scalar                 # quotes optional, stripped if present
    key: [a, b, c]              # flow sequence
    key:                        # block sequence of scalars
      - a
      - b
    scripts:                    # block sequence of flat maps
      - src: js/chart.js
        defer: true
"""

import re
from pathlib import Path

from . import spec

FENCE = "---"

# name -> (kind, required_when)
#   kind: "str" | "date" | "list" | "bool" | "maps"
#   required_when: "always" | "published" | None
SCHEMA = {
    # identity — a file without these cannot be placed at all
    "title":   ("str",  "always"),
    "slug":    ("str",  "always"),
    "date":    ("date", "always"),
    "status":  ("str",  "always"),

    # curation — REQUIRED ONLY TO PUBLISH. A staged post is raw material
    # straight off WordPress and has not been through curation yet; requiring a
    # category on it would mean inventing one at import time, which is exactly
    # the guess this migration refuses to make. Requiring it to PUBLISH means
    # you cannot ship a post without having chosen.
    "summary":  ("str",  "published"),
    "category": ("str",  "published"),
    "tags":     ("list", "published"),

    # REQUIRED TO PUBLISH, AND ON EVERY AUTHORED KIND -- unlike category and
    # tags, which index writing only. An empty list is a real answer and the
    # strongest claim the site makes; absence is not an answer at all.
    "disclosure": ("list", "published"),
    # THE PROVENANCE MARK, one of spec.MARKS. Required to publish on every
    # authored kind for the same reason: a page nobody decided about must not
    # be published as though somebody had.
    "mark":       ("str",  "published"),

    # optional
    # How much of the screen a PIECE takes: prose (the reading measure), wide,
    # or full. A piece is freeform and a visualization may want the window.
    "layout":    ("str",  None),
    # Where a PAGE OF A PIECE falls among its siblings: a whole number.
    "order":     ("str",  None),
    # A PIECE WITH `trail:` is walked by one line under its date (the piece
    # and its pages, in order) and one link onward at the foot, instead of a
    # contents list and previous/next. The value is this page's name in that
    # line; a page of the piece may give a shorter one than its title.
    "trail":     ("str",  None),
    # A PIECE'S SUBTITLE: one line under its title. Required to publish a
    # piece, with `summary` as its abstract; see spec.SUBTITLE_MAX_WORDS.
    "subtitle":  ("str",  None),
    # The landing page's hand-set slots. Legal ONLY in fragments/home.md.
    "featured":  ("list", None),
    # The landing page's photograph: a file under content/assets/, and the
    # words that stand in for it. Also legal only in fragments/home.md.
    "portrait":     ("str", None),
    "portrait_alt": ("str", None),
    # The landing page's opening: a banner behind it and how its words are
    # set. content.HOME_KEYS.
    "banner":       ("str", None),
    "banner_alt":   ("str", None),
    "banner_focus": ("str", None),
    # A drawn mark beside the opening words (NOT a signature; see
    # tools/landing_assets.py). A file under content/assets/.
    "emblem":       ("str", None),
    "intro":        ("str", None),
    "updated":   ("date", None),
    "permalink": ("str",  None),
    "aliases":   ("list", None),
    "hero":      ("str",  None),
    "hero_alt":  ("str",  None),
    "noindex":   ("bool", None),
    # The picture viewer over a page's galleries (chrome.VIEWER_SCRIPT). A
    # piece's or a chapter's; without the script the links open the pictures.
    "viewer":    ("bool", None),
    # Card previews on hover (chrome.CARDTIP_SCRIPT), for links that carry
    # `data-card`; without the script they are plain links.
    "card_previews": ("bool", None),

    # the interactive opt-in. `fallback` is not optional in the presence of
    # `scripts`; that is checked in validate(), not here, because it is a
    # relationship between keys rather than a property of one.
    "scripts":  ("maps", None),
    "styles":   ("list", None),
    "data":     ("list", None),
    "fallback": ("str",  None),

    # provenance from the WordPress import. Rendered nowhere. `wp_excerpt` is
    # NOT called `description`: WordPress generated it from the opening words,
    # and naming it a description would put an unwritten sentence under his
    # byline.
    "wp_id":         ("str",  None),
    "wp_link":       ("str",  None),
    "wp_excerpt":    ("str",  None),
    "wp_categories": ("list", None),
    "wp_tags":       ("list", None),
    "source":        ("str",  None),
    "captured":      ("str",  None),
}

DEFAULTS = {"noindex": False}
LAYOUTS = ("prose", "wide", "full")

# THE WRITING TAXONOMY IS REQUIRED OF ESSAYS AND OF NOTHING ELSE. A piece's
# BODY is freeform, and a category and tags are not asked of it. Its HEAD is
# not: see PIECE_HEAD. A piece that DOES carry
# tags has them held to the same closed vocabulary, because by_tag() indexes
# every entry.
CURATED_KINDS = ("essay",)
# Keys that are required to publish whatever the kind.
EVERY_KIND = ("disclosure", "mark")
# A published piece's landing page opens the same way every time (Sean, 12
# December 2026): a subtitle under the title, and the summary as its abstract.
PIECE_HEAD = (("subtitle", spec.SUBTITLE_MAX_WORDS),
              ("summary", spec.ABSTRACT_MAX_WORDS))

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class FrontMatterError(ValueError):
    """Always carries the file path. An error that does not name the file costs
    five minutes every single time."""


def _unquote(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def _split(text, where):
    """Return (front matter text, body text)."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != FENCE:
        raise FrontMatterError(f"{where}: file does not start with a '{FENCE}' fence")
    for i in range(1, len(lines)):
        if lines[i].strip() == FENCE:
            return "\n".join(lines[1:i]), "\n".join(lines[i + 1:]).lstrip("\n")
    raise FrontMatterError(f"{where}: front matter is never closed by a '{FENCE}' fence")


def _parse_block(raw, where):
    """The grammar in the module docstring, and nothing else."""
    data, key, i = {}, None, 0
    lines = raw.split("\n")
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if not line.startswith((" ", "\t", "-")):
            if ":" not in line:
                raise FrontMatterError(f"{where}: line {i + 1} is not 'key: value': {line!r}")
            key, _, value = line.partition(":")
            key, value = key.strip(), value.strip()
            if key in data:
                raise FrontMatterError(f"{where}: duplicate key {key!r}")
            if value.startswith("[") and value.endswith("]"):
                inner = value[1:-1].strip()
                data[key] = [_unquote(p) for p in inner.split(",") if p.strip()] if inner else []
            elif value:
                data[key] = _unquote(value)
            else:
                data[key] = []          # a block sequence follows, or it is empty
            i += 1
            continue

        stripped = line.strip()
        if not stripped.startswith("- "):
            raise FrontMatterError(
                f"{where}: line {i + 1} is indented but not a '- ' item: {line!r}")
        if key is None:
            raise FrontMatterError(f"{where}: line {i + 1} is a list item with no key")
        item = stripped[2:].strip()
        if not isinstance(data.get(key), list):
            raise FrontMatterError(f"{where}: {key!r} has both a value and list items")
        if ":" in item and not item.startswith(("http://", "https://", "/")):
            # a flat map: consume this line and every deeper-indented one
            indent = len(line) - len(line.lstrip())
            entry = {}
            k, _, v = item.partition(":")
            entry[k.strip()] = _unquote(v)
            i += 1
            while i < len(lines):
                nxt = lines[i]
                if not nxt.strip():
                    i += 1
                    continue
                nindent = len(nxt) - len(nxt.lstrip())
                if nindent <= indent or nxt.strip().startswith("- "):
                    break
                k, _, v = nxt.strip().partition(":")
                entry[k.strip()] = _unquote(v)
                i += 1
            data[key].append(entry)
            continue
        data[key].append(_unquote(item))
        i += 1
    return data


def _coerce(data, where):
    out = dict(DEFAULTS)
    for key, value in data.items():
        if key not in SCHEMA:
            raise FrontMatterError(
                f"{where}: unknown front-matter key {key!r}.\n"
                f"  The vocabulary is closed — add it to frontmatter.SCHEMA if it "
                f"is real, or fix the typo.\n"
                f"  Known keys: {', '.join(sorted(SCHEMA))}")
        kind = SCHEMA[key][0]
        if kind == "list":
            if not isinstance(value, list):
                raise FrontMatterError(f"{where}: {key!r} must be a list, got {value!r}")
            out[key] = [str(v) for v in value]
        elif kind == "maps":
            if not isinstance(value, list) or not all(isinstance(v, dict) for v in value):
                raise FrontMatterError(
                    f"{where}: {key!r} must be a list of maps, e.g.\n"
                    f"    {key}:\n      - src: js/chart.js\n        defer: true")
            out[key] = value
        elif kind == "bool":
            if str(value).lower() not in ("true", "false"):
                raise FrontMatterError(
                    f"{where}: {key!r} must be literally true or false, got {value!r}. "
                    "This parser does not guess at yes/no/on/off — that is the "
                    "YAML behaviour it exists to avoid.")
            out[key] = str(value).lower() == "true"
        elif kind == "date":
            if not DATE_RE.match(str(value)):
                raise FrontMatterError(
                    f"{where}: {key!r} must be YYYY-MM-DD, got {value!r}")
            out[key] = str(value)       # stays a STRING; never a date object
        else:
            if isinstance(value, list):
                raise FrontMatterError(f"{where}: {key!r} must be a scalar, got a list")
            out[key] = str(value)
    return out


def validate(data, where, kind="essay"):
    status = data.get("status")
    if status is None:
        raise FrontMatterError(
            f"{where}: no `status`. It is required and has no default — "
            "publishing-by-omission and archiving-by-omission are both wrong.")
    if status not in spec.STATUSES:
        raise FrontMatterError(
            f"{where}: status {status!r} is not one of {', '.join(spec.STATUSES)}")

    for key, (_, required) in SCHEMA.items():
        if required == "always" and key not in data:
            raise FrontMatterError(f"{where}: missing required key {key!r}")
        # See CURATED_KINDS. `disclosure` and `mark` are required on every
        # authored kind; the curation keys are required of essays only.
        if (required == "published" and key not in EVERY_KIND
                and kind not in CURATED_KINDS):
            continue
        if key in EVERY_KIND and not spec.MARKS_SHOWN:
            continue      # suspended with the marks; see spec.MARKS_SHOWN
        if required == "published" and status == "published" and key not in data:
            raise FrontMatterError(
                f"{where}: {key!r} is required to publish. A staged post may go "
                "without it; a published one may not — that is what makes "
                "curation a decision rather than an omission.")

    # Required of an essay; checked on anything that carries one. A piece may
    # go without a category, but may not invent one.
    if status == "published":
        cat = data.get("category")
        if (cat is not None or kind in CURATED_KINDS) and cat not in spec.CATEGORIES:
            raise FrontMatterError(
                f"{where}: category {cat!r} is not in the closed vocabulary "
                f"({', '.join(spec.CATEGORIES)}). Add it to spec.CATEGORIES "
                "deliberately, or use one that exists.")
        for tag in data.get("tags", []):
            if tag not in spec.TAGS:
                raise FrontMatterError(
                    f"{where}: tag {tag!r} is not in spec.TAGS. The vocabulary is "
                    "closed so that a typo cannot silently create a one-member "
                    "tag page — which is how the WordPress taxonomy ended up with "
                    "16 tags used exactly once.")

    # While marks are suspended a page may publish declaring nothing; one that
    # still declares is held to the same rules as before, so what is kept in
    # the files stays coherent for the day the switch goes back on.
    if status == "published" and (spec.MARKS_SHOWN or "mark" in data):
        declared = data.get("disclosure", [])
        if not isinstance(declared, list):
            raise FrontMatterError(
                f"{where}: `disclosure` must be a list. An empty one (`[]`) is "
                "how a page states that nothing in it was machine-generated.")
        for item in declared:
            if item not in spec.DISCLOSURES:
                raise FrontMatterError(
                    f"{where}: disclosure {item!r} is not in spec.DISCLOSURES "
                    f"({', '.join(spec.DISCLOSURES)}). The vocabulary is closed "
                    "so a typo cannot quietly weaken a disclosure.")
        if len(set(declared)) != len(declared):
            raise FrontMatterError(f"{where}: `disclosure` repeats a value")

        mark = data.get("mark")
        if mark not in spec.MARKS:
            raise FrontMatterError(
                f"{where}: mark {mark!r} is not in spec.MARKS "
                f"({', '.join(spec.MARKS)}).")
        if mark not in spec.AUTHORED_MARKS:
            raise FrontMatterError(
                f"{where}: an authored page cannot be marked {mark!r}. That "
                "mark promises the prompt is shown and the tool named, and "
                "front matter has nowhere to hold either. See "
                "spec.AUTHORED_MARKS.")
        # THE MARK IS THE CLAIM AND `disclosure` IS THE EVIDENCE, and the two
        # are refused when they disagree -- in both directions, so a page
        # cannot claim more than its record nor confess less.
        assisted = "prose" in declared
        if assisted and mark != "ai-assisted":
            raise FrontMatterError(
                f"{where}: mark is {mark!r} but `disclosure` lists `prose`. "
                "Prose a model drafted or edited is `mark: ai-assisted`.")
        if mark == "ai-assisted" and not assisted:
            raise FrontMatterError(
                f"{where}: mark is 'ai-assisted' but `disclosure` does not "
                "list `prose`. Say which, in both places.")

    # A PAGE OF A PIECE is placed by `order` and by nothing else. It is not in
    # by_tag() or by_category(), so a tag on it would link into a void.
    if kind == "piece_page":
        if not re.fullmatch(r"\d+", str(data.get("order", ""))):
            raise FrontMatterError(
                f"{where}: a page of a piece needs `order`, a whole number "
                "that places it among the piece's other pages.")
        for key in ("category", "tags"):
            if key in data:
                raise FrontMatterError(
                    f"{where}: a page of a piece carries no `{key}`; put it "
                    "on the piece.")
    elif "order" in data:
        raise FrontMatterError(
            f"{where}: `order` belongs to a page of a piece.")

    layout = data.get("layout")
    if layout is not None:
        if kind not in ("piece", "piece_page"):
            raise FrontMatterError(
                f"{where}: `layout` belongs to a piece; an {kind} is set at the "
                "reading measure.")
        if layout not in LAYOUTS:
            raise FrontMatterError(
                f"{where}: layout {layout!r} is not one of {', '.join(LAYOUTS)}")
    for key in ("featured", "portrait", "portrait_alt", "banner", "banner_alt",
                "banner_focus", "emblem", "intro"):
        if key in data:
            raise FrontMatterError(
                f"{where}: `{key}` is the landing page's and is legal only in "
                "content/fragments/home.md.")

    if data.get("scripts") and not data.get("fallback"):
        raise FrontMatterError(
            f"{where}: declares `scripts` but no `fallback`.\n"
            "  Every interactive page must name a static figure to show in "
            "<noscript>, so the argument is complete with JavaScript off. This "
            "is refused at build time, not reported later.")
    for entry in data.get("scripts", []):
        if "src" not in entry:
            raise FrontMatterError(f"{where}: a `scripts` entry has no `src`")
        if entry["src"].startswith(("http://", "https://", "//")):
            raise FrontMatterError(
                f"{where}: script {entry['src']!r} is remote. Scripts must be "
                "committed local files — a CDN is a third party who can change "
                "your page after you built it, and it breaks offline and print.")

    # THE HEAD OF A PIECE, checked last so a more particular refusal above
    # is the one an author sees first.
    if kind == "piece" and status == "published":
        for key, most in PIECE_HEAD:
            value = str(data.get(key) or "").strip()
            name = "subtitle" if key == "subtitle" else "abstract (`summary`)"
            if not value:
                raise FrontMatterError(
                    f"{where}: a published piece needs `{key}`"
                    + ("" if key == "subtitle" else ", its abstract") + ". "
                    "Every piece's landing page opens with title, subtitle, "
                    "date, its pages, abstract; see EDITING.md.")
            if len(value.split()) > most:
                raise FrontMatterError(
                    f"{where}: the {name} is {len(value.split())} words; at "
                    f"most {most}.")
        if "summary" in data.get("disclosure", []):
            raise FrontMatterError(
                f"{where}: `disclosure` flags the summary, so it would be shown "
                "nowhere -- and on a piece it is the abstract, which is always "
                "shown. Write it yourself and take `summary` off the list.")
    if "subtitle" in data and kind != "piece":
        raise FrontMatterError(
            f"{where}: `subtitle` belongs to a piece's landing page.")
    return data


def parse(text, where="<string>", kind="essay"):
    """text -> (metadata dict, body markdown)."""
    raw, body = _split(text, where)
    return validate(_coerce(_parse_block(raw, where), where), where, kind), body


def parse_keys(text, where, allowed):
    """(meta, body) for something that is NOT a page.

    A fragment has no title, slug, date or status, so `validate()` is the wrong
    gate for it -- it would demand four keys that would be lies. This parses and
    coerces the block using the same SCHEMA types, then refuses any key outside
    `allowed`, so a typo cannot quietly become a claim.

    No front matter at all is legal and yields an empty dict.
    """
    if not text.startswith("---"):
        return {}, text
    raw, body = _split(text, where)
    block = _parse_block(raw, where)
    # CHECKED BEFORE COERCION. `_coerce` fills in defaults for the boolean keys
    # (`feed`, `noindex`), so a check against the coerced dict reports keys the
    # file never contained -- which is what it did on the first run.
    extra = set(block) - set(allowed)
    if extra:
        raise FrontMatterError(
            f"{where}: may only declare {', '.join(sorted(allowed))} — "
            f"not {', '.join(sorted(extra))}")
    return _coerce(block, where), body


def load(path, kind="essay"):
    path = Path(path)
    return parse(path.read_text(encoding="utf-8"), where=str(path), kind=kind)
