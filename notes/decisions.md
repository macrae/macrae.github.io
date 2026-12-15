# Decisions

Why the stack is what it is, including the parts that were reversed. Each entry
is here because the alternative was considered and something decided against it.

## Static, committed, and the prune step

`docs/` is rendered HTML committed to the repository. Pushing is deploying.
Whatever deploys it must ship **the committed tree as-is**, never a tree it
builds itself, or the byte-diff gate is checking something nobody is served.
Both deploys honour that: GitHub Pages serves `docs/` from `main` directly, and
the Cloudflare job in CI runs `wrangler deploy` against `docs/` — after the
gate passes, with no build step of its own.

The build is `plan -> write -> prune`, and the prune step is the whole point.
CI rebuilds and asserts the tree is byte-identical — which only means anything
if a file that *stopped* being generated actually disappears. Without the
prune, the gate is blind to exactly the change it exists to catch.

Two things that gate needs and did not originally have:

- `git status --porcelain` alongside `git diff --exit-code`, because a diff is
  blind to untracked files.
- The entry point (`make site`), not a bare `python -m`, because otherwise the
  Makefile is the one thing nothing checks.

## Hosting: WordPress → Cloudflare, with GitHub Pages as a mirror

The first plan was GitHub Pages under the custom domain, switched on by
committing a `CNAME` file (`spec.CUSTOM_DOMAIN_LIVE`). It moved to Cloudflare
when the requirements grew past what static hosting answers: editing without a
commit, a real 404 status and redirects for old WordPress URLs, analytics
without a script, and — at the time — Mana Map's artifacts, which are now
gone (below). Cloudflare is also where the domain's DNS and, after the
cutover, its registration live, so the whole domain is in one account.

**The CNAME switch was deleted, not flipped.** This repository is the
account's GitHub *user site*, so a `CNAME` in it redirects `macrae.github.io`
and every project site under the account to the custom domain. Under Pages
hosting that was the goal; under Cloudflare hosting it would send every one of
those sites to a Worker with nothing to serve them. The validator now fails on
a CNAME instead of requiring one. `macrae.github.io` keeps serving `docs/` as
a mirror; every page's canonical tag names `seanmacrae.com`.

The shape chosen for editing (option A of two): **browser edits commit to
GitHub via the API**. It preserves history and keeps builds byte-identical,
where a database of page content would have made the repository a stale mirror
of the real site.

`DEPLOY.md` has the Worker, D1, and the cutover.

## Mana Map moved out, and took a subsystem with it

Mana Map was served from this origin at `/mana-map/`: `tools/assemble.py` merged
that repository's `viz/` and `manuals/` into a `dist/` tree beside `docs/`, and
the Worker served its 237 MiB of artifacts at `/mana-map/data/*` — the exact path
its hardcoded `../data/<file>` links already resolved to, so the whole workbench
changed hosts without one line of it changing. One artifact
(`synergy_graph.json`, 26.78 MiB) was over Cloudflare's 25 MiB per-asset cap, so
it shipped gzipped and the Worker decompressed it with a `DecompressionStream`,
because Workers strip `content-encoding` and hand the browser gzip bytes labelled
as JSON.

(December 2026: the subdomain described next was retired. It published the
whole repository, bench and deck data included. Mana Map is now a built,
audited card viewer at `/manamap/` on this domain, served by its own Worker;
see `DEPLOY.md`.)

All of it is deleted. **Mana Map is its own open-source repository on its own
subdomain** (`spec.MANAMAP_URL`), published by GitHub Pages from its repo root,
with a DNS-only record so Cloudflare passes it straight through —
where `viz/`, `data/` and `manuals/` are siblings again for free and neither
Cloudflare limit applies. What went with it: `assemble.py`, `sync_r2.py`, the
Worker's R2 and data routes, the R2 binding, and `dist/` as a concept. Cloudflare
now serves `docs/` directly, so **the bytes deployed are the bytes CI
byte-diffs**, with no derived tree in between that could disagree with either.

Two things that had to be handled rather than dropped:

- **The link was root-relative, and the validator was configured not to check
  it.** `/mana-map/` sat in an `EXTERNAL_REPO_PATHS` allowlist *precisely* so it
  would be skipped, so removing the assembly step would have 404'd the site's
  most prominent outbound link in silence. It is an absolute `https://` URL now,
  skipped by rule rather than by exception, and the allowlist is gone — every
  root-relative link is checked again. The weekly `links` job curls it for
  real and fails red if it does not answer 200 — the only thing that can catch
  it going dead. (For its first weeks that job could never run: it was gated on
  a `schedule` event the workflow did not subscribe to, and it could not fail
  anyway. It was the hand-off's only guard, and it was guarding nothing.)
- **`assemble.py` was enforcing Cloudflare's limits.** The 25 MiB per-asset cap
  and the 20,000-file limit moved into `sitegen.validate`, which `make deploy`
  depends on. A publishing run is the realistic way to breach either: the gallery
  holds ~560 kept images, and each published one becomes an asset.

## Dependencies, and the hermetic build

- **markdown-it-py, CommonMark-pinned**, over Python-Markdown or mistune.
- **A hand-written front-matter parser** rather than PyYAML — the schema is
  closed and small, and PyYAML would be a dependency bought for one feature.
- **Closed vocabularies** everywhere: categories, tags, page kinds, statuses,
  an HTML tag allowlist, reserved slugs. `spec.py` holds all of them.
- **`url_for` is the sole URL constructor.** No string concatenation of paths.

`make site` must be hermetic: no network, no numpy, no torch. A test AST-scans
`src/sitegen/` for banned imports.

**The embedding lives behind a separate interpreter, not an optional extra.**
An extra would make "no torch in the renderer's dependency graph" a claim about
which extras CI happens to install rather than a structural fact. The site venv
is 3.12 with no numpy; `gallery_embed.py` re-execs into a sibling project's
3.10 venv where the stack is already installed and the model already cached.
The `.npy` cache is the only thing the two halves share, and it is read on the
site side by a ~20-line stdlib parser so that clustering, naming and ordering
all run under `make test`.

## Determinism

The clustering writes into a committed file, so it must not drift between runs:

- **k-means++ seeded from a fixed constant**, fixed iteration count.
- **`device="cpu"` pinned** on the embedding. sentence-transformers picks MPS
  on this machine when given no device, and MPS and CPU kernels differ. The
  sibling project makes no cross-machine reproducibility claim and can afford
  not to; a file CI byte-diffs cannot.
- **`batch_size=1`**, so row *i* is a pure function of text *i* and an
  incremental run is bit-identical to a full one. `--verify` measures it, and
  had to be fixed itself: it compared fresh float64 against cached float32 and
  so could never report zero.

## Reversed

Kept because the measurement is the useful part.

**LDA for topic modelling.** Implemented, measured worse, and the first
explanation for *why* was wrong — see `notes/gallery.md`.

**HDBSCAN for clustering.** 99% pure and 43% of prompts unlabelled.

**A 40% naming presence gate.** Let `gameboy` through onto the wrong cluster.

**Scoring a medoid label by its rarest words.** The rarest word in a prompt is
usually an incidental detail.

**Truncating prompts to their opening 25 words** before embedding. Barely moved
separation; the boilerplate is not only at the end.

**Capping k to avoid tiny themes.** Made the whole gallery coarser to suppress
three fragments. They are absorbed into their nearest neighbour instead.

**Showing every facet value in the header.** Asked for, built, and a 587px
wall. The primary groups sit beside the title now and the rest folds.

**Similarity ordering as the grid's default.** Built, measured, shipped, and
then retired from the UI when one-per-prompt collapse made it redundant. The
`order` field and the walk are still computed and still tested; nothing renders
them.

## The AI disclosure is a field, not a paragraph

The About page promises that the essays are typed by hand and the generated work
is labelled. Kept only in prose, that is a promise a reader has to take on trust.

`disclosure` is a closed vocabulary in `spec.py` (`summary`, `prose`, `images`,
`code`) and is **required to publish on every authored kind** -- unlike `category`
and `tags`, which index writing only.

**Absent must never mean "all human".** Declaring nothing generated is written
`disclosure: []`, an explicit empty list that renders the strongest sentence on
the site. If omission defaulted to "written by hand", every page nobody thought
about would silently carry the biggest claim here. This is mana-map's rule --
*absent means ABSENT, never zero* -- applied to provenance.

**`summary` exists as a separate value, and that distinction was earned.** The
twelve migrated essays are the author's own words; their one-sentence summaries
were drafted in an earlier session (commit `b2ff3ef`: *"Summaries are mine and
meant to be rewritten; every other word is his."*) and render as the lede.
Collapsing that into `prose` would make eleven pages say "some of the prose here
was drafted by a model" about a blurb -- which is how a reader stops believing
any of it. Collapsing it into `[]` would be a false claim.

**The declaration is held to EVIDENCE, not to good intentions.** Two independent
channels, and they catch different things:

- `content/gallery/index.json` records the file each image was ingested *from*,
  so the repository already knows which essays hold generated work. That caught
  `explorations-in-gameboy-latent-space` (15 images).
- Midjourney names a download `<user>_<prompt>_<uuid>`, so a filename is evidence
  by itself. That caught `forecazol` (7 images), which is **not in the gallery at
  all** and which the first channel therefore cannot see.

Both were verified by deleting the declaration and watching the right test fail.
Nothing here was inferred from vibes: every other essay's media is comic scans,
screenshots, matplotlib figures or self-made animations, checked file by file.

**The gallery's sentence is derived, not asserted.** `gallery._provenance()`
computes it from the `collection` field on the records being rendered, so adding
photographs makes the page stop claiming everything was machine-generated instead
of leaving a stale sentence behind. A test adds a photograph and checks exactly
that.

One thing a test cannot see: whether a declaration is *honest* about prose. There
is no evidence channel for "a human typed this sentence", and there cannot be.
The field makes the claim explicit, attributable and versioned; it does not make
it self-proving.

## Testing

- **A test that re-derives the rule is testing itself.** Drive the production
  function, and prove the test by re-introducing the bug it was written for.
  **Six tests in this repo passed with their fix deleted** until that was done —
  including one that regex'd a module's *source* and matched the example inside
  a comment, and one whose fixture satisfied both the old and the new contract.
- **A test must not depend on how much has been curated.** When only 15 images
  were published, a floor of "at least 20 facet values" failed at 2 and said nothing;
  asserting *completeness* against the computed answer holds at any curation
  level.
- **Guard every loop with `assert checked >= N`.**
- **Verify unpiped.** `make test | tail -3` reports tail's exit code.

## Open source

Code MIT, content CC BY 4.0, in one `LICENSE` file — matching Mana Map's MIT.
The footer links that file rather than the license deed, because the
carve-outs are part of the answer: the comic book covers in the comic-book
essays are reproduced for analysis and are not the author's to license, and the
Midjourney images are offered only to the extent the author holds rights in them.
Before the footer said so, its bare `©` read as "all rights reserved".

## Still open

`notes/PLAN.md` is the live list. The two that cannot be undone: the WXR
export must be taken before WordPress goes, and Bluehost must not be cancelled
until the domain registration has moved (`DEPLOY.md`, phase 4).

## The October 2026 audit

A front-end review after the gallery went from 15 to 529 published images.
What it changed, and why, in the order it was done:

- **The nav no longer carries Mana Map.** It was the only coloured item in the
  row, so the loudest thing in the site's navigation was the way out of it, and
  on a phone it wrapped onto a second line alone. The departure styling stays;
  the hand-off lives on the landing-page card and the Projects page.
- **A theme has a slug and a label.** The slug is the data (filter value, URL
  fragment, the key `gallery_themes.py` renames); the label is what a reader
  sees, authored in `themes.json` under `labels`. Nineteen of twenty-five chips
  had read as medoid slugs (`betsy-braddock-yamato`). `--rename-only` applies
  renames without a refit, because naming is not a clustering decision.
- **Series and image pages read like the rest of the site.** A title cut on a
  word, the date in the essay format, the prompt in the serif as a caption,
  the facts in a labelled list, and the lightbox on the series page.
- **The tile is a wrapper, not a link.** The script had been appending a link
  and two buttons inside an `<a>`.
- **A type scale.** Twenty-two font sizes became four tokens.
- **The landing page has an h1, a standfirst, and six pictures**, chosen one
  per theme so the build stays byte-identical.
- **Projects has three entries.** ComicsNet and the gallery were projects in
  substance and filed as essays and a nav item respectively.

## The portfolio turn (December 2026)

The site stopped being a blog with a gallery and became a portfolio. Sean's
requirements (9 December 2026) rest on five principles, restated at the top of
`CLAUDE.md`. Three structural changes followed from them.

**One nav link.** Writing / Projects / Gallery / About became Work, which lists
every released piece, the gallery and the essays. `/writing/` and `/projects/`
redirect to it; `/projects/<slug>/` redirects to `/work/<slug>/`. Essays stay
at `/<slug>/` because those are WordPress permalinks with real inbound links.
The category pages still live at `/writing/<category>/` and the tags are
untouched: the taxonomy waits until the old posts have been sorted into keep,
rework and drop, since re-tagging a post that is about to go is wasted work.

**No About page, no byline.** The About page was written in Sean's own words
and was true; it also said where he lives, where he grew up and where he
studied, and its one-line bio printed under every essay. Principle 1 removes
all of it. `/about/` redirects home. The text is in git history, and its
section on AI is raw material for the standing piece `PROVENANCE_PIECE` waits
for. (The repository is public, so "removed from the site" is all this is.)

**No feed, no email link.** Visitors read and leave. `/feed/` used to redirect
for WordPress's subscribers; it is a 404 now, on purpose.

**A mark and its evidence are two fields.** `mark` is the one claim a reader
sees. `disclosure` already existed, already named which part of a page was
generated, and two tests already held it to the repository; replacing it with
the mark would have thrown away the only checks that do not rest on intent.
So the mark is new, `disclosure` stays underneath it, and the parser refuses a
pair that disagree.

**Summaries a model drafted are hidden, not deleted and not confessed.** The
alternatives were a qualifier on eleven essays ("Written without AI, summary
drafted with a model"), which reads as a mark arguing with itself, or marking
pre-LLM essays AI-assisted, which is false. Hiding costs the list rows and the
meta descriptions their sentence until Sean writes his own; the validator
notes each missing description.

**A piece is a directory, and that is the whole template.** Markdown already
passed raw HTML through, so "freeform" needed no new renderer: it needed the
essay's required keys lifted, a width option, and every file beside
`index.md` to ship. Pages of a piece exist for the novel and for reports
released in part; each has its own status and its own mark, and a piece does
not ship a staged page's files.

**Not done, deliberately:** the journal (no nav link until it has a post), the
landing page's portrait and recently-updated list, hosted private staging, and
the topic vocabulary.

### The gallery became one picture at random

Sean, 10 December 2026: a grid of every image "feels like AI slop"; nobody
wants to browse another person's Midjourney portfolio. The gallery is an
amuse-bouche instead: one image fills the page with its prompt and its tags,
the visitor can ask for another, and they can never see the whole collection,
search it, or choose where they go.

What that decided:

- **The server picks.** `make site` cannot be random and stay byte-identical,
  and a script choosing from a list would ship the list. The build writes a
  finished page per published image; the Worker returns one per request.
- **No addresses.** The URL is always `/gallery/`. About 700 per-image and
  series pages were removed and their addresses 301 to it. A picture cannot be
  linked, bookmarked or stepped from.
- **No count anywhere**, including the Work row. The size of the collection is
  part of what is withheld.
- **The landing strip of six thumbnails was removed**: six in a row is a small
  grid.
- **The grid was kept, privately.** Curation is clicking X on tiles in
  `make preview`; the themes and facets still feed the words under each
  picture.

What it does not do: hide anything from someone who reads the public
repository or the GitHub Pages mirror. The withholding is an editorial choice
about what the page offers, not access control.

## Content management is the repository (December 2026)

Sean asked for a way to edit and publish the writing himself. The answer is
not a CMS product and not a database: **the files under `content/` are the
content store, and everything else is a way of editing those files.**

- **Why not a database or a hosted CMS.** The site's guarantees (full history,
  byte-identical rebuild, a mirror that needs no server, a build that refuses
  an unmarked page) all come from content being files in git. A second store
  would make the repository a stale copy of the real site. An off-the-shelf
  git-based editor was considered and left as a later option: it can be
  pointed at the same files without undoing anything here.
- **Every visitor-facing sentence is content.** Fixed phrases moved out of
  Python into `content/site.toml`. The line drawn: words are content;
  addresses, navigation, the mark and category vocabularies are structure and
  stay in `spec.py`, where tests and the Worker hold copies.
- **CI is the publisher on `main`.** `docs/` stays committed (the mirror and
  the determinism gate need it), so CI renders and commits it after the
  checks pass and deploys that exact commit. Committing after the checks is
  deliberate: a refused edit reaches neither the domain nor the mirror. Other
  branches keep the strict "docs must match" gate.
- **Three ways in, one way out.** `make write` + `make publish` locally, a
  plain push, or `/admin` in a browser; all end in a commit on `main` that CI
  publishes. `make publish` refuses anything that is not content so that code
  never rides along with a typo fix.
- **The browser editor is deliberately small.** A text box over a closed list
  of files, a commit under the Access identity, and a report of what CI did.
  It holds a token that can write to the repository, so what it may touch is
  a short list of patterns in one function, tested against traversal.
- **What no tool does: the mark.** `make new` writes a page with no mark, and
  the editor reminds rather than decides. How a page was made is the
  author's statement.
- **Accepted costs.** Publishing takes a minute or two. CI writes to `main`,
  so a local clone must pull after a browser edit. Pictures, new pages and
  previews of unsaved text are local-only.

## Provenance marks suspended (11 December 2026)

Sean: "remove all the 'Written without AI' or AI tagging mechanisms ... I
will need to think about how to best handle those". The trigger was his own
edits: once he could rewrite a page from a browser, a mark set weeks earlier
by someone else was a claim nobody was keeping true.

Done as one switch, `spec.MARKS_SHOWN = False`, and not as a deletion:
nothing is shown, nothing is required, and every declaration already in the
files is kept, so whatever he decides next starts from what was recorded.
The summary flag still hides model-drafted summaries; showing eleven of them
overnight was not what he asked for. Principle 3 is suspended, not withdrawn.

## The landing page's opening is content (12 December 2026)

Sean brought a mock-up (a full-screen banner, a dictionary entry for
"portfolio") and asked that the assets be managed for later iteration. The
opening is therefore declared in `fragments/home.md` and drawn from
`content/assets/landing/`; the renderer knows keys, not pictures.

- The mock-up was dark only and loaded Google Fonts. His calls: follow the
  visitor's scheme, and the site's own fonts. The banner fades into
  `--sm-paper`, which is what makes one picture work in both.
- `intro: entry` styles plain markdown rather than taking structured fields
  or raw HTML, so the words stay editable from `/admin`.
- A phone photo carries GPS. Originals stay in `archive/`; the tool writes
  pixels only and a test reads what ships.
- The banner's alt text does not name the city (principle 1).

## No signature (12 December 2026)

The same mock-up work put Sean's handwritten signature on the landing page
in place of his printed name. It was live for a few hours. He had it taken
down the same day: a signature on a public page can be copied and used.
The asset, the key, the styles and the tool are removed, and a test refuses
the key. I had flagged the risk in one line of a long summary and built it
anyway; a signature, like an ID, should have been a question before it was
a feature.

## The emblem (12 December 2026)

In place of the signature Sean supplied a drawing of his own: a graffiti S
under a crown, "MacRae" as a tag beneath, and a copyright mark. "The closest
thing to my signature without being my signature." Three placements were
mocked up (beside the entry, centred in the sky, small in the header;
`archive/landing/emblem-three-layouts.png`). Beside the entry was built: it
reads as a maker's mark next to the definition and holds on a phone. In the
sky it fought the sun; in the header its hatching closed up.

## The gallery removed; Work becomes Pieces (12 December 2026)

Sean: "remove the mid-journey musings and that whole gallery, it's not worth
it. it feels AI slop, and I am trying to push away from that." Everything
went: the one-picture page, the 529 published images, the curation grid, the
ingest/embedding/theme tools, the index and the staged write-up about it.
`/gallery/` redirects home. The originals stay in `archive/` (gitignored).
The same day the page listing the work was renamed "Pieces", address included
(`/pieces/`; `/work/…` redirects, so no link breaks), and the header link became "Home".

## Every piece opens the same way (12 December 2026)

Sean asked to codify the CardBERT page's head for every piece's landing
page, and chose the shape: a new `subtitle:` (one line under the title) and
`summary:` as the abstract (a short paragraph under the date), both required
to publish; and a trail under the date on every piece with pages, ComicsNet
included, in place of the list at the foot. This reverses "Flexible, not
templated" for the head only; the body stays free. Chapters are not held to
it. The limits (15 and 60 words) are mine, set to fit the pieces as they
stood; change them in `spec.py`.


## The essays reworked, not rewritten (12 December 2026)

Sean asked for "the same treatment" essay by essay: extract the charts and
figures, replicate with precision, clean and organise. What that came to mean:
data that was a picture became data (tables, SVG drawn from the original
analysis), and the prose was kept his, tightened, with every number checked.
Checking found an error in every essay; the fixes are listed in
`notes/essays.md`. The figures are drawn by hand-run tools rather than the
build, so `make site` stays hermetic and the numbers stay reviewable in the
diff. One essay, GameBoy Latent Space, was mostly Midjourney grids: Sean chose
to archive it rather than clean it, the same rule as the gallery.

## Who he is, and Essays on its own (15 December 2026)

Sean is linking the site from LinkedIn, so someone sizing him up will arrive
and needs to know in seconds what this is. His line on personal detail moved:
anything already on his LinkedIn may be on the site (employer, titles, the Bay
Area); photos of him, his home or his family, his address and any signature
stay out. He wanted to lead as a person ("father, husband, born and raised in
the Bay Area", not "native", which he finds exclusive), with the profession
second, under the dictionary entry he likes. He also wants room for creative
writing and weekend projects with his kids, as pieces or essays; no
microblog. So the landing page became two plain sections, Pieces then Essays,
each saying what you are looking at; Essays got a page and a nav link
(`/writing/` redirects there); filters and "Recently updated" hide until they
have three rows each. ComicsNet and the COVID essay got a line dating them
(2020, at Change Healthcare, before ChatGPT). A Bluesky feed on the site is an
idea for later, not built. X is out.
