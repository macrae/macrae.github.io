# Where things stand

Read this second, after `CLAUDE.md`. Updated 2026-12-10.

## State

```
site        built, validated, tests green
            seanmacrae.com serves it from Cloudflare (hosting and registrar)
            macrae.github.io is a mirror

shape       a portfolio since December 2026: home, Work, and nothing else
            in the nav. See "The portfolio turn" in notes/decisions.md.

pieces       3 under /work/  (mana-map, comics-classifier, midjourney-gallery)
essays      11 published, permalinks intact; summaries hidden until rewritten
gallery     2,431 records; 529 published, 30 staged, 1,872 archived
            25 themes, labelled; the names are PROPOSED, see below
journal     not built
```

## The portfolio roadmap

From Sean's requirements. Steps 1 and the structural half of 2 are done.

1. Requirements. Done.
2. Design skeleton. **Navigation, provenance marks and the freeform piece kind
   are built.** Still open: the landing layout (portrait, featured, recently
   updated), visual direction, and the decisions listed below.
3. Foundation: hosted private staging; the old posts sorted.
4. Launch: landing page with portrait and paragraph; ManaMap as the lead piece.
5. Journal: the post format and the capture pipeline.
6. The Vampire of Cabo San Jose, in parts (pages of a piece are ready for it).
7. Self-hosted model.

### Waiting on Sean

- **The landing paragraph** uses "card embeddings" and "latent space of
  diffusion models"; the requirements ask for no jargon there.
- **Two rows for one gallery on Work.** "The Gallery" is the audit-drafted
  write-up at `/work/midjourney-gallery/`; "Gallery" is the generated row that
  opens the pictures. Rewrite, retitle or drop the write-up.
- **The standing piece on how the site uses AI.** Write it as a piece, then set
  `spec.PROVENANCE_PIECE` to its slug.
- **Eleven summaries.** Each essay's is hidden while it is flagged `summary`.
  Write one, remove the flag, it appears. Or leave them hidden.
- **Old posts: keep, rework or drop**, one by one. The topic vocabulary
  (categories and tags) is decided after that.
- **`featured:`** in `content/fragments/home.md` is `[mana-map]`.
- Open in the requirements and untouched here: the portrait, family privacy on
  the custom cards, Wizards' fan content policy, AI crawlers (`robots.txt`
  allows everything), typewritten scans, journal storage.

## Done in the October 2026 audit

A senior front-end review and four tiers of fixes, 2026-10-19. The record is
the last section of `notes/decisions.md`. Still waiting on Sean:

- **The theme names.** `content/gallery/themes.json` now carries `renames`
  (auto slug -> clean slug, applied with `gallery_themes.py --rename-only`)
  and `labels` (slug -> what the chip prints). Both were drafted from the
  exemplars in `themes-auto.json`; edit the labels, re-run
  `--rename-only` if a slug changes, `make site`.
- **Forty images with no alt text**, listed in `notes/alt-text-review.md`.
  Screenshots of training output that need the author's eye.
- **Two pieces drafted by the audit**, each `mark: ai-assisted`:
  `content/work/comics-classifier/` and `content/work/midjourney-gallery/`.
  Rewrite in your own words and change the mark and `disclosure` together.

## Carried over from before

### Confirm the theme names

Done as a proposal: all 25 themes carry a label (see above). The remaining
decision is whether the names are right, which only the person who wrote the
prompts can say. `make themes-report` scores the six the tool named; the
other nineteen are labels, not claims.

### Publish the thirty 256px images, or not

They are under the 512px floor and `tools/gallery_publish.py --skip-low-res`
left them staged. `--allow-low-res` publishes them as they are.

## Smaller, whenever

- **Second physical copy of `archive/`.** 2.8 GB, gitignored by design, and the
  only copy of the Midjourney originals and the WordPress capture. One copy
  exists. `migrate/MIGRATION.md` has the checklist.
- **Refit after a curation session.** `make site` prints a NOTE when the fit has
  drifted past `DRIFT_PROMPTS`; `make themes` clears it.
- **Extend the lexicon facets.** `japanese`, `swords` and `armour` were added
  because they cut across themes. Anything else that overlaps belongs there
  rather than in the clustering.
- **`/api` and D1 have no caller.** They were built for visualisations that
  left with Mana Map. Use them or delete them; until then they are cheap and
  read-only.

## Things to weigh before building more

- **The gallery is feature-complete for its purpose.** The next change there
  should be driven by using it, not by an idea about it. A stretch of ten
  consecutive gallery commits once had four fixing bugs introduced by the
  three before.
- **`docs/` is 206 files of committed output.** Every content change rebuilds the
  whole tree, which is fine at this size and would not be at ten times it.
- **`index.json` is one file holding 2,431 records**, written by both the
  curation server and the hand-run tools. The merge in `gallery_index.py` makes
  that safe; a second concurrent writer would need the same discipline.
