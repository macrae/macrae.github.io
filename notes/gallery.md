# The gallery

> **December 2026: the public gallery is one picture at random.** Everything
> below describes the grid, the themes and the clustering, which are now the
> PRIVATE curation tool (`make preview`, `tools/curate.py`) and are not
> deployed. A visitor gets one image, its prompt, its theme and lexicon words
> as plain text, and "Another". The build writes a page per published image
> under `gallery/_one/`; the Worker picks one per request. The rules are in
> `CLAUDE.md` ("The gallery") and the reasoning in `notes/decisions.md`.

~2,400 Midjourney images, their topics derived from the text of their own
prompts. This is the record of how that was built, what was measured, and what
was tried and reverted. Every number here came from a run, not an estimate.

## The unit is the prompt, not the image

```
2,431 image records
  ~560 kept (published + staged)
  ~220 DISTINCT prompts behind them
```

Re-running a prompt is how this archive was made: the same words, a different
seed. So the unit that means something is the **prompt**, and a theme is a
property of the prompt. Clustering runs over ~220 points rather than ~560,
which is a far better-conditioned problem, and every take of a prompt carries
the same theme by construction rather than by coincidence. `gallery.series_of()`
is the one definition of that key, imported by both halves of the pipeline.

## Why TF-IDF failed, with numbers

The first implementation was TF-IDF plus spherical k-means over prompt text.
Measured by asking whether a theme's members actually mention the thing the
theme is named after:

```
x-men 92%   star-wars 87%   frazetta 78%   ducks 62%   piggies 52%
GAME-BOY 28%   picasso 18%   nintendo 17%        image-weighted: 55.3%
```

`game-boy` contained *"mitochondria ocean by salvador dali"*. The cause is
structural, not a tuning problem: the median prompt is 29 words and 828 of them
have fewer than ten usable terms after stop-words, so a TF-IDF row is
near-empty, near-orthogonal to everything, and its nearest centroid is close to
arbitrary. Raising k split the big bags and did nothing for the small ones.

**LDA was implemented and measured worse**, for the same reason — it infers a
per-document topic *mixture*, and sixteen median tokens is not enough evidence
for a mixture. The first explanation offered was that shared style boilerplate
dominated its topics; that was **wrong**, and the measurement said so:
tightening `max_df` from 0.6 to 0.10 changed the vocabulary by fourteen terms
and improved nothing.

## Embeddings, and which clustering

Embedding the distinct prompts with `all-MiniLM-L6-v2` (CPU, ~8s) gives
neighbours that share no words:

```
"mitochondria ocean by salvador dali"  ->  0.441 volcanic RNA by pablo picasso
"gameboy by black and decker"          ->  0.798 gameboy by dewalt
```

Three algorithms over the same vectors, scoring the GameBoy cluster:

| method | clusters | noise | on-topic |
|---|---:|---:|---|
| TF-IDF k-means (was) | 30 | — | 28% |
| HDBSCAN `min_cluster_size=4` | 8 | **144/336** | 99% |
| HDBSCAN `min_cluster_size=6, 8` | 1 | — | 6% (collapsed) |
| **k-means k=24 / k=30** | 24 / 30 | 0 | **100%** |
| k-means k=40 | 40 | 0 | 87% |

HDBSCAN's clusters are beautiful and it refuses to place 43% of the prompts —
which for a gallery means 43% of images with no theme to browse by. Mana Map
reached the same verdict at the same scale and wrote it down: *at 71 points it
labels most of the deck noise, which on a printed page is a map with a hole in
it.*

## The boilerplate problem, and the fix that doubled separation

Clusters still grouped by **how a prompt was written** rather than what it
depicts — one 80-image theme held 43 different X-Men characters, and an Art
Deco butterfly sat beside a 35mm room. The cause, measured:

```
'hyper-realistic pop comiccore cinematic'   in 116 of 394 distinct prompts
'a medium shot of'                          in  74
'in the style of'                           in  27
```

Nearly a third of prompts end in the same style suffix. In a 29-word prompt
that is a third of the text, so `A medium shot of Storm from the X-men: Hyper-
realistic pop, comiccore` and the same line with *Apocalypse* differ by one
word in twelve.

Stripping it before embedding, scored on two independent probes — 48 prompts
naming exactly one X-Men character, and 95 naming one of ten subjects (Game
Boys, solarpunk, piggies, Bierstadt, Frazetta, Star Wars, hammam, ducks,
cottages, Tim Jacobus) — as mean same-label similarity minus mean
different-label:

```
min_df   phrases   x-men sep   subject sep
raw          0       0.168       0.314
0.04         5       0.254       0.300
0.10-0.16    3       0.322       0.307     <- plateau; 0.12 taken
0.20         1       0.229       0.307
```

**Nearly double on the template-dominated clusters, flat on the rest.** That
flatness is what says it is not overfitted to the X-Men.

Two things that did not work:

- **Truncating to the opening 25 words** barely moved it (0.145). The
  boilerplate is not simply at the end.
- **Matching phrases against the raw string** silently did almost nothing —
  the corpus writes "Hyper-realistic pop, comiccore" *with commas* and the
  phrase has none. Token-level matching is the difference between 0.146 and
  0.291.

The cache stores **both texts**: `prompts` is what naming reads, `embedded` is
what the model read. Stripping `from the x-men` from the naming text would make
it impossible to name the X-Men themes after the X-Men.

