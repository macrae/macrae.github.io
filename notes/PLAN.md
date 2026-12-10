# Where things stand

Read this second, after `CLAUDE.md`. Numbers measured 2026-10-02.

## State

```
site        built, validated, tests green
            serves at macrae.github.io (GitHub Pages, from main /docs)
            seanmacrae.com STILL SERVES WORDPRESS from Bluehost
            Worker + wrangler.toml ready; cutover not started

mana-map    manamap.seanmacrae.com  -- DOWN: GitHub redirects to it, and the
            name has no DNS record yet. DEPLOY.md phase 0, step 1.

essays      12 migrated, permalinks intact, 102 equations recovered as LaTeX
projects     1 (mana-map)
landing     three doors, content/fragments/home.md written

gallery     2,431 records
             529 published   <- what the live site shows (since 2026-10-19)
              30 staged      <- the 256px grid quadrants, under the publish floor
           1,872 archived    <- curated out by hand
            25 themes, every one labelled; the names are PROPOSED, see below
            fit on 220 prompts / 566 kept images, k=30
projects     3 (mana-map, comics-classifier, midjourney-gallery)
```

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
- **Two project pages and a standfirst drafted by the audit**, each declared
  `disclosure: [prose]`: `content/projects/comics-classifier/`,
  `content/projects/midjourney-gallery/`, and `standfirst:` in the About
  front matter. Rewrite in your own words and flip the declaration.
- **The About page's own disclosure.** The page that carries the honesty
  manifesto declares its prose machine-edited. Rewrite by hand and declare
  `[]`, or leave it; the audit only flagged it.

## Next, in the order it costs you

### 1. The cutover — `DEPLOY.md`

Four phases after the prep, and the runbook is there in full. The parts that need your
logins, in order:

```
0  Bluehost DNS: add CNAME manamap -> macrae.github.io  (Mana Map comes back)
   wp-admin: take the WXR export                        (unrecoverable later)
1  Cloudflare: add the domain, delete the mail records (nobody uses
   @seanmacrae.com); Bluehost: switch nameservers
2  wrangler login, delete the old A/www records, make deploy, add CI secrets
3  Cloudflare Registrar: transfer the domain (unlock + EPP code at Bluehost)
4  only then: cancel Bluehost
```

Everything on the repo side is done: the Worker serves `docs/` with
directory indexes, a real 404, and 301s for `www`, WordPress's `/feed/` and
`/mana-map`; CI deploys on push once the secrets exist.

### 2. Confirm the theme names

Done as a proposal: all 25 themes carry a label (see above). The remaining
decision is whether the names are right, which only the person who wrote the
prompts can say. `make themes-report` scores the six the tool named; the
other nineteen are labels, not claims.

### 3. Publish the thirty 256px images, or not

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
