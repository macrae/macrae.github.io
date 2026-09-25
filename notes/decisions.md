# Decisions

Why the stack is what it is, including the parts that were reversed. Each entry
is here because the alternative was considered and something decided against it.

## Static, committed, and the prune step

`docs/` is rendered HTML committed to the repository. Pushing is deploying.
There is deliberately **no Actions deploy step**: GitHub Pages serves `docs/`
from `main` directly, and an Actions-based deploy would quietly take ownership
of the URL away from the committed tree, making the byte-diff gate meaningless.

The build is `plan -> write -> prune`, and the prune step is the whole point.
CI rebuilds and asserts the tree is byte-identical — which only means anything
if a file that *stopped* being generated actually disappears. Without the
prune, the gate is blind to exactly the change it exists to catch.

Two things that gate needs and did not originally have:

- `git status --porcelain` alongside `git diff --exit-code`, because a diff is
  blind to untracked files.
- The entry point (`make site`), not a bare `python -m`, because otherwise the
  Makefile is the one thing nothing checks.

## Hosting: WordPress → GitHub Pages → Cloudflare

Started as two GitHub Pages repos under one custom domain. Moved to Cloudflare
when the requirements grew past what static hosting answers: live queryable
data behind the visualisations, editing without a commit, and analytics.

The shape chosen (option A of two): **browser edits commit to GitHub via the
API**. It preserves history and keeps builds byte-identical, where a database
of page content would have made the repository a stale mirror of the real site.

`DEPLOY.md` has the Worker, D1, R2, and the one asset over Cloudflare's 25 MiB
per-asset cap — mana-map's `synergy_graph.json` at 26.78 MiB, which
`tools/assemble.py` stores gzipped and the Worker decompresses on the way out.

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

## Testing

- **A test that re-derives the rule is testing itself.** Drive the production
  function, and prove the test by re-introducing the bug it was written for.
  **Six tests in this repo passed with their fix deleted** until that was done —
  including one that regex'd a module's *source* and matched the example inside
  a comment, and one whose fixture satisfied both the old and the new contract.
- **A test must not depend on how much has been curated.** Only 15 images are
  published. A floor of "at least 20 facet values" failed at 2 and said nothing;
  asserting *completeness* against the computed answer holds at any curation
  level.
- **Guard every loop with `assert checked >= N`.**
- **Verify unpiped.** `make test | tail -3` reports tail's exit code.

## Still open

- **`seanmacrae.com` serves WordPress.** Everything here is reachable only at
  `macrae.github.io` until the cutover.
- **The WXR export does not exist.** The capture is thorough — 453 media
  originals, the API, the rendered HTML, a manifest — but only a logged-in
  wp-admin can produce a WXR, and it is unrecoverable once the account is gone.
- **15 of ~560 kept images are published.**
