# CLAUDE.md — seanmacrae.com

**A hand-built static site replacing a WordPress install**, plus a gallery of
~2,400 Midjourney images with embedding-clustered themes, and Mana Map bolted
on as a wing. Python 3.12, no framework, no runtime backend for the site
itself. `content/` is the source; `docs/` is the rendered output and is
**committed** — pushing is deploying.

The domain is the point: `seanmacrae.com` stays, Bluehost goes.
**As of the last commit the domain STILL SERVES WORDPRESS** — everything here
is reachable only at `macrae.github.io` until the DNS cutover (see DEPLOY.md).

## Layout

```
content/              THE SOURCE. Authored markdown + the gallery's data.
  posts/<slug>/index.md + media/     12 essays migrated from WordPress
  projects/<slug>/index.md
  assets/gallery.js   the only JavaScript on the site
  gallery/
    index.json        EVERY image: id, file, thumb, w/h, prompt, job_id,
                      parameters, status, theme, order, tags, collection, date
    facets.json       AUTHORED lexicon: which words mean which facet
    themes.json       AUTHORED renames for auto-generated theme slugs
    themes-auto.json  GENERATED naming brief + what each fit saw
    images/           webp thumbnails (720px wide) + published full sizes
docs/                 THE RENDERED SITE, committed. `make site` writes it.
src/sitegen/          the renderer (3,200 lines, stdlib + markdown-it-py)
  spec.py             ALL constants: URLs, nav, page kinds, categories, tags,
                      statuses, reserved slugs, CUSTOM_DOMAIN_LIVE
  build.py            plan -> write -> prune. The prune step is the gate.
  content.py          load authored markdown into a corpus
  frontmatter.py      hand-written parser (no PyYAML)
  markdown.py         markdown-it-py, CommonMark-pinned
  render.py, chrome.py, design.py    page shell, the whole stylesheet
  gallery.py          the gallery page, series pages, per-image pages
  facets.py           field / derived / lexicon facets
  validate.py, feed.py, sitemap.py
tools/                HAND-RUN. None of these are part of `make site`.
  gallery_ingest.py   Midjourney export -> index.json + thumbnails
  gallery_embed.py    THE ONLY FILE NEEDING TORCH. Re-execs into mana-map's venv
  gallery_vectors.py  stdlib .npy reader; the boundary between the two halves
  gallery_themes.py   clustering, naming, ordering (stdlib only)
  gallery_index.py    merge-safe writes to index.json
  gallery_publish.py  bulk status changes by facet
  curate.py           local server: the X button that archives an image
migrate/              One-shot WordPress capture. NETWORKED; never in CI.
  fetch_wp.py         the ONLY module that touches the network
  convert.py          reads archive/, never the network
  MIGRATION.md        what was found, decided, and where the archive lives
archive/              GITIGNORED. The capture + the embedding cache.
notes/                the long-form record; read the one that covers your work
tests/                112 tests, pytest
```

## Commands

```bash
make setup            # .venv + install
make site             # content/ -> docs/     <-- THE GATE TARGET
make validate         # check the rendered tree
make test             # the suite
make check            # site + validate + test. Run before pushing.
make preview          # EVERYTHING incl. staged, to preview/. Never deployed.
make serve            # serve docs/

.venv/bin/python tools/curate.py 8091     # the curation UI. USE THIS PORT.
make themes           # re-cluster from prompt embeddings (hand-run)
make themes-report    # how on-topic each theme is. Run BEFORE and AFTER.
make thumbs           # rewrite every thumbnail at the current THUMB_WIDTH
make deploy           # Cloudflare (needs `npx wrangler login`)
```

**Curate on port 8091, not 8090.** `curate.py` serves `preview/` *and* the
write endpoint. A plain `http.server` on the same directory serves the same
page with no `/curate`, so the archive buttons never render and an hour of
clicking does nothing. The page now says so when it happens; it did not, once,
and an afternoon of curation went nowhere.

## The rules that bite

Each of these cost something. The full record is in `notes/`.

### The build

- **`git diff --exit-code` is blind to untracked files.** The determinism gate
  needs `git status --porcelain` too. A build that WRITES a stray file passes a
  diff check forever.
- **`plan -> write -> prune`.** Without the prune step the gate cannot see a
  file that should have stopped being generated.
- **`| tail` swallows the exit code.** `make test | tail -3` reports *tail's*
  status, so a failing suite sails through an `&&` chain. This has bitten four
  times. Verify unpiped.
- **`make site` must stay hermetic.** No network, no numpy, no torch. A test
  AST-scans `src/sitegen/` for banned imports. The embedding lives behind a
  separate interpreter for exactly this reason — an optional extra would make
  hermeticity a claim about which extras CI installs rather than a fact.

### The front end

