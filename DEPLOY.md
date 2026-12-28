# Deploying, and moving the domain to Cloudflare

Two parts. **How it works** is permanent. **The cutover** is a one-time
runbook for leaving Bluehost, and is deleted from this file once it is done.

## How it works

```
seanmacrae.com, www  ──►  Cloudflare Worker  (wrangler.toml, worker/src/)
                            ├─ www.*            301 → seanmacrae.com
                            ├─ moved pages      301 (MOVED; mirrors spec.REDIRECTS)
                            ├─ /mana-map*       301 → /manamap/
                            ├─ /admin*          GitHub Contents API, behind Cloudflare Access
                            └─ everything else  docs/, exactly as committed
                          every response: security headers; hashed CSS/JS kept a
                          year, pictures a day, pages always revalidated

seanmacrae.com/manamap* ──►  Worker `manamap`, repo macrae/mana-map
                             Its routes win over this Worker's custom domain.
manamap.seanmacrae.com  ──►  301 to /manamap/ (a Cloudflare redirect rule)

macrae.github.io        ──►  GitHub Pages, this repo, main /docs
                             A mirror of docs/. Canonical tags point at the domain.
```

**There is no build step between `docs/` and the deploy.** `wrangler.toml`
points `[assets]` at `docs/`, so the bytes Cloudflare serves are the bytes CI
byte-diffs.

**Pushing is deploying.** On every push to `main`, CI runs the build gate and,
only if it passes, `wrangler deploy` (`.github/workflows/site.yml`). That needs
two repository secrets, `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`;
until they exist the deploy job prints a notice and skips. `make deploy` does
the same thing from a laptop.

```bash
make check      # build, validate, test — before any push
make dev        # the real Worker over docs/ at localhost:8787
make deploy     # render, validate, ship (needs `npx wrangler login`)
```

### There is no CNAME file, and there must never be one

This repository is GitHub's *user site* for the `macrae` account. A `CNAME`
file in `docs/` would tell GitHub that *it* serves `seanmacrae.com`, and GitHub
would start redirecting `macrae.github.io` — and every project site under the
account without its own domain — to `seanmacrae.com/<repo>/`, where the Worker
has nothing to serve. The build never writes one, the prune deletes a stray
one, and `make validate` fails on one. Do not set a custom domain in this
repo's Pages settings, either: that writes the same redirect from the UI.

### Mana Map is another Worker at a path

Since 10 December 2026 Mana Map is served at `https://seanmacrae.com/manamap/`
by its own assets-only Worker (`manamap`, in `macrae/mana-map`, routes
`seanmacrae.com/manamap` and `/manamap/*`). A route is more specific than this
Worker's custom domain, so those requests never reach this repo's code or
`docs/`. Nothing here builds, copies or proxies it: the site links to it
through `spec.MANAMAP_URL`, the Worker 301s `/mana-map*` there, and the build
refuses to write anything under `/manamap/`.

The old address, `manamap.seanmacrae.com`, was GitHub Pages serving that whole
repository. Pages is off; the DNS record is proxied and one redirect rule
("Old Mana Map subdomain to /manamap/") sends every path to the new address.
Releasing Mana Map is done from its repo (`make deploy-preview`, `make
deploy`, `make site-check`); see its `docs/hosting.md`.

The **link checker skips `https://` by rule**, so nothing local can see this
hand-off break. The weekly `links` job in CI curls it, along with the domain
itself, and fails red if either stops answering 200.

The runbook below is the record of the October 2026 cutover and still
describes the subdomain as it was set up then.

### Cloudflare's asset limits

```
25 MiB   per asset      ASSET_MAX_BYTES
20,000   assets total   ASSET_MAX_FILES     (206 today)
```

`sitegen.validate` enforces both, and `make deploy` depends on `validate`,
because over either limit a deploy is rejected outright.

### `/admin`

Optional: the site works without it.

- **`/admin`** edits the site's text files from a browser (pieces, chapters,
  essays, fragments, `content/site.toml`: a closed list, nothing else) by
  committing to this repo through the GitHub API; CI publishes the result and
  the page reports what CI did. It **fails closed**: until `ACCESS_TEAM` and
  `ACCESS_AUD` are set in `wrangler.toml` it refuses every request. To turn it
  on, once:
  1. Cloudflare Zero Trust → Access → Applications → add a self-hosted
     application for `seanmacrae.com/admin*`, with a policy that allows only
     your own identity.
  2. Copy its team name and AUD tag into `ACCESS_TEAM` and `ACCESS_AUD` in
     `wrangler.toml`.
  3. Create a fine-grained GitHub token for this repository only, with
     Contents: read and write, and Actions: read. Store it with
     `npx wrangler secret put GITHUB_TOKEN`. Never commit it.
  4. Say who may publish: `npx wrangler secret put ADMIN_EMAILS`, and enter
     the address you sign in to Access with (several: comma separated).
     **Required since 27 December 2026**: unset, `/admin` refuses everyone,
     whatever the Access policy allows. It is a secret because this
     repository is public.
  5. Deploy, then open `/admin`.

  The list page says when the GitHub token expires and warns inside thirty
  days. Commits made from `/admin` carry `noreply@seanmacrae.com`, never the
  address you signed in with.

