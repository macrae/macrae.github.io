"""content/site.toml: the site's own words, editable without touching code.

The two failures worth a test: a label the code asks for that the file does
not have (the build must stop, not print nothing), and a line in the file that
nothing reads (an editor changes it and nothing happens).
"""
import pathlib
import re

import pytest

from sitegen import words

SRC = pathlib.Path(words.__file__).parent
ANY = r"\b(?:site_)?words\.(?:get|raw)\("   # gallery.py imports it as site_words
CALL = re.compile(ANY + r'\s*"([a-z_]+\.[a-z_]+)"')


def _used():
    found = set()
    for path in sorted(SRC.glob("*.py")):
        found |= set(CALL.findall(path.read_text(encoding="utf-8")))
    return found


def test_every_key_asked_for_exists_and_every_key_written_is_used():
    """Prove it both ways: delete a line from site.toml, then add one."""
    have, used = set(words.load()), _used()
    assert used - have == set(), "the code asks for words the file does not hold"
    assert have - used == set(), "site.toml holds words nothing on the site reads"
    assert len(used) >= 10


def test_no_key_is_built_at_run_time():
    """A key assembled from pieces cannot be found by the test above, or by
    someone searching for where a sentence is used."""
    for path in sorted(SRC.glob("*.py")):
        if path.name == "words.py":
            continue
        text = path.read_text(encoding="utf-8")
        calls = len(re.findall(ANY, text))
        assert calls == len(CALL.findall(text)), f"{path.name} calls words with a computed key"


def test_a_missing_key_stops_the_build():
    with pytest.raises(words.WordsError, match="no 'nope.nothing'"):
        words.get("nope.nothing")


def test_the_words_are_escaped_and_the_parts_are_not(tmp_path, monkeypatch):
    f = tmp_path / "site.toml"
    f.write_text('[a]\nb = "Fish & chips to {when}"\n', encoding="utf-8")
    monkeypatch.setattr(words, "_WORDS", words.load(f))
    assert words.get("a.b", when="<time>now</time>") == "Fish &amp; chips to <time>now</time>"
    assert words.raw("a.b", when="now") == "Fish & chips to now"
    with pytest.raises(words.WordsError, match="when"):
        words.get("a.b")


def test_an_edit_to_the_file_reaches_the_page(monkeypatch):
    from sitegen import content, render
    changed = dict(words.load())
    changed["notfound.lede"] = "Nope, not here."
    monkeypatch.setattr(words, "_WORDS", changed)
    assert "Nope, not here." in render.render_404(content.load())
