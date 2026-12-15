# Reworking an old essay

The record of the December 2026 pass over the migrated essays and the
ComicsNet chapters, and the recipe it settled into. Read this before touching
any essay or chapter that still carries 2020 screenshots.

## What Sean asked for

"Extract the charts, the figures … if you replicate anything, do it with
precision. Clean and organize the content." Applied one essay at a time, in
this order, each reported and pushed only on his word:

| essay | commit | what it became |
|---|---|---|
| Koch's Snowflake | c4497d8e | six screen recordings → one looping GIF (light + dark) drawn from the construction (`tools/koch_gif.py`); screenshots → SVG (`tools/koch_figures.py`); INSERT/TODO notes replaced by the actual working (geometric series over N + 1 terms, Cauchy definition, perimeter → ∞) |
| Inverse Modeling COVID-19 | 84cc8c44 | ten ggplot screenshots → nine SVG charts drawn from the original analysis (`tools/covid_figures.py`, `tools/covid_session.json`); prose corrected to what the code did |
| Hyperreality: A Primer | 7c66233a | one drawn map/territory figure; three film clips kept, captioned and credited; four factual errors fixed |
| Explorations in GameBoy Latent Space | 5f5df549 | **archived**: eleven grids of Midjourney pictures and two paragraphs. Sean's rule: an essay made mostly of generated images is archived, not cleaned up |
| ComicsNet (four chapters) | a529c1e2 | tables, five SVG figures (`tools/comicsnet_figures.py`), cut galleries, four corrected claims |
| The Next NFL City (new, 15 Dec 2026) | — | a small-data essay on public data: Forbes 2026 values, Census, BEA, ACS. `tools/nfl_data.py` → `nfl_model.py` → `nfl_figures.py`; the essay ships `data/`. Published as a placeholder: Sean will refactor and rewrite it himself |
| Sphere Packing (new, 15 Dec 2026) | — | written from a March 2009 Keynote deck Sean found (not in the repo); dated 2009 at his word, `updated:` today; six SVG figures (`tools/sphere_figures.py`); portraits and stock photos left out; his argument shown, then where it falls short |

Every published essay and chapter has now had the pass. The other four essays
were already `status: archived`.

## The recipe

1. **Read every image before deciding anything.** Sort each one:
   - a *table* in a screenshot → a markdown table, transcribed exactly
     (keep the original precision; `0.263187`, not `0.26`);
   - a *chart* → inline SVG in the page's colours, from the real data if it
     can be found, traced from the picture if not (and say so in the caption);
   - a *diagram from a paper* → redrawn with its sizes, credited in the caption;
   - a *grid of pictures* → cut into separate images in an `.sm-gallery`, each
     with its own alt text and caption;
   - a *photo, cover, or film clip* → kept, with alt text and a caption naming
     the source;
   - a *screenshot of a website* → kept as one, framed (`.sm-screenshot`).
2. **Find the source data.** Sean's 2020 repositories are public on GitHub
   (`macrae/coronavirus`, `macrae/comics-net`, …); `gh api` reads them. Check
   whether they match the screenshots: the COVID repo did (its saved R session
   held the MCMC samples), the comics-net notebooks did NOT (different runs),
   so there the screenshots are the record.
3. **Verify every number the prose states** against the source. This pass
   found an error in every essay (below). Correct the claim, never the data.
4. **Write the figure tool**, `tools/<essay>_figures.py`: stdlib only, hand-run,
   prints each figure, `--write` swaps it in between markers. Put the
   provenance of every number in its docstring.
5. **Edit the prose** in his voice (the `tone` skill): tighter, parallel lists,
   no new claims. When the prose is edited the front matter becomes
   `disclosure: [summary, prose]`, `mark: ai-assisted`, and `updated:` is the
   day.
6. **`git rm` every replaced file.** Check nothing is orphaned:
   `for f in media/*; do grep -q "$(basename $f)" index.md || echo $f; done`.
7. **`make preview`, then screenshot every figure in light AND dark**, and
   each full page in dark (where a white rectangle shows worst). Fix what you
   see; the numbers never told us about an overlapping label.
8. **`make check` unpiped**, report to Sean with the corrections listed first,
   and ask before pushing.

## Corrections found (examples of what to look for)

- **COVID:** contact rate was 5–10 a day, not 7–10; the sensitivity run was at
  the starting guess, not the fit; the code ran 62 days on a log scale with
  5,000 MCMC steps; two notations for one parameter.
- **Hyperreality:** The Truman Show is 1998, not 2002; a quote put in
  Baudrillard's mouth that is not his; Turkle's hopeful view is her early
  work; The Office (US) year.
