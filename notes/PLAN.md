# Where things stand

Read this second, after `CLAUDE.md`. Updated 2026-12-12.

## State

```
site        built, validated, tests green; a push to main deploys
            seanmacrae.com serves it from Cloudflare (hosting and registrar)
            macrae.github.io is a mirror

shape       a portfolio since December 2026: Home and Pieces in the nav.
            See "The portfolio turn" in notes/decisions.md.

pieces      3 under /pieces/ (source content/work/): mana-map (with the
            CardBERT chapter), comics-classifier (4 chapters), fambam
essays      3 published (Koch's Snowflake, Inverse Modeling COVID-19,
            Hyperreality), 4 archived; permalinks intact. Sphere Packing
            (new, from a 2009 deck) is staged until Sean has read it
rework      every published essay and the ComicsNet chapters reworked
            12 December 2026: screenshots -> tables and drawn SVG, numbers
            checked against the source, errors corrected. notes/essays.md
gallery     REMOVED 12 December 2026; entries below that mention it,
            Midjourney Musings or themes are history
journal     not built
```

## Next, in the order I'd suggest

1. **Give Fambam, Mana Map and CardBERT the essay pass** (`notes/essays.md`):
   their figures, their claims, and Mana Map's body against what `/manamap/`
   actually opens.
2. **Four alt texts** (`notes/alt-text-review.md`), all in ComicsNet.
3. **Pull the chart helpers into `tools/figures.py`** and test each figure
   tool's `--write` is idempotent against the committed page; add a test that
   every file in a `media/` folder is referenced. Both were hand checks this
   time.
4. **The standing piece on how the site uses AI**, if Sean wants marks back:
   every reworked essay is now honestly `ai-assisted`, which is the case for
   the marks being worth showing.

## The portfolio roadmap

From Sean's requirements. Steps 1 and the structural half of 2 are done.

1. Requirements. Done.
2. Design skeleton. **Navigation, provenance marks, the freeform piece kind
   and the landing page's structure are built**: a portrait slot, the
   paragraph, hand-set featured work, and a recently-updated list with
   word-sized graphics (`make activity`). Still open: the portrait itself,
   whether the paragraph sits over it, visual direction, and the decisions
   listed below.
3. Foundation: hosted private staging; the old posts sorted.
4. Launch: landing page with portrait and paragraph; ManaMap as the lead piece.
5. Journal: the post format and the capture pipeline.
6. The Vampire of Cabo San Jose, in parts (pages of a piece are ready for it).
7. Self-hosted model.

### Waiting on Sean

- **The landing paragraph** uses "card embeddings" and "latent space of
  diffusion models"; the requirements ask for no jargon there.
- **ComicsNet is one piece with four chapters** (`content/work/comics-classifier/`:
  motivation, scraping, classification, restoration), moved from four essays;
  their old addresses redirect. Reworked 12 December 2026 (`notes/essays.md`):
  the pets figures, the ResNet figure and the precision/recall claim are
  corrected, and the borrowed diagrams are redrawn with credit. Still open:
  credit for about 40 covers, and the named comic shop in chapters 1 and 3.
- **Fambam the First** (`content/work/fambam/`) is published, with
  `mechanics/` and `making/`, at Sean's word of 11 December 2026 (principle 1's
  one exception). Its prose has not had the essay pass.
- **Editing without Claude is live** (11 December 2026). On `main`:
  `content/site.toml`, `make write` / `publish` / `new`, `EDITING.md`, CI that
  renders and deploys, and `/admin` behind Cloudflare Access (team
  `orange-bar-c0b5`; the Worker secret `GITHUB_TOKEN` expires 11 March 2027).
  Verified for real: a push to main deploys; `/admin` sends anyone unsigned to
  the sign-in; a save from `/admin` (49b8e75, the landing words) was
  rendered and committed by CI (4898eaa), deployed, and reached the Pages
  mirror too. That first save was REPORTED as refused while it was live: the
  editor read GitHub's cancelled Pages run as the verdict. Fixed, with a test.
- **The Mana Map piece describes more than the link opens.** Its body is
  about the workbench (decks, the simulator, measurements); what is public at
  `/manamap/` is the card map. The link card was reworded to match; the body
  is his.
- **The standing piece on how the site uses AI.** Write it as a piece, then set
  `spec.PROVENANCE_PIECE` to its slug.
- **Summaries.** An essay's is hidden while it is flagged `summary`. Write
  one, remove the flag, it appears. Or leave them hidden.
- **Old posts: keep, rework or drop** is decided: three kept and reworked,
  four archived. The topic vocabulary (categories and tags) is next; several
  tag pages now hold one essay.
- **`featured:`** in `content/fragments/home.md` is `[mana-map]`.
- **The portrait.** Export it black and white, around 1,400px wide, as webp
  into `content/assets/`, then add `portrait:` and `portrait_alt:` to
  `content/fragments/home.md`. The layout has not been seen with a real
  photograph; look at it before releasing.
- Open in the requirements and untouched here: the portrait, family privacy on
  the custom cards, Wizards' fan content policy, AI crawlers (`robots.txt`
  allows everything), typewritten scans, journal storage.

## Done in the October 2026 audit

A senior front-end review and four tiers of fixes, 2026-10-19. The record is
the last section of `notes/decisions.md`. Still waiting on Sean:

- **Alt text**: four images left, listed in `notes/alt-text-review.md`.
- **The ComicsNet landing page was drafted by the audit** (`mark:
  ai-assisted`). Rewrite it in your own words if you like, and change the mark
  and `disclosure` together. (The other drafted piece, the gallery write-up,
  left with the gallery.)

## Smaller, whenever

- **Second physical copy of `archive/`.** 2.8 GB, gitignored by design, and the
  only copy of the Midjourney originals and the WordPress capture. One copy
  exists. `migrate/MIGRATION.md` has the checklist.
- **`/api` and D1 have no caller.** They were built for visualisations that
  left with Mana Map. Use them or delete them; until then they are cheap and
  read-only.

## Things to weigh before building more

- **Build from use, not from ideas.** The gallery taught it: a stretch of ten
  consecutive gallery commits once had four fixing bugs introduced by the
  three before, and then the whole thing was removed as slop.
- **`docs/` is 206 files of committed output.** Every content change rebuilds the
  whole tree, which is fine at this size and would not be at ten times it.