- **`hidden` only works because the browser says `[hidden]{display:none}`.**
  Any author rule setting `display` on the same element beats it — author
  origin outranks user-agent. One missing `[hidden]{display:none!important}`
  broke three features at once and every one looked like a JavaScript bug.
- **An auto margin on a grid item disables `justify-self: stretch`.** It sizes
  to its content; the content is a lazy `<img>` at `width:100%`, which depends
  on the item. Circular, resolves to zero: 568 tiles, every one 0px wide, and
  the gallery rendered EMPTY.
- **A two-column grid must have exactly two children.** A third lands in the
  sidebar column of the next row. Adding one put the whole grid on top of the
  filters.
- **`minmax(230px, 1fr)` cannot shrink.** At a 400px container the track went
  to 110px and the 230px tiles hung off the edge. `minmax(min(230px, 100%), 1fr)`.
- **Narrower facet columns make the header TALLER.** More columns, so each
  group wraps more. Swept: 150px→1049px tall, 190px→622px, 240px→587px.
  Measure it; the obvious direction is wrong.
- **Scripts need a cache-buster and did not have one.** The stylesheet was
  content-hashed from the start; `gallery.js` was not, so every JS change
  reached a first-time visitor and nobody else. `chrome.asset_version()` fixes
  it and the validator strips the query before checking its allowlist.
- **`<script>` in `<head>` without `defer`** runs before the document exists.
  `defer` is the default here and a validator failure to omit.
- **An unknown key in the URL fragment is treated as a FACET GROUP.** `sort=date`
  became a group nothing satisfied and filtered the grid to zero. Any new
  fragment key needs an explicit branch in `fromHash`.

### Data and curation

- **The curation server writes `index.json` while you work.** A tool that reads
  it, computes for minutes and writes the whole file back silently restores
  everything archived in between. `tools/gallery_index.py` merges only the
  fields a tool OWNS into a fresh read, and reports how many records moved.
- **A theme is a property of the PROMPT, not the image.** Clustering runs over
  ~220 distinct prompts, not 560 images, and every take of a prompt carries the
  same theme by construction.
- **The model is fit on the SELECTION.** A prompt whose every take is archived
  is excluded. Say so on every run — archiving is continuous, and a model
  nobody refits quietly stops describing what is on screen. `make site` prints
  a NOTE when the fit has drifted by more than `DRIFT_PROMPTS`.

### Tests

- **A test that re-derives the rule is testing itself.** Drive the production
  function. Prove the test by RE-INTRODUCING the bug it was written for —
  **six tests in this repo passed with their fix deleted** until that was done.
- **A test must not depend on how much has been curated.** Only 15 images are
  published; a floor of "at least 20 facet values" fails against `docs/` and
  tells you nothing. Assert completeness against the computed answer instead.
- **Guard every loop with `assert checked >= N`**, or it passes by iterating
  zero times.

### Working in the browser

- **Measuring the thing you built is not the same as looking at the page.**
  Four layout bugs shipped in one session; each was caught only when reported.
  The numbers said the header got shorter, and it was still a wall. Take a
  screenshot.
- **A backgrounded tab does not fire lazy loading.** `document.visibilityState`
  is `"hidden"` while the page is driven remotely, so screenshots show unpainted
  tiles and look like a broken grid. Measure `naturalWidth` before believing a
  screenshot.


### Every published page must declare what in it was generated

`disclosure` is a closed vocabulary (`spec.DISCLOSURES`: summary / prose / images
/ code), **required to publish on every authored kind**. Declaring nothing
generated is `disclosure: []` — an explicit empty list, because **absent must
never mean "all human"**; omission would hand the site's strongest claim to every
page nobody thought about.

Two tests hold declarations to EVIDENCE rather than to intent, and they see
different things: `content/gallery/index.json`'s `source` field names the essay
each image was ingested from, and Midjourney's `<user>_<prompt>_<uuid>` download
filenames are evidence on their own — `forecazol` is not in the gallery and only
the second channel catches it. Adding generated work to a page without declaring
it fails the suite.

`notes/decisions.md` has why `summary` is a separate value from `prose`, and the
one thing no test can check.

## Pointers

| page | read before touching |
|---|---|
| `notes/gallery.md` | the gallery: ingest, embeddings, themes, naming, ordering |
| `notes/frontend.md` | `content/assets/gallery.js`, `design.py`, anything visual |
| `notes/decisions.md` | why the stack is what it is, and what was reversed |
| `notes/PLAN.md` | where things stand and what is next |
| `DEPLOY.md` | Cloudflare, the Worker, D1, the cutover |
| `notes/decisions.md` | why the stack is what it is — including the AI disclosure contract |
| `migrate/MIGRATION.md` | the WordPress capture and what it cost |