### Push = live (the two secrets)

On `main`, CI renders `docs/`, runs every check, commits the rendering and
deploys that exact commit. The deploy step needs two repository secrets and
is skipped, with a notice, until both exist:

```bash
gh secret set CLOUDFLARE_API_TOKEN    # Cloudflare → My Profile → API Tokens →
                                      # "Edit Cloudflare Workers" template, this account only
gh secret set CLOUDFLARE_ACCOUNT_ID   # the dashboard sidebar, or `npx wrangler whoami`
```

`make deploy` from a machine with `npx wrangler login` remains the fallback.
The rendering commit is made with the workflow's own token, which starts no
new run. If the GitHub Pages mirror does not rebuild after such a commit,
that is the known limit of that token; the domain is unaffected.

### What was removed

`/api` (a read-only query API over D1 that no page called), its binding and
`worker/schema.sql` left the repository on 27 December 2026. The D1 database
`seanmacrae` still exists in the Cloudflare account, empty of anything the
site uses; delete it there with `npx wrangler d1 delete seanmacrae` when you
like. The `workers.dev` address is off (`workers_dev = false`).

### Headers

`worker/src/index.js` puts a Content-Security-Policy, HSTS, `nosniff`, a
referrer policy and `frame-ancestors 'none'` on every response. The policy
allows the site's own files and nothing from anywhere else, so **a page that
loads a script, font or picture from another origin will not work** until the
policy says so; `tests/test_worker.py` holds the pages to it.

A stylesheet or script with `?v=<hash>` is kept by browsers for a year, a
picture for a day. Replace a picture under the same name and some visitors
see the old one until tomorrow; give it a new name to avoid that.

### Analytics

Cloudflare's dashboard has per-path request analytics for any proxied domain,
with **no client-side code**. That is what this uses. Cloudflare Web Analytics
(referrers, Core Web Vitals) needs a beacon script on every page, which the
site does not otherwise have — no deployed page carries a script at all. If you want it, add it deliberately in
`chrome.py`, not by pasting a snippet.

---

## The cutover: Bluehost → Cloudflare

**Starting point, measured 2026-10-02:** Bluehost is both registrar and DNS
(`ns1/ns2.bluehost.com`). The apex and `www` serve WordPress from
`162.241.216.212`. MX is `mail.seanmacrae.com` on the same Bluehost server,
and **nobody uses `@seanmacrae.com` mail** (confirmed 2026-10-02), so the
domain is moved with no mail at all. No DNSSEC. The domain is transfer-locked
and expires **2027-02-05**. `manamap.seanmacrae.com` has **no DNS record**.

Four phases. Each is safe to stop after. **Nothing irreversible happens until
phase 4**, and phase 4 is the only one that loses anything.

### Phase 0 — now, before anything else

1. **Fix Mana Map. It is down today.** GitHub already redirects
   `macrae.github.io/mana-map/` to `manamap.seanmacrae.com`, and that name
   resolves to nothing. In Bluehost → Domains → seanmacrae.com → DNS, add:

   ```
   CNAME   manamap   macrae.github.io
   ```

   Cloudflare will copy it in phase 1. Then in GitHub → macrae/mana-map →
   Settings → Pages, check that the custom domain shows a green check, and tick
   **Enforce HTTPS** once it allows it (up to an hour for the certificate).

2. **Take the WXR export.** wp-admin → Tools → Export → All content. Save it
   to `archive/wxr/`. This is the only source of raw `post_content`, and it
   cannot be made once the WordPress install is gone.

### Phase 1 — Cloudflare takes over DNS (no visible change)

1. Cloudflare dashboard → **Add a domain** → `seanmacrae.com` → Free plan.
   Let it scan the existing records.
