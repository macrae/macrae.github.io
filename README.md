# seanmacrae.com

A hand-built static site: essays, projects, and a gallery of ~2,400 Midjourney
images that cluster themselves from the text of their own prompts. No
framework, no CMS, no runtime backend. `content/` is the source, `docs/` is the
rendered site and is committed, so pushing is deploying.

It replaces a WordPress install on Bluehost. The domain stays; the host goes.

```
make setup     # .venv + install
make check     # build, validate, test — run this before pushing
make serve     # read it at localhost:8000
```

## What is here

**Twelve essays**, migrated from WordPress with their permalinks intact. The
migration recovered **102 distinct QuickLaTeX equations** as LaTeX — they
render as 147 MathML elements, sharper than the original bitmaps and
selectable — and **rescued 15 images that existed nowhere else** from the
Wayback Machine. 119 media files, 11 MB, all dimension-checked.
`migrate/MIGRATION.md` is the record.

**A gallery** of Midjourney work. Its topics are not hand-tagged: the ~220
distinct prompts are embedded with a sentence transformer, clustered, and named
only from words their members demonstrably share.

The clearest measure is a probe. The old TF-IDF clustering produced a
`game-boy` theme that was **28% Game Boys** — it also held *"mitochondria ocean
by salvador dali"*. On embeddings the same probe is **100%**. Overall on-topic
accuracy is not one headline number, because the naming rules also tightened:
the tool now refuses to name a cluster it cannot justify, so fewer themes carry
a name and those that do are the confident ones. `make themes-report` prints
the current figures; `notes/gallery.md` has every measurement behind them.

**Mana Map**, a separate project, served as a wing of the same domain. It is
what pushed hosting off static Pages and onto Cloudflare: see `DEPLOY.md`.

## How the site is built

```
content/  ──►  src/sitegen  ──►  docs/  ──►  Cloudflare
markdown       plan/write/prune     committed HTML
```

`make site` renders every page, then **deletes everything under `docs/` that is
not in the plan**. That prune step is what makes the build's determinism
checkable: CI rebuilds and asserts the tree is byte-identical, which is only
meaningful if a file that stopped being generated actually disappears.

The renderer is stdlib plus `markdown-it-py`. No network, no numpy, no torch —
asserted by a test that AST-scans the package for banned imports.

## The gallery pipeline

Everything below is hand-run. None of it is part of `make site`.

```
Midjourney export
   │  tools/gallery_ingest.py      read embedded PNG metadata, write thumbnails
   ▼
content/gallery/index.json
   │  tools/gallery_embed.py       embed the distinct prompts  (needs torch)
   ▼
archive/embeddings/*.npy           gitignored; the cache both halves share
   │  tools/gallery_themes.py      cluster, name, order        (stdlib only)
   ▼
index.json + themes-auto.json
   │  tools/curate.py              browse and archive by hand
   │  tools/gallery_publish.py     promote a selection to the live site
   ▼
make site
```

The split at the `.npy` file is deliberate. Only `gallery_embed.py` needs
PyTorch, and it re-execs into a sibling project's virtualenv to get it;
everything downstream is arithmetic on a float32 matrix and runs under
`make test` with no heavy dependency anywhere near it.

## Documentation

| file | what it covers |
|---|---|
| `CLAUDE.md` | the operating manual: layout, commands, and the rules that bite |
| `notes/gallery.md` | the gallery in depth — every measurement and reversal |
| `notes/frontend.md` | UI patterns, and the bugs that taught them |
| `notes/decisions.md` | why the stack is what it is |
| `notes/PLAN.md` | where things stand, what is next |
| `DEPLOY.md` | Cloudflare, the Worker, D1, R2 |
| `migrate/MIGRATION.md` | the WordPress capture |
