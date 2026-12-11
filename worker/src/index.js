/**
 * seanmacrae.com — one Worker in front of everything.
 *
 *   a few old URLs  -> 301     see redirect() below
 *   /api/*          -> D1      a read-only query API; no page calls it yet
 *   /admin*         -> GitHub  edit the site's text files and publish, gated by
 *                              Cloudflare Access; closed until that is configured
 *   /gallery/       -> one     a picture at random; see oneAtRandom() below
 *   everything else -> assets  the committed static site, served from docs/
 *
 * THERE WAS A FOURTH ROUTE. `/mana-map/data/*` served 237 MiB of a sibling
 * repository's artifacts from this origin, because that repo's JavaScript
 * hardcodes `../data/<file>` and needed `viz/` and `data/` to stay siblings.
 * Mana Map is now served at /manamap/ by its OWN Worker (repo macrae/mana-map),
 * whose routes take that path before this one runs — so the route, the R2
 * fallback and the gzip workaround for Cloudflare's 25 MiB asset cap are all
 * gone. None of that machinery was ever about this site.
 */

import * as access from "./access.js";
import * as admin from "./admin.js";
import * as api from "./api.js";

const TYPES = {
  json: "application/json; charset=utf-8",
  bin: "application/octet-stream",
  txt: "text/plain; charset=utf-8",
  csv: "text/csv; charset=utf-8",
  html: "text/html; charset=utf-8",
  css: "text/css; charset=utf-8",
  js: "text/javascript; charset=utf-8",
  png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg",
  webp: "image/webp", gif: "image/gif", svg: "image/svg+xml",
  mp4: "video/mp4", webm: "video/webm",
};

function contentType(key) {
  return TYPES[key.split(".").pop().toLowerCase()] || TYPES.bin;
}

/**
 * Serve a static asset at EXACTLY the path asked for.
 *
 * Cloudflare's default asset handling rewrites /foo.html to /foo and bounces
 * the browser to get there. This site links to directories (`/<slug>/`) rather
 * than to `.html`, so the redirect buys nothing and costs a round trip, and its
 * 404 handling loses the status code. html_handling and not_found_handling are
 * both "none" in wrangler.toml, and the two behaviours actually wanted are done
 * here instead: a directory serves its index.html, and nothing redirects.
 */
async function serveAsset(request, env, path) {
  const direct = await env.ASSETS.fetch(request);
  if (direct.status !== 404) return direct;

  // A directory: serve its index.html without bouncing the browser.
  const candidates = [];
  if (path.endsWith("/")) candidates.push(path + "index.html");
  else if (!path.split("/").pop().includes(".")) candidates.push(path + "/index.html");

  for (const candidate of candidates) {
    const url = new URL(request.url);
    url.pathname = candidate;
    const res = await env.ASSETS.fetch(new Request(url, request));
    if (res.status !== 404) return res;
  }

  // The site's own 404 page, with the right status on it.
  const url = new URL(request.url);
  url.pathname = "/404.html";
  const notFound = await env.ASSETS.fetch(new Request(url, request));
  return new Response(notFound.body, {
    status: 404,
    headers: notFound.headers,
  });
}

/**
 * ADDRESSES THAT MOVED. Mirrors spec.REDIRECTS, which is the source of truth;
 * tests/test_urls.py holds this table to it row for row.
 *
 *   exact   that path and nothing below it
 *   prefix  the path and everything below it, the remainder carried over
 *   all     the path and everything below it, all to one address
 *
 * /writing/ is `exact` because the category pages still live under it.
 */
const MOVED = [
  ["/writing/", "/work/", "exact"],
  ["/projects/", "/work/", "prefix"],
  ["/about/", "/", "all"],
  ["/comicsnet/", "/work/comics-classifier/motivation/", "prefix"],
  ["/web-scraping-by-a-data-scientist/", "/work/comics-classifier/scraping/", "prefix"],
  ["/classification-of-characters-on-comic-book-covers/", "/work/comics-classifier/classification/", "prefix"],
  ["/restoration-of-original-drawings-from-comic-book-covers/", "/work/comics-classifier/restoration/", "prefix"],
];

function moved(pathname) {
  // "/about" and "/about/" are one address.
  const p = pathname.endsWith("/") || pathname.split("/").pop().includes(".")
    ? pathname : pathname + "/";
  for (const [from, to, how] of MOVED) {
    if (how === "exact" && p === from) return to;
    if (how === "prefix" && p.startsWith(from)) return to + p.slice(from.length);
    if (how === "all" && p.startsWith(from)) return to;
  }
  return null;
}

