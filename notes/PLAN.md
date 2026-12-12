# Where things stand

Read this second, after `CLAUDE.md`. Updated 2026-12-10.

## State

```
site        built, validated, tests green
            seanmacrae.com serves it from Cloudflare (hosting and registrar)
            macrae.github.io is a mirror

shape       a portfolio since December 2026: home, Work, and nothing else
            in the nav. See "The portfolio turn" in notes/decisions.md.

pieces       3 under /work/  (mana-map, comics-classifier, fambam)
essays      11 published, permalinks intact; summaries hidden until rewritten
gallery     REMOVED 12 December 2026; entries below that mention it are history
            25 themes, labelled; the names are PROPOSED, see below
journal     not built
```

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
  their old addresses redirect. The chapters are his 2020 text with only
  mechanical repairs. Open from the audit: chapter 1 stops mid-argument and
  holds a `[…]` placeholder and wrong pets-benchmark figures; chapter 2's last
  third is notes; about 40 covers and two borrowed diagrams carry no credit;
  the named comic shop in chapters 1 and 3; chapter 1 shares the piece's title.
- **Fambam the First** (`content/work/fambam/`, `status: staged` on all three
  pages): 100 cards grouped by role, plus `mechanics/` and `making/`, drafted
  for Sean to edit. Releasing it is his word: it puts the family's names and
  likenesses in a public repo for good. Open: section names, whether the
  printer is named, the ending (did the cards arrive), the featured slot.
- **Editing without Claude is live** (11 December 2026). On `main`:
  `content/site.toml`, `make write` / `publish` / `new`, `EDITING.md`, CI that
  renders and deploys, and `/admin` behind Cloudflare Access (team
  `orange-bar-c0b5`; the Worker secret `GITHUB_TOKEN` expires 11 March 2027).
  Verified for real: a push to main deploys; `/admin` sends anyone unsigned to
  the sign-in; a save from `/admin` (49b8e75, the landing words) was
  rendered and committed by CI (4898eaa), deployed, and reached the Pages
  mirror too. That first save was REPORTED as refused while it was live: the
  editor read GitHub's cancelled Pages run as the verdict. Fixed, with a test.
- **The words for Midjourney Musings.** Write them in
  `content/fragments/musings.md` with a `mark:` and `disclosure:` in its front
  matter; they appear under every picture. Until then the page has none.
- **The Mana Map piece describes more than the link opens.** Its body is
  about the workbench (decks, the simulator, measurements); what is public at
  `/manamap/` is the card map. The link card was reworded to match; the body
  is his.
- **"The Gallery" write-up (`/work/midjourney-gallery/`) now describes a
  gallery visitors do not get.** It says each picture has a page, that re-run
  prompts have a page of every version, and that pictures are grouped into
  themes; its summary gives the 2,400 and 529 counts the gallery itself now
  withholds. Only its link card was corrected. Rewrite it or unpublish it. It
  is also still a second gallery row on Work.
- **The Game Boy essay lost its "See all of these in the gallery" card.** The
  card promised a filtered view that no longer exists.
- **The gallery on the GitHub Pages mirror** shows one fixed picture and
  leaves the numbered pages fetchable. Closing that means keeping the
  gallery out of the mirror.
- **The standing piece on how the site uses AI.** Write it as a piece, then set
  `spec.PROVENANCE_PIECE` to its slug.
- **Eleven summaries.** Each essay's is hidden while it is flagged `summary`.
  Write one, remove the flag, it appears. Or leave them hidden.
- **Old posts: keep, rework or drop**, one by one. The topic vocabulary
  (categories and tags) is decided after that.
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

- **The public gallery is one picture at random** (December 2026); the grid
  is the private curation tool. The next change to either
  should be driven by using it, not by an idea about it. A stretch of ten
  consecutive gallery commits once had four fixing bugs introduced by the
  three before.
- **`docs/` is 206 files of committed output.** Every content change rebuilds the
  whole tree, which is fine at this size and would not be at ten times it.
- **`index.json` is one file holding 2,431 records**, written by both the
  curation server and the hand-run tools. The merge in `gallery_index.py` makes
  that safe; a second concurrent writer would need the same discipline.
