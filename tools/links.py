"""Every outbound link on the rendered site, asked whether it still answers.

NETWORKED, and never part of `make site` or the gate: a build that depends on
forty other people's servers is a build that fails on a Tuesday for no reason.
The weekly `links` job in .github/workflows/site.yml runs it, and so can you:

    .venv/bin/python tools/links.py            # docs/
    .venv/bin/python tools/links.py preview    # another rendered tree

It reads the HTML for `href="http..."`, asks each address once, and prints
what did not answer. Exit status 1 if any link is DEAD (a 404, a 410, a host
that no longer exists). A server that refuses a robot (401, 403, 429) or times
out is listed as unsure and does not fail the run: it is usually fine in a
browser, and only a person can tell.
"""
import concurrent.futures
import pathlib
import re
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
HREF = re.compile(r'href="(https?://[^"#]+)(?:#[^"]*)?"')
AGENT = "Mozilla/5.0 (compatible; link-check)"
TIMEOUT = 20
UNSURE = {401, 403, 405, 406, 429, 999}


def links(tree):
    """{address: [pages that link to it]} for every outbound link in a tree."""
    found = {}
    for page in sorted(tree.rglob("*.html")):
        text = page.read_text(encoding="utf-8")
        for url in HREF.findall(text):
            url = url.replace("&amp;", "&")
            found.setdefault(url, []).append(str(page.relative_to(tree)))
    return found


def verdict(status):
    """'ok', 'unsure' or 'dead' for an HTTP status (None: no answer at all)."""
    if status is None or status in UNSURE or status >= 500:
        return "unsure"
    return "ok" if status < 400 else "dead"


def ask(url):
    """The status a GET ends on, 0 for a host that does not exist, or None."""
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
            return res.status
    except urllib.error.HTTPError as e:
        return e.code
    except urllib.error.URLError as e:
        gone = "nodename nor servname" in str(e.reason) or "Name or service not known" in str(e.reason)
        return 0 if gone else None
    except Exception:
        return None


def main(argv):
    tree = ROOT / (argv[1] if len(argv) > 1 else "docs")
    found = links(tree)
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        statuses = dict(zip(found, pool.map(ask, found)))
    dead = unsure = 0
    for url in sorted(found):
        status = statuses[url]
        kind = "dead" if status == 0 else verdict(status)
        if kind == "ok":
            continue
        dead += kind == "dead"
        unsure += kind == "unsure"
        said = "no such host" if status == 0 else "no answer" if status is None else status
        print(f"{kind.upper():6} {said}  {url}\n       on {', '.join(sorted(set(found[url])))}")
        if kind == "dead" and "GITHUB_ACTIONS" in __import__("os").environ:
            print(f"::error::{url} answered {said}")
    print(f"{len(found)} links: {len(found) - dead - unsure} answer, {unsure} unsure, {dead} dead")
    return 1 if dead else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