/**
 * The only redirects on the site, and each is a URL somebody already holds.
 *
 *   www.seanmacrae.com/*  -> seanmacrae.com/*   one canonical host; the
 *                                               canonical tags already say so
 *   /mana-map, /mana-map/* -> /manamap/         Mana Map, served by its own Worker
 *   the MOVED table above                       pages this site renamed
 *
 * Essay permalinks need none: WordPress served /<slug>/ and so does this.
 * THERE IS NO FEED AND NO /feed/ REDIRECT. The site has nothing to subscribe
 * to, so WordPress's old feed address is a 404 like any other missing page.
 */
function redirect(url) {
  const to = new URL(url);
  if (url.hostname.startsWith("www.")) {
    to.hostname = url.hostname.slice(4);
    return Response.redirect(to.toString(), 301);
  }
  const p = url.pathname;
  if (p === "/mana-map" || p.startsWith("/mana-map/")) {
    return Response.redirect(MANAMAP_URL, 301);
  }
  const target = moved(p);
  if (target) return Response.redirect(`${url.origin}${target}`, 301);
  return null;
}

/**
 * THE GALLERY IS ONE PICTURE AT RANDOM, AND THIS IS WHERE THE RANDOM IS.
 *
 * The build is deterministic, so it cannot choose. It writes one finished page
 * per published image at /gallery/_one/<n>.html and the count beside them;
 * /gallery/ is answered here with one of those pages, picked per request. The
 * address never changes, no list reaches the browser, and the page needs no
 * script: "Another" is a plain link back to /gallery/.
 *
 * NOTHING ELSE UNDER /gallery/ HAS AN ADDRESS. The picture files are served;
 * everything else (the old per-image and series pages, and the numbered pages
 * themselves) is a 301 to /gallery/. env.ASSETS.fetch does not come back
 * through this Worker, so the numbered pages are readable here and by nobody.
 *
 * Mirrors spec.GALLERY_OPEN and spec.GALLERY_PRIVATE; a test holds both.
 */
const GALLERY = "/gallery/";
const GALLERY_OPEN = "/gallery/images/";
const GALLERY_PRIVATE = "/gallery/_one/";

// Read once per isolate. A deploy starts new isolates, so this cannot go stale.
let galleryCount = null;

function assetAt(request, env, pathname) {
  const url = new URL(request.url);
  url.pathname = pathname;
  url.search = "";
  // A bare GET: the visitor's conditional headers are about the last picture
  // they were sent, and would turn this one into a 304.
  return env.ASSETS.fetch(new Request(url));
}

/** An integer in [0, n), every value equally likely. */
function pick(n) {
  const limit = Math.floor(0x100000000 / n) * n;
  const box = new Uint32Array(1);
  do { crypto.getRandomValues(box); } while (box[0] >= limit);
  return box[0] % n;
}

async function oneAtRandom(request, env) {
  try {
    if (galleryCount === null) {
      const res = await assetAt(request, env, GALLERY_PRIVATE + "count.json");
      if (res.status === 200) galleryCount = (await res.json()).n;
    }
    if (Number.isInteger(galleryCount) && galleryCount > 0) {
      const page = await assetAt(
        request, env, `${GALLERY_PRIVATE}${pick(galleryCount)}.html`);
      if (page.status === 200) {
        const headers = new Headers(page.headers);
        // Every visit is a new picture: nothing may keep this one.
        headers.set("Cache-Control", "no-store");
        headers.delete("ETag");
        headers.delete("Last-Modified");
        return new Response(request.method === "HEAD" ? null : page.body,
                            { status: 200, headers });
      }
    }
  } catch (err) {
    // Fall through to the static page: one fixed picture beats an error.
  }
  return serveAsset(request, env, GALLERY);
}

// Mirrors spec.MANAMAP_URL, which is the source of truth for the site's links.
const MANAMAP_URL = "https://seanmacrae.com/manamap/";

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const moved = redirect(url);
    if (moved) return moved;
    const path = decodeURIComponent(url.pathname);

    if (path === "/api" || path.startsWith("/api/")) {
      return api.handle(request, env);
    }

    if (path === "/admin" || path.startsWith("/admin/")) {
      // Fails closed: unset Access config means refused, never open.
      if (!env.ACCESS_TEAM || !env.ACCESS_AUD) {
        return access.refuse("admin is not protected yet, so it is closed");
      }
      const email = await access.identify(request, env);
      if (!email) return access.refuse("not signed in");
      if (env.ADMIN_EMAILS && !env.ADMIN_EMAILS.split(",")
            .map((s) => s.trim().toLowerCase()).includes(email.toLowerCase())) {
        return access.refuse(`${email} is not on the admin list`);
      }
      return admin.handle(request, env, email);
    }

    if (path === "/gallery" || path === GALLERY) {
      return oneAtRandom(request, env);
    }
    if (path.startsWith(GALLERY) && !path.startsWith(GALLERY_OPEN)) {
      return Response.redirect(`${url.origin}${GALLERY}`, 301);
    }

    return serveAsset(request, env, path);
  },
};