## Choosing k

Mana Map's balance bound — grow k until no cluster holds more than a share of
the points — **cannot choose k here**, and the sweep says so: this corpus is
already balanced at k=12, where the largest theme holds 17.5%. Their bound
exists for a cluster that swallows the map; the embedding space does not
produce one. It stays as a constraint because it costs nothing.

The selector is **nameable coverage**: the share of images in a theme that some
term is genuinely characteristic of. A theme nobody can name after a word most
of its members contain is a theme that is still too coarse, which is the
reported complaint in one sentence.

Two corrections to that, both from failures:

- **It must measure the clustering, not the labels.** Tightening the naming
  rules once made every k look worse, the objective changed shape, and k fell
  33 → 22 — the whole gallery got coarser as a side effect of a rule about
  presentation. `name_clusters(strict=…)` separates the two.
- **Tiny themes are absorbed, not avoided.** Capping k to prevent themes below
  `facets.MIN_MEMBERS` made the entire gallery coarser to suppress three
  fragments of one or two images. `absorb_tiny` folds each into its nearest
  surviving centroid instead, smallest first, ties on index.

## Naming

The evidence for how to name came from the tool's own output. Every name a
person would actually have chosen was a **proper noun** — `albert-bierstadt`,
`rube-goldberg`, `betsy-braddock`, `keanu-reeves`, `alphonse-mucha` — and
several of those came from the *medoid fallback* rather than the term scorer,
which had called the same clusters `painting`, `sword`, `grenade` and `wars`.

The rules, each earned:

- **Presence gate.** A name is only emitted if ≥60% of the theme's prompts
  contain it. Purity constructs the name instead of merely checking it, so a
  `game-boy` at 28% is unreachable. Lowering it to 40% to let `gameboy` through
  was **measured and reverted**: it put the word on the wrong cluster (48%
  on-topic, holding beer cans and a thug pig) while the real Game Boy cluster
  sat at 79% under a fallback name.
- **Spread, not frequency, tells boilerplate from a subject.** Both are common.
  `hyper-realistic pop` is characteristic of six clusters; `gameboy` of one.
  Counted **per word**, because `storm comiccore` otherwise smuggles the
  boilerplate in on a bigram's coat-tails.
- **A capitalised PAIR outscores a common word.** Pairs only — `Wars` and
  `Grenade` are common nouns that happened to be capitalised.
- **A lone common word cannot name a cluster at all.** The medoid keeps it.
- **The medoid label uses its OPENING words.** Scoring its rarest terms was
  tried and reverted: the rarest word in a prompt is usually an incidental
  detail, so Rube Goldberg became `antenna-strings-barbells-ink`.

**Half the clusters cannot be named from a shared word, and that is the
embedding working.** One holds beer-can grenades, a knolling of locks, a Tesla
coil, a medical robot, a solarpunk fashion model and a watch advertisement —
one real idea, *intricate manufactured contraptions*, whose commonest single
term covers 23% of it. Refusing to name it is correct; the medoid label tells
the author what to call it. Renames live in `themes.json` and survive every
refit.

## What a theme cannot be

A theme is a **partition** — one per image — so overlapping concepts cannot be
themes:

```
japanese   60 images across 4 themes
swords     50 images across 5 themes
armour     19 images across 3 themes
```

"Betsy Braddock as Yamato Takeru" is japanese *and* sword *and* x-men at once.
That is what the **lexicon facets** are for (`content/gallery/facets.json`),
where an image can carry several, with `!`-prefixed exclusions for the cases
where the word is right and the sense is wrong (`!vampire hunter` keeps Blade
the character out of blades).

## Images

- **Sources are what they are.** 393 images are genuinely 256×256 — early
  Midjourney grid quadrants. Every file in the 2.6 GB capture was checked
  against its job UUID: **zero** have a larger original. Nothing was degraded
  by the pipeline.
- **Never display an image larger than it is.** A tile is capped at its own
  width when that is under `CELL_MAX_PX`, with an **explicit** inline width —
  a `max-width` plus an auto margin made every tile 0px wide.
- **Thumbnails are sized by WIDTH, not the long edge.** The grid constrains
  width; capping the long edge at 720 left a portrait 928×1232 image only 542px
  wide against the 596 a ~300px cell needs at 2×. Measured after: ratio 1.21.
- **There is a 512px floor on publishing.** Nothing stopped a 256px image
  reaching the live tree before; that the published set was all 1024px was luck.

## Running it

```bash
make themes-report                       # the baseline. Run it BEFORE.
python tools/gallery_embed.py            # re-execs into mana-map's venv
python tools/gallery_themes.py --sweep   # the k table
make themes                              # fit and write
# rename what reads badly in content/gallery/themes.json, then re-run
make themes-report                       # the comparison
```

`--report` scores only themes the tool **named**; a medoid label is a label,
not a claim, and scoring it as though it were a name once made a refit look
like a regression (82% → 60%) when nothing had got worse.

**Read the two numbers together.** Purity is measured over named themes only,
so it moves when the NAMING rules change, not just the clustering — after the
proper-noun rules landed, 19 of 25 themes carry a label rather than a name and
the figure covers the six that do. A high purity over few themes and a lower
one over many are not comparable. The stable comparison is a probe: a theme
named `game-boy` was 28% Game Boys under TF-IDF and is 100% under embeddings.
