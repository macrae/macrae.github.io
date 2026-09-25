# Deploying

The site is a committed folder of static files. Cloudflare serves `docs/`
directly, and a Worker handles the two things a static file cannot.

```
seanmacrae.com ──► Worker
   ├─ /              static assets   (docs/, exactly as committed)
   ├─ /api/*   ──► D1  the queryable data behind the visualisations
   └─ /admin   ──► GitHub Contents API, behind Cloudflare Access
```

**There is no build step between `docs/` and the deploy.** `wrangler.toml`
points `[assets]` at `docs/`, so the bytes Cloudflare serves are the bytes CI
byte-diffs. That used to be a `dist/` tree assembled by `tools/assemble.py`,
because Mana Map was served from this origin at `/mana-map/`; it is not any
more — see below — and the derived tree went with it.

## Mana Map is a different site now

`manamap.seanmacrae.com`, its own open-source repository, published by GitHub
Pages from the repo root. Nothing in this repo builds, copies or serves it. The
only link is `spec.MANAMAP_URL`, and two things depend on that being absolute:

- The **link checker skips `https://` by rule**, so the hand-off is not checked
  locally and cannot be. It used to be the root-relative `/mana-map/` sitting in
  an allowlist *so that* it would be skipped — which meant nothing in the repo
  could catch it breaking.
- The **scheduled `links` workflow curls it for real**, outside the blocking
  gate. That is the only thing that will notice the subdomain going dead.

What this retired, all of it Mana Map's and none of it this site's:
`tools/assemble.py`, `tools/sync_r2.py`, the Worker's `/mana-map/data/*` route,
its R2 fallback, the `DecompressionStream` workaround for one 26.78 MiB
artifact, and the R2 binding in `wrangler.toml`.

**Cloudflare's asset limits did not retire with it.** `assemble.py` was
enforcing them; `sitegen.validate` does now, and `make deploy` depends on
`validate` for exactly that reason — over either limit a deploy is rejected
outright, so it is better to hear it locally.

```
25 MiB   per asset      ASSET_MAX_BYTES
20,000   assets total   ASSET_MAX_FILES     (205 today)
```

A gallery publishing run is the realistic way to breach either: ~560 kept
images, two files each once published.

## First-time setup

```bash
npx wrangler login                                   # opens a browser
npx wrangler d1 create seanmacrae                    # paste the id into wrangler.toml
make db

# A fine-grained GitHub PAT, Contents: read/write, this repo only:
npx wrangler secret put GITHUB_TOKEN

make deploy
```

Then, to protect `/admin`: create a Cloudflare Access application for
`seanmacrae.com/admin*`, and set `ACCESS_TEAM` and `ACCESS_AUD` in
`wrangler.toml` from it. **Until both are set, `/admin` refuses every
request** — it fails closed rather than standing open, which is the one
failure this codebase could not afford.

## Analytics, and why there is still no JavaScript

Cloudflare gives per-path request analytics in the dashboard for any proxied
domain, **with no client-side code at all**. That is what this uses, because
it keeps the site's no-script guarantee intact.

Cloudflare Web Analytics (bounce rate, referrers, Core Web Vitals) needs a
beacon script. It is a real trade and not an obvious one: adding it means every
page carries JavaScript for the first time. If you want it, declare it
deliberately rather than pasting a snippet into the template.

## Day to day

```bash
make check      # build, validate, test — before any push
make deploy     # render, validate, ship
```

Writing a post: edit `content/posts/<slug>/index.md` and `make deploy`. Or use
`/admin` from any browser — it commits to this repo through the GitHub API
under your Access identity, and the normal build deploys the result. You never
make the commit; you still get the history.

## The cutover, in order

1. Move DNS for `seanmacrae.com` to Cloudflare (nameserver change at Bluehost).
2. Add the Worker route for the domain and check the site serves.
3. Set `CUSTOM_DOMAIN_LIVE = True` in `src/sitegen/spec.py`, `make deploy`.
4. **Drop the MX record.** Irreversible for mail.
5. **Cancel Bluehost.** Irreversible for everything.

Do not reorder. Steps 4 and 5 are the only ones that cannot be undone.
