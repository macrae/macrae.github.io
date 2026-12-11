"""`make new KIND=piece SLUG=my-thing [IN=parent-piece]`: a valid, STAGED page.

KIND is piece, chapter (needs IN=<piece slug>) or essay. The page starts
staged, so it shows in `make write` and nowhere public. It carries NO mark
and NO disclosure: those say how the words were made, and only the person
who made them can say. (Marks are suspended, spec.MARKS_SHOWN; when they are
on, the build asks for both at publication.)
"""
import datetime
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"


def skeleton(kind, slug, today, order=None):
    title = slug.replace("-", " ").capitalize()
    lines = ["---", f"title: {title}", f"slug: {slug}", f"date: {today}", "status: staged"]
    if kind == "chapter":
        lines.append(f"order: {order}")
    lines += ["---", "", "Write here.", ""]
    return "\n".join(lines)


def target(kind, slug, parent):
    if kind == "piece":
        return CONTENT / "work" / slug / "index.md"
    if kind == "essay":
        return CONTENT / "posts" / slug / "index.md"
    if kind == "chapter":
        if not parent or not (CONTENT / "work" / parent / "index.md").exists():
            raise SystemExit("a chapter needs IN=<the slug of an existing piece>")
        return CONTENT / "work" / parent / slug / "index.md"
    raise SystemExit("KIND is piece, chapter or essay")


def next_order(parent):
    orders = []
    for page in (CONTENT / "work" / parent).glob("*/index.md"):
        m = re.search(r"^order:\s*(\d+)\s*$", page.read_text(encoding="utf-8"), flags=re.M)
        if m:
            orders.append(int(m.group(1)))
    return max(orders, default=0) + 1


def main(argv):
    if len(argv) < 3:
        raise SystemExit("usage: make new KIND=piece|chapter|essay SLUG=my-thing [IN=piece]")
    kind, slug = argv[1], argv[2]
    parent = argv[3] if len(argv) > 3 and argv[3] else None
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
        raise SystemExit("SLUG is lower-case words joined by hyphens: my-new-thing")
    path = target(kind, slug, parent)
    if path.exists():
        raise SystemExit(f"{path.relative_to(ROOT)} already exists")
    order = next_order(parent) if kind == "chapter" else None
    path.parent.mkdir(parents=True)
    path.write_text(skeleton(kind, slug, datetime.date.today().isoformat(), order),
                    encoding="utf-8")
    print(f"{path.relative_to(ROOT)}   (staged; `make write` shows it)")


if __name__ == "__main__":
    main(sys.argv)
