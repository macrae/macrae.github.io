# Alt text still to write

Images whose `alt` is still empty. The October 2026 audit listed forty; the
December 2026 rework of the essays (`notes/essays.md`) replaced or described
thirty-six of them. Empty `alt=""` is valid for a decorative image; a wrong
description is worse than none, so nothing here was guessed. Rechecked
2026-12-12 by reading every `<img>` and `![]()` under `content/`.

| page | file | what it is |
|---|---|---|
| comics-classifier/motivation | `Screen-Shot-2020-02-07-at-2.01.41-PM.webp` | under "ML for fun" |
| comics-classifier/classification | `Screen-Shot-2020-05-15-at-6.29.52-PM.webp` | the Doctor Strange cover beside its metadata record |
| comics-classifier/classification | `jl_dark_3.webp` | a Justice League Dark cover, "The Multiverse" |
| comics-classifier/classification | `2945058-www.webp` | the Civil War Files cover, "The Multiverse" |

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
