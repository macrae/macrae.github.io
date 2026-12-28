"""tools/links.py: which addresses it asks, and what it makes of the answers.
The asking itself is networked and is not tested here."""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("links_tool", ROOT / "tools" / "links.py")
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)


def test_it_finds_each_outbound_link_once_and_no_internal_ones(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "index.html").write_text(
        '<a href="/projects/">in</a> <a href="https://example.org/x?a=1&amp;b=2#top">out</a>'
        '<link rel="canonical" href="https://example.org/x?a=1&amp;b=2">', encoding="utf-8")
    (tmp_path / "a" / "index.html").write_text(
        '<a href="http://example.net/">out</a> <a href="mailto:x@y">no</a>', encoding="utf-8")
    assert tool.links(tmp_path) == {
        "https://example.org/x?a=1&b=2": ["index.html", "index.html"],
        "http://example.net/": ["a/index.html"],
    }


def test_only_a_plain_refusal_is_dead():
    assert [tool.verdict(s) for s in (200, 301, 404, 410, 403, 429, 503, None)] == [
        "ok", "ok", "dead", "dead", "unsure", "unsure", "unsure", "unsure"]


def test_the_weekly_job_runs_it(repo):
    workflow = (repo / ".github" / "workflows" / "site.yml").read_text(encoding="utf-8")
    links_job = workflow.split("\n  links:\n", 1)[1]
    assert "python tools/links.py docs" in links_job
    build_job = workflow.split("\n  build:\n", 1)[1].split("\n  deploy:\n", 1)[0]
    assert "links.py" not in build_job, "a network check must never be in the gate"