- **ComicsNet:** "the precision is garbage" was backwards: the problem is
  recall (Batman on 991 validation covers, named on 18, right on 18 of the 20
  times it named him). The figure captioned "Resnet34 Arcitecture" was a
  Residual Attention U-Net from another paper. The pets benchmark range was
  40–59% on the 37-breed task, not 50–60% (Parkhi et al. 2012, Table 4). The
  restoration text had input and target on the wrong sides.
- **Koch:** an unfinished proof and INSERT/TODO placeholders in published text.
- **Sphere Packing (the 2009 deck):** `sin(π/14)` where `sin(π/7)` gives the
  slide's own 1.002 Dx; the closing bound T ≥ n·0.866 Dx² is false for small n
  (it holds per point in the limit); the argument assumes each point owns a
  regular hexagon, which is the thing to prove. The essay says all three.

## Drawing figures

- **Shared helpers live in `tools/covid_figures.py`**: `Plot` (`grid`, `line`,
  `band`, `dots`, `specks`), `svg`, `text`, `f`, `num`, `kde`. Import them;
  `comicsnet_figures.py` shows how.
- **Colours are classes, never hex.** `figure.sm-diagram.sm-chart` wraps the
  SVG; series use `sm-d-series sm-d-c1..c4` (accent, depart, faint ink, soft
  accent), labels use `text.sm-d-key` in the same class so the label is the
  legend. The full set is in `design.py` under "A drawn diagram".
- **A custom property must start its own line in `design.py`.** The validator
  counts `--sm-…:` definitions at line start only; `.x { --sm-d-c: … }` on one
  line failed with "used but never defined".
- **Markers:** `<!-- prefix:name -->` then `<svg>…</svg>` inside the figure.
  Before the first `--write`, a placeholder `<svg>\n</svg>` is enough.
- **Fixed-column galleries:** `.sm-gallery.sm-cols-2|3`, header cells as
  `<p class="sm-col-head">`. Used for input / prediction / actual.
- **Tracing a chart** (when the data is gone): locate the panel's pixel box
  and the axis limits, mask each curve by colour, blank the legend first, take
  one point per pixel column. `tools/comicsnet_traced.json` records how.
- **Cutting a grid of pictures:** automatic cell detection fails on
  white-topped covers; fixed coordinates measured once are faster.
- **Check orientation by eye.** The high-reser pair was cut the wrong way
  round and only a side-by-side render caught it.

- **A Keynote '09 deck** (`.key` that is a zip with `index.apxl`): slide text
  is the `<sf:p>` elements of `index.apxl`, per `<key:slide>`; the drawings
  are `.pict` files that `sips` converts. Keynote's own PDF export (`osascript`,
  on a copy) drops most of the picts, so read both.
- **The page's maths renderer does not know `\,` or `\%`.** It prints a
  comma and drops the sign. Leave thin spaces out and put percentages in the
  prose.

## Gotchas this pass cost

- **The site's venv has Pillow, no numpy.** Image and data work ran in a
  scratch venv (`numpy scipy rdata pillow pypdf`); only the drawing step must
  run on `.venv`.
- **R isn't installed and `brew install` may be refused.** `.RData` reads in
  Python with `rdata` plus a lenient type shim (`covid_figures._session`):
  skip the 7-byte header, map unknown bytecode types instead of failing.
- **A scratch file named after a stdlib module breaks imports.** `inspect.py`
  in the working directory broke Playwright. Keep scripts in their own folder.
- **Playwright lives in `~/mana-map/.venv`** (read-only to us: do not install
  into it). Force `loading=eager` on images before a full-page screenshot.
- **Don't guess facts into alt text.** Issue numbers read off a thumbnail
  were wrong; describe what is visible instead.
- **The stylesheet's hash is in every page**, so a design.py change shows as
  ~25 changed files in `docs/`. That is expected, not a leak.

## What next (recommendations)

- **Fambam, Mana Map and CardBERT** have not had this pass. Mana Map's body
  describes more than `/manamap/` opens (`notes/PLAN.md`).
- **A shared `tools/figures.py`.** Three tools now import chart helpers from
  `covid_figures.py`; move `Plot`, `svg`, `text` into a module of their own
  the next time one is written, and add a test that each figure tool's
  `--write` is idempotent against the committed page.
- **A test for orphaned media**: every file in a `media/` folder is referenced
  by its page. It was checked by hand each time.
- **Alt text is still a list** (`notes/alt-text-review.md`); the essays done
  here cleared their rows.
