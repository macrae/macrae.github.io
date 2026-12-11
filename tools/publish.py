"""`make publish MSG="..."`: check, commit, push. HAND-RUN.

Pushing main is what makes an edit live (CI renders, checks and deploys), so
this is the one place an edit leaves the machine. It refuses, with the
reason, when:

  - you are not on main, or main is behind the remote (pull first);
  - anything outside content/ and docs/ is changed (code goes by review);
  - `make check` fails.

It lists every page that will change and every page that is NEW to the
public site, asks once, then commits content/ and docs/ together and pushes.
It never force-pushes and never touches history.
"""
import subprocess
import sys

ALLOWED = ("content/", "docs/")


def parse(porcelain):
    """`git status --porcelain` -> [(code, path)]. Renames keep the new path."""
    out = []
    for line in porcelain.splitlines():
        if not line.strip():
            continue
        code, path = line[:2], line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        out.append((code, path.strip('"')))
    return out


def outside(entries):
    """Changed paths that are not content or its rendering."""
    return sorted(p for _, p in entries if not p.startswith(ALLOWED))


def pages(entries):
    """(new, changed, removed) public addresses, from docs/ HTML only."""
    new, changed, removed = [], [], []
    for code, path in entries:
        if not (path.startswith("docs/") and path.endswith(".html")):
            if code == "??" and path.startswith("docs/") and path.endswith("/"):
                new.append("/" + path[len("docs/"):] + "  (new folder)")
            continue
        if "/gallery/_one/" in path:
            continue
        address = "/" + path[len("docs/"):].removesuffix("index.html")
        if code == "??" or "A" in code:
            new.append(address)
        elif "D" in code:
            removed.append(address)
        else:
            changed.append(address)
    return sorted(new), sorted(changed), sorted(removed)


def git(*args, check=True):
    run = subprocess.run(("git",) + args, capture_output=True, text=True)
    if check and run.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed:\n{run.stderr.strip()}")
    return run.stdout


def main(argv, ask=input, run=subprocess.run):
    yes = "--yes" in argv
    words = [a for a in argv[1:] if a != "--yes"]
    message = " ".join(words).strip()
    if not message:
        raise SystemExit('usage: make publish MSG="what changed, in a few words"')

    branch = git("rev-parse", "--abbrev-ref", "HEAD").strip()
    if branch != "main":
        raise SystemExit(f"you are on {branch!r}; publishing happens from main")
    git("fetch", "--quiet", "origin", "main")
    behind = int(git("rev-list", "--count", "HEAD..origin/main").strip() or 0)
    if behind:
        raise SystemExit(f"main is {behind} commit(s) behind the remote (an edit made in "
                         "the browser, or CI's render). Run `git pull --rebase` first.")

    if run(["make", "check"]).returncode != 0:
        raise SystemExit("\n`make check` failed, so nothing was published. "
                         "The message above says which page and why.")

    entries = parse(git("status", "--porcelain"))
    stray = outside(entries)
    if stray:
        raise SystemExit("these changes are not content, and this command only "
                         "publishes content:\n  " + "\n  ".join(stray))
    if not entries:
        raise SystemExit("nothing has changed; there is nothing to publish")

    new, changed, removed = pages(entries)
    for title, group in (("NEW on the public site", new), ("changed", changed),
                         ("removed", removed)):
        if group:
            print(f"\n{title} ({len(group)}):")
            for address in group[:40]:
                print(f"  {address}")
            if len(group) > 40:
                print(f"  ... and {len(group) - 40} more")
    if not (new or changed or removed):
        print("\nNo public page changes (staged work, or files no page shows yet).")
    if not yes and ask(f'\nPublish as "{message}"? [y/N] ').strip().lower() != "y":
        raise SystemExit("not published")

    git("add", "--", "content", "docs")
    git("commit", "--quiet", "-m", message)
    git("push", "origin", "main")
    print("\nPushed. CI renders, checks and deploys; the page is live in a minute or two.")


if __name__ == "__main__":
    main(sys.argv)
