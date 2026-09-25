# Where things stand

Read this second, after `CLAUDE.md`. Numbers are from the last commit.

## State

```
site        built, validated, 112 tests green
            reachable ONLY at macrae.github.io
            seanmacrae.com STILL SERVES WORDPRESS (Apache, wp-json)

essays      12 migrated, permalinks intact, 102 equations recovered as LaTeX
projects     1 (mana-map)

gallery     2,431 records
              15 published   <- what the live site shows
             544 staged      <- ingested, browsable, awaiting a decision
           1,872 archived    <- curated out by hand
            25 themes, 19 still carrying a medoid label
            fit on 220 prompts / 566 kept images, k=30
```

## Next, in the order it costs you

### 1. Get the WXR export — five minutes, unrecoverable if skipped

The capture is thorough: 453 media originals (173 MB), the wp-api responses,
the rendered HTML, and a manifest. It has **no WXR export**, and only a logged-in `wp-admin` can
produce one. Once Bluehost is cancelled that file cannot be recreated.

Needs a browser session; cannot be done from here.

### 2. Publish a real selection

The live gallery is fifteen pictures out of 559 kept. Curation — the hard part —
is 77% done. Publishing is a facet query:

```bash
python tools/gallery_publish.py --subject x-men --year 2023 --dry-run
python tools/gallery_publish.py --subject x-men --year 2023
```

It refuses anything under 512px on the short edge (`--allow-low-res` to
override) and generates the full-size WebP on publish, because an image marked
published without one renders a broken `<img>`.

### 3. The cutover

```
move DNS to Cloudflare
  -> make deploy
  -> flip spec.CUSTOM_DOMAIN_LIVE = True
  -> verify, then drop MX
  -> cancel Bluehost
```

`DEPLOY.md` has the detail. The registrar step needs your login; everything
else can be done and verified from here.

### 4. Name the remaining themes

19 of 25 carry a medoid label rather than a name. `themes-auto.json` holds each
one's exemplar prompt and nearest neighbours; put replacements in
`themes.json`, run `make themes`. Renames survive every future refit. Biggest
first:

```
59  i-stand-before            the Infinite Duck watercolours
43  betsy-braddock-yamato
29  colorized-street-level
24  teenage-girl-purple
24  mm-color-camera           35mm interiors
23  jean-grey-dark
22  iron-man-armor            the Frazetta armour studies
21  storm-flurry-elemental
```

Remember that about half of them genuinely **cannot** be named from a shared
word — that is the embedding finding a real idea no single term covers, and the
medoid label is the tool declining to invent a name rather than failing.

## Smaller, whenever

- **Refit after a curation session.** `make site` prints a NOTE when the fit has
  drifted past `DRIFT_PROMPTS`; `make themes` clears it.
- **Extend the lexicon facets.** `japanese`, `swords` and `armour` were added
  because they cut across themes. Anything else that overlaps belongs there
  rather than in the clustering.
- **Second physical copy of `archive/`.** 2.8 GB, gitignored by design, and the
  only copy of the Midjourney originals and the WordPress capture.

## Things to weigh before building more

- **The gallery is feature-complete for its purpose.** ALL TEN of the last ten
  commits were gallery work, and four of them fixed bugs introduced by the
  three before. The next change there should be driven by using it, not by an
  idea about it.
- **`docs/` is 206 files of committed output.** Every content change rebuilds the
  whole tree, which is fine at this size and would not be at ten times it.
- **`index.json` is one file holding 2,431 records**, written by both the
  curation server and the hand-run tools. The merge in `gallery_index.py` makes
  that safe; a second concurrent writer would need the same discipline.
