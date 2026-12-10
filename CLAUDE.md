# CLAUDE.md — seanmacrae.com

**Sean's portfolio: a hand-built static site**, with freeform pieces, twelve
essays migrated from WordPress, and a gallery of ~2,400 Midjourney images with
embedding-clustered themes. Python 3.12, no framework. `content/` is the
source; `docs/` is the rendered output and is **committed** — pushing to `main`
is deploying, to Cloudflare (the domain) and GitHub Pages (`macrae.github.io`,
a mirror). A small Worker in `worker/` sits in front of the static files. Mana
Map is a separate repo at its own subdomain; this site only links to it. Open
source: MIT code, CC BY 4.0 content (`LICENSE`).

**The domain is on Cloudflare and serves this site.** Hosting and the
registration both moved there from Bluehost in late 2026; nothing serves
WordPress any more.

## What the site is for

Five principles, from Sean's requirements of December 2026. They decide
arguments about what to build:

1. **The work speaks for itself.** No About page, biography, byline, résumé.
   Nothing on the site says where he lives, his age, schools or employers.
2. **No slop.** Nothing is published to fill space: no empty index, no
   placeholder page, no nav link to "Nothing here yet".
3. **Say how it was made.** Every item carries one provenance mark, with its
   title.
4. **Flexible, not templated.** A piece takes the shape that suits it. No
   required sections, no status labels.
5. **Look and leave.** No comments, contact form, `mailto:`, feed or
   newsletter. A test refuses them.

## Layout

```
content/              THE SOURCE. Authored markdown + the gallery's data.
  posts/<slug>/index.md + media/     12 essays migrated from WordPress
  work/<slug>/index.md + anything    PIECES. Freeform; every file beside
                                     index.md ships with the page
  work/<slug>/<page>/index.md        a page of a piece (chapter), own status
  fragments/home.md   the landing page's words, its mark, and `featured:`
  assets/gallery.js   the only client-side JavaScript on the site
  gallery/
    index.json        EVERY image: id, file, thumb, w/h, prompt, job_id,
                      parameters, status, theme, order, tags, collection, date
    facets.json       AUTHORED lexicon: which words mean which facet
    themes.json       AUTHORED renames for auto-generated theme slugs
    themes-auto.json  GENERATED naming brief + what each fit saw
    images/           webp thumbnails (720px wide) + published full sizes
docs/                 THE RENDERED SITE, committed. `make site` writes it.
src/sitegen/          the renderer (~3,700 lines, stdlib + markdown-it-py)
  spec.py             ALL constants: URLs, nav, page kinds, REDIRECTS, marks,
                      categories, tags, statuses, reserved slugs, LICENSE_URL
  build.py            plan -> write -> prune. The prune step is the gate.
  content.py          load authored markdown into a corpus
  frontmatter.py      hand-written parser (no PyYAML)
  markdown.py         markdown-it-py, CommonMark-pinned
  render.py, chrome.py, design.py    page shell, the whole stylesheet
  gallery.py          the gallery page, series pages, per-image pages
  facets.py           field / derived / lexicon facets
  validate.py, sitemap.py
tools/                HAND-RUN. None of these are part of `make site`.
  gallery_ingest.py   Midjourney export -> index.json + thumbnails
  gallery_embed.py    THE ONLY FILE NEEDING TORCH. Re-execs into mana-map's venv
  gallery_vectors.py  stdlib .npy reader; the boundary between the two halves
  gallery_themes.py   clustering, naming, ordering (stdlib only)
  gallery_index.py    merge-safe writes to index.json
  gallery_publish.py  bulk status changes by facet
  curate.py           local server: the X button that archives an image
worker/               the Cloudflare Worker in front of docs/ (JavaScript)
  src/index.js        routing, directory indexes, 404 status, the 301s (MOVED)
  src/admin.js, access.js   /admin: browser edits -> GitHub API, behind Access
  src/api.js, ../schema.sql /api: read-only D1. Nothing calls it yet.
wrangler.toml         Cloudflare config: custom domains, assets = docs/, D1
migrate/              One-shot WordPress capture. NETWORKED; never in CI.
  fetch_wp.py         the ONLY module that touches the network
  convert.py          reads archive/, never the network
  media.py            archive/media-original -> optimised post media
  review.py           side-by-side review page for the migrated posts
  MIGRATION.md        what was found, decided, and where the archive lives
archive/              GITIGNORED, ~2.8 GB. The capture, the Midjourney
                      originals, the embedding cache. The only copy.
notes/                the long-form record; read the one that covers your work
tests/                pytest; `make test`
.github/workflows/site.yml   the gate, the Cloudflare deploy, weekly link check
```

## Commands

