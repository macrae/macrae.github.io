"""The site's own words, from content/site.toml.

Every heading, label and sentence a visitor reads that is not inside a piece,
an essay or a fragment lives in that file, so changing one is a content edit
and never a code change. Structure stays in spec.py: addresses, the nav, the
mark vocabulary, category slugs. Tests and the Worker hold copies of those.

A MISSING KEY FAILS THE BUILD. A page that quietly printed nothing where a
label used to be is the failure this is written against.
"""
import html
import pathlib
import tomllib

PATH = pathlib.Path(__file__).resolve().parents[2] / "content" / "site.toml"


class WordsError(ValueError):
    pass


def load(path=PATH):
    """{"section.key": text}. Flat, so a key is one greppable string."""
    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    out = {}
    for section, table in data.items():
        if not isinstance(table, dict):
            raise WordsError(f"{path.name}: {section!r} must be a [section]")
        for key, text in table.items():
            if not isinstance(text, str) or not text.strip():
                raise WordsError(f"{path.name}: {section}.{key} must be a non-empty string")
            out[f"{section}.{key}"] = text
    return out


_WORDS = None


def raw(key, **parts):
    """The text as written, for a caller that escapes it itself (a <title>, a
    meta description)."""
    global _WORDS
    if _WORDS is None:
        _WORDS = load()
    if key not in _WORDS:
        raise WordsError(f"content/site.toml has no {key!r}")
    try:
        return _WORDS[key].format(**parts)
    except (KeyError, IndexError) as err:
        raise WordsError(f"content/site.toml: {key} uses {{{err.args[0]}}}, "
                         f"which the build does not supply") from None


def get(key, **parts):
    """The text as HTML. The words are escaped; `parts` are inserted AFTER
    escaping, so a caller may pass markup (a <time>, a link) for a {name}."""
    global _WORDS
    if _WORDS is None:
        _WORDS = load()
    if key not in _WORDS:
        raise WordsError(f"content/site.toml has no {key!r}")
    try:
        return html.escape(_WORDS[key], quote=False).format(**parts)
    except (KeyError, IndexError) as err:
        raise WordsError(f"content/site.toml: {key} uses {{{err.args[0]}}}, "
                         f"which the build does not supply") from None
