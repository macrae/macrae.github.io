"""`make write`: edit a file, see the page. HAND-RUN, local only.

Builds the PREVIEW (staged work included) into preview/, serves it, and
rebuilds whenever a file under content/ changes. Each rebuild is a fresh
interpreter, so it is the same build `make preview` runs and nothing is
cached between edits.

A build the parser refuses does not take the site down: the last good build
keeps serving, and the reason (the file and what is wrong with it) is printed
here and shown in a bar at the top of every page until it is fixed.
"""
import functools
import html
import http.server
import pathlib
import subprocess
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
OUT = ROOT / "preview"
POLL = 0.7

state = {"error": ""}


def snapshot():
    """{path: mtime} for everything under content/ that the build reads."""
    out = {}
    for path in CONTENT.rglob("*"):
        if path.is_file() and path.name != ".DS_Store":
            try:
                out[str(path)] = path.stat().st_mtime_ns
            except FileNotFoundError:
                pass
    return out


def changed(before, after):
    """Paths added, removed or modified between two snapshots, sorted."""
    return sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))


def reason(stderr):
    """The line worth showing: the build's own error, not the traceback."""
    lines = [l for l in stderr.strip().splitlines() if l.strip()]
    return lines[-1] if lines else "the build failed and said nothing"


def build():
    run = subprocess.run(
        [sys.executable, "-m", "sitegen.build", "--include-unpublished", "--out", str(OUT)],
        cwd=ROOT, capture_output=True, text=True)
    state["error"] = "" if run.returncode == 0 else reason(run.stderr or run.stdout)
    return run.returncode == 0


def banner(message):
    return ('<div style="position:sticky;top:0;z-index:9999;background:#7a2e1e;color:#fff;'
            'font:14px/1.5 ui-monospace,Menlo,monospace;padding:.7rem 1rem;white-space:pre-wrap">'
            f'Not rebuilt. You are looking at the last good version.\n{html.escape(message)}</div>')


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_head(self):
        if not state["error"]:
            return super().send_head()
        path = pathlib.Path(self.translate_path(self.path))
        if path.is_dir():
            path = path / "index.html"
        if path.suffix != ".html" or not path.is_file():
            return super().send_head()
        body = path.read_text(encoding="utf-8").replace(
            "<body>", "<body>" + banner(state["error"]), 1).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        import io
        return io.BytesIO(body)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main(argv):
    port = int(argv[1]) if len(argv) > 1 else 8765
    print("building the preview (staged work included)...")
    if not build():
        print(f"\n  NOT BUILT: {state['error']}\n")
        if not (OUT / "index.html").exists():
            raise SystemExit("there is no earlier build to show; fix that and run again")
    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", port), functools.partial(Handler, directory=str(OUT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"\n  http://127.0.0.1:{port}/    edit anything under content/ and reload\n"
          "  Ctrl-C to stop. Nothing here is published: `make publish` does that.\n")
    seen = snapshot()
    try:
        while True:
            time.sleep(POLL)
            now = snapshot()
            diff = changed(seen, now)
            if not diff:
                continue
            seen = now
            names = ", ".join(str(pathlib.Path(p).relative_to(ROOT)) for p in diff[:3])
            more = f" and {len(diff) - 3} more" if len(diff) > 3 else ""
            started = time.time()
            if build():
                print(f"  rebuilt in {time.time() - started:.1f}s   ({names}{more})")
            else:
                print(f"\n  NOT REBUILT ({names}{more})\n  {state['error']}\n")
    except KeyboardInterrupt:
        print("\nstopped")


if __name__ == "__main__":
    main(sys.argv)