```bash
make setup            # .venv + install
make site             # content/ -> docs/     <-- THE GATE TARGET
make validate         # check the rendered tree
make test             # the suite
make check            # site + validate + test. Run before pushing.
make preview          # EVERYTHING incl. staged, to preview/. Never deployed.
make serve            # serve docs/ with a plain file server
make dev              # serve docs/ through the real Worker (wrangler dev)

.venv/bin/python tools/curate.py 8091     # the curation UI. USE THIS PORT.
make themes           # re-cluster from prompt embeddings (hand-run)
make themes-report    # how on-topic each theme is. Run BEFORE and AFTER.
make thumbs           # rewrite every thumbnail at the current THUMB_WIDTH
make deploy           # Cloudflare (needs `npx wrangler login`); CI does this on push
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

### Hosting

- **Never put a `CNAME` file in `docs/`, and never set a custom domain in this
  repo's Pages settings.** This repo is the `macrae` user site; a CNAME makes
  GitHub redirect `macrae.github.io` *and every project site under it* to
  `seanmacrae.com`, which Cloudflare serves. The validator fails on one and the
  prune deletes one. (It used to be a `CUSTOM_DOMAIN_LIVE` switch, from when
  the plan was to point the domain at GitHub Pages.)
- **Mana Map's DNS record is DNS-only (grey cloud).** It is a pass-through to
  GitHub Pages, which needs to issue its own certificate.
- **`spec.MANAMAP_URL` has a copy in `worker/src/index.js`** (the `/mana-map`
  redirect) and one in the Mana Map piece. Tests hold both to the constant.
- **A moved address is a row in `spec.REDIRECTS` AND in the Worker's `MOVED`
  table.** A test holds the two together, and `build.refuse_shadowed` fails the
  build on any page written under a redirected path: the Worker answers the
  redirect before it looks for a file, so that page would be unreachable.
  `/writing/` is `exact` because the category pages still live beneath it.
- **`make serve` is not what production does.** It is a plain file server; the
  Worker adds redirects and the 404 status. `make dev` runs the Worker.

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
- **A test must not depend on how much has been curated.** When only 15 images
  were published, a floor of "at least 20 facet values" failed against `docs/` and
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


### Every published item carries a provenance mark

`mark` is a closed vocabulary (`spec.MARKS`), **required to publish on every
authored kind**, and rendered directly under the title by `chrome.mark()`:

| `mark` | shows as | means |
|---|---|---|
| `typewritten` | Typewritten | on a typewriter; no spell-check, no AI |
| `no-ai` | Written without AI | no language model involved |
| `ai-assisted` | AI-assisted | his content; a model helped; he read every word |
| `ai-generated` | AI-generated | made by a model from his prompt, prompt shown |

**Absent must never mean "all human".** There is no default and no
inheritance: a chapter declares its own mark, and so does the landing page's
introduction.

`disclosure` (`spec.DISCLOSURES`: summary / prose / images / code) is still
required, as the **evidence under the mark**, and the parser refuses a pair
that disagree: `prose` listed means `mark: ai-assisted`, and the reverse.
`images` and `code` add a qualifier after the mark ("Written without AI,
images AI-generated").

**A summary flagged `summary` is rendered NOWHERE** — not as the lede, not in a
list, not in `<meta name="description">`. The eleven migrated essays are
Sean's words with model-drafted summaries; showing one under "Written without
AI" would make the mark false on its first line. Every use goes through
`render.shown_summary()`. When he writes a summary himself, he removes the flag
and it appears.

`ai-generated` is refused on authored pages (`spec.AUTHORED_MARKS`): the mark
promises the prompt and the tool, and front matter cannot hold either. The
gallery can, and is the only place it appears.

Two tests hold declarations to EVIDENCE rather than to intent: the gallery
index's `source` field names the essay each image was ingested from, and
Midjourney's `<user>_<prompt>_<uuid>` download filenames are evidence on their
own. Adding generated work to a page without declaring it fails the suite.

`spec.PROVENANCE_PIECE` is `None` until Sean writes the standing piece on how
the site uses AI; set it to that piece's slug and every mark links there.

### Pieces

- **A piece ships every file beside its `index.md`**; an essay ships only
  `fig/ js/ data/ media/`. Do not leave notes or drafts in a piece directory.
- **A piece does NOT ship its pages' directories.** Each page (chapter) ships
  its own files when it is released. Without that, a staged chapter's pictures
  would be on the server for anyone who guessed the path. A test holds it.
- **A piece requires title, slug, date, status, mark, disclosure and nothing
  else.** `layout: prose | wide | full`. Raw HTML passes through markdown.
- **Journal is not built.** It joins the nav with its first post, not before.

## Pointers

| page | read before touching |
|---|---|
| `notes/gallery.md` | the gallery: ingest, embeddings, themes, naming, ordering |
| `notes/frontend.md` | `content/assets/gallery.js`, `design.py`, anything visual |
| `notes/decisions.md` | why the stack is what it is, what was reversed, the provenance contract, the portfolio turn |
| `notes/PLAN.md` | where things stand and what is next |
| `DEPLOY.md` | hosting, the Worker, and the Bluehost → Cloudflare cutover runbook |
| `migrate/MIGRATION.md` | the WordPress capture and what it cost |
