# Alt text still to write

No image on a served page has an empty `alt` as of 27 December 2026. The
October 2026 audit listed forty; the December rework of the essays
(`notes/essays.md`) replaced or described thirty-six, and the last four (the
ComicsNet panel and three covers) were described from the pictures on
27 December, drafted by the assistant for Sean to correct. Empty `alt=""` is
valid for a decorative image; a wrong description is worse than none.

The check below also prints seven Midjourney pictures in `posts/forecazol`.
That essay is archived (served nowhere), so they are not on this list.

Recheck before trusting this list:

```bash
.venv/bin/python - <<'EOF'
import re, pathlib
for p in pathlib.Path("content").rglob("index.md"):
    for m in re.finditer(r'<img[^>]*>|!\[[^\]]*\]\([^)]*\)', p.read_text()):
        t = m.group(0)
        if re.search(r'alt=""|!\[\]', t) or ('<img' in t and 'alt=' not in t):
            print(p.parent, t[:90])
EOF
```