2. Check the imported records against the starting point above. In
   particular:
   - `manamap` CNAME → `macrae.github.io`: set it to **DNS only** (grey cloud).
   - apex `A` and `www`: leave them as imported for now. WordPress keeps
     serving through Cloudflare until phase 2.
   - **Mail: delete it all.** Nobody uses `@seanmacrae.com` mail. Delete the
     `MX` record, the `mail` record, and anything else Bluehost's mail and
     cPanel left behind (`autodiscover`, `autoconfig`, `webmail`, `cpanel`,
     `webdisk`, `whm`, `ftp`, `*._domainkey`, if imported). Then replace the
     SPF `TXT` and add DMARC, which together tell receiving servers that
     nothing sends as `@seanmacrae.com`, so spoofed mail is rejected:

     ```
     TXT   @        "v=spf1 -all"
     TXT   _dmarc   "v=DMARC1; p=reject"
     ```
3. Add GitHub's domain verification, which stops anyone else's GitHub Pages
   site claiming a `*.seanmacrae.com` name. GitHub → your account Settings →
   Pages → **Add a domain** → `seanmacrae.com`. It shows a `TXT` record named
   `_github-pages-challenge-macrae`; add it in Cloudflare, then click Verify.
4. Bluehost → Domains → seanmacrae.com → **Nameservers** → Custom → the two
   names Cloudflare gave you.
5. Wait for Cloudflare's "seanmacrae.com is now active" email. Usually under
   an hour; up to a day.

To undo: put Bluehost's nameservers back.

### Phase 2 — Cloudflare serves the site

1. Locally: `npx wrangler login`, then `npx wrangler d1 list`. If `seanmacrae`
   is not listed (the id in `wrangler.toml` belongs to another account), run
   `npx wrangler d1 create seanmacrae`, paste the new id into `wrangler.toml`,
   and `make db`.
2. Optional dry run while WordPress still serves: comment out `routes` in
   `wrangler.toml`, `make deploy`, and read the site at the
   `seanmacrae-com.<account>.workers.dev` URL it prints. Put `routes` back.
3. In Cloudflare DNS, **delete the apex `A` record and the `www` record.** A
   Worker custom domain refuses to replace an existing record. The site is
   down from here until the next step finishes — about a minute.
4. `make deploy`. Wrangler attaches both custom domains and Cloudflare issues
   their certificates.
5. Verify:

   ```bash
   curl -sI https://seanmacrae.com/ | head -1                    # 200
   curl -sI https://www.seanmacrae.com/projects/ | grep -i location  # https://seanmacrae.com/projects/
   curl -sI https://seanmacrae.com/projects/ | grep -i location  # https://seanmacrae.com/projects/
   curl -sI https://seanmacrae.com/kochs-snowflake/ | head -1    # 200 — a WordPress permalink
   curl -s  https://seanmacrae.com/ | grep -c wp-content          # 0
   ```

6. Make pushes deploy. Cloudflare → My Profile → API Tokens → Create Token →
   **Edit Cloudflare Workers** template, scoped to this account. Then in GitHub
   → macrae/macrae.github.io → Settings → Secrets and variables → Actions, add
   `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` (the account id is in the
   dashboard sidebar). The next push to `main` deploys.

To undo: re-add the `A` record (`162.241.216.212`) and `www` CNAME, and remove
the custom domains under Workers → seanmacrae-com → Settings → Domains.

If an address at the domain is ever wanted, Cloudflare → Email → **Email
Routing** forwards to Gmail for free and writes its own MX and SPF records.

### Phase 3 — move the registration to Cloudflare

Cloudflare Registrar charges the wholesale price with no markup, and the
transfer adds a year (expiry moves to 2028-02-05). The zone must already be
active on Cloudflare, which phase 1 did.

1. Bluehost → Domains → seanmacrae.com: turn **Domain Lock** off, and request
   the **EPP / authorization code** (Bluehost emails it).
2. Cloudflare → Domain Registration → **Transfer Domains** → select
   `seanmacrae.com` → paste the code → confirm contact details and pay.
3. Bluehost may email asking to approve the outgoing transfer. Approving it
   finishes in minutes; ignoring it finishes in about five days.
4. Done when Cloudflare lists the domain under Manage Domains and
   `whois seanmacrae.com | grep Registrar` says Cloudflare.

The site does not blink: DNS has been on Cloudflare since phase 1, and a
registrar change does not touch it.

If the transfer is rejected for contact reasons, turn off Bluehost's domain
privacy and retry. Cloudflare redacts WHOIS for free afterwards.

### Phase 4 — cancel Bluehost (irreversible)

Only after **all** of these:

- [ ] phase 3 is complete — the registration is at Cloudflare, not Bluehost.
      Cancelling a Bluehost account with the domain still registered there
      can take the domain with it
- [ ] the WXR export is saved in `archive/`, and `archive/` has its second
      copy (`migrate/MIGRATION.md`)
- [ ] the site has served from Cloudflare for a week without trouble

Then cancel the hosting plan, and delete this section from `DEPLOY.md`.
