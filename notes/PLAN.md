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

### 3. Publish Mana Map at its own subdomain — NEEDS YOUR BROWSER

The repo side is done: `CNAME`, `.nojekyll` and a root `index.html` redirecting
to `viz/workbench.html` are committed in `macrae/mana-map`. Two steps left, both
in a dashboard:

**ORDER MATTERS, and getting it wrong takes the page down rather than failing to
help** — the same trap `spec.CUSTOM_DOMAIN_LIVE` documents. Committing a `CNAME`
file is what TELLS GitHub the custom domain is live, and from that moment
`macrae.github.io/mana-map/` stops serving and redirects to
`manamap.seanmacrae.com` instead. If the DNS record does not exist yet, that
redirect lands on nothing.

```
1. Cloudflare DNS for seanmacrae.com  —  FIRST, before pushing mana-map's CNAME
     CNAME  manamap  ->  macrae.github.io      (proxied is fine)
2. GitHub -> macrae/mana-map -> Settings -> Pages
     Source: Deploy from a branch;  Branch: main;  Folder: / (root)
     Custom domain: manamap.seanmacrae.com
3. Push macrae/mana-map  (the CNAME file is committed and waiting)
4. Verify, THEN push this repo — pushing here is deploying, and until step 3
     lands every "Mana Map" link on the live site points at nothing.
```

**Until step 1, every "Mana Map" link on the site is dead.** Nothing in this
repo can tell you that — the link checker skips absolute URLs by rule, which is
the price of it being on another origin. The scheduled `links` workflow curls it;
so can you:

```bash
curl -sL -o /dev/null -w '%{http_code}\n' https://manamap.seanmacrae.com/
```

Mana Map was previously served from this origin by an assembly step. That is all
deleted — `notes/decisions.md` has what went and why.

### 4. The cutover

```
move DNS to Cloudflare
  -> make deploy
  -> flip spec.CUSTOM_DOMAIN_LIVE = True
  -> verify, then drop MX
  -> cancel Bluehost
```

`DEPLOY.md` has the detail. The registrar step needs your login; everything
else can be done and verified from here.

### 5. Name the remaining themes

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

## The landing page

The three doors and the essay footer are built. Two things are not:

**Write `content/fragments/home.md`** — two or three sentences, in your voice,
for the top of the landing page. The mechanism has always existed and has always
been empty; `make validate` now NOTEs it so it stops being invisible. This is the
difference between a front door and a file listing.

**A gallery strip on the landing page waits on curation.** All 15 published
images are Game Boys, so a strip today would be fifteen Game Boys and would sell
the archive short. Publish a selection with some range in it first (step 2).

And one constraint to remember if you ever want "one at random" up there: a
random choice made during `make site` breaks the byte-identical rebuild the
moment CI runs it twice. It has to be client-side, the way the gallery's own One
At Random is, or seeded from a committed list.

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
