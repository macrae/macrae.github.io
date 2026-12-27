/**
 * seanmacrae.com — one Worker in front of everything.
 *
 *   a few old URLs  -> 301     see redirect() below
 *   /admin*         -> GitHub  edit the site's text files and publish, gated by
 *                              Cloudflare Access; closed until that is configured
 *   everything else -> assets  the committed static site, served from docs/
 *
 * THERE WAS A FOURTH ROUTE. `/mana-map/data/*` served 237 MiB of a sibling
 * repository's artifacts from this origin, because that repo's JavaScript
 * hardcodes `../data/<file>` and needed `viz/` and `data/` to stay siblings.
 * Mana Map is now served at /manamap/ by its OWN Worker (repo macrae/mana-map),
 * whose routes take that path before this one runs — so the route, the R2
 * fallback and the gzip workaround for Cloudflare's 25 MiB asset cap are all
 * gone. None of that machinery was ever about this site.
 *
 * AND A FIFTH: `/api/*`, a read-only query API over D1 that no page ever
 * called. Removed 27 December 2026, with its binding and its schema.
 *
 * EVERY RESPONSE LEAVES THROUGH finish(), which puts the security headers on
 * it and, for a file that came from docs/, says how long it may be kept.
 */

import * as access from "./access.js";
import * as admin from "./admin.js";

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
  if (direct.status !== 404) return kept(direct, new URL(request.url));

  // A directory: serve its index.html without bouncing the browser.
  const candidates = [];
  if (path.endsWith("/")) candidates.push(path + "index.html");
  else if (!path.split("/").pop().includes(".")) candidates.push(path + "/index.html");

  for (const candidate of candidates) {
    const url = new URL(request.url);
    url.pathname = candidate;
    const res = await env.ASSETS.fetch(new Request(url, request));
    if (res.status !== 404) return res;   // a page: always revalidated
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
  ["/writing/", "/essays/", "exact"],
  ["/projects/", "/pieces/", "prefix"],
  ["/about/", "/", "all"],
  ["/comicsnet/", "/pieces/comics-classifier/motivation/", "prefix"],
  ["/web-scraping-by-a-data-scientist/", "/pieces/comics-classifier/scraping/", "prefix"],
  ["/classification-of-characters-on-comic-book-covers/", "/pieces/comics-classifier/classification/", "prefix"],
  ["/restoration-of-original-drawings-from-comic-book-covers/", "/pieces/comics-classifier/restoration/", "prefix"],
  ["/gallery/", "/", "all"],
  ["/work/", "/pieces/", "prefix"],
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

// Mirrors spec.MANAMAP_URL, which is the source of truth for the site's links.
const MANAMAP_URL = "https://seanmacrae.com/manamap/";

/**
 * HOW LONG A FILE MAY BE KEPT. Cloudflare's default for every asset is
 * `max-age=0, must-revalidate`: a round trip per file per visit, and Fambam
 * is a hundred pictures.
 *
 *   ?v=<hash>   the stylesheet and the scripts carry a content hash in their
 *               address (chrome.asset_version), so that address never changes
 *               its bytes: a year, immutable
 *   pictures    a day. A picture replaced under the same name can be stale
 *               for that long, which is the price; a new picture has a new name
 *   the rest    pages, data, robots.txt: left alone, revalidated every time
 */
const YEAR = "public, max-age=31536000, immutable";
const DAY = "public, max-age=86400";
const PICTURE = /\.(?:webp|png|jpe?g|gif|svg|avif|mp4|webm)$/i;

export function cacheFor(url) {
  if (/\.(?:css|js)$/i.test(url.pathname) && url.searchParams.has("v")) return YEAR;
  if (PICTURE.test(url.pathname)) return DAY;
  return null;
}

function kept(res, url) {
  const policy = cacheFor(url);
  if (!policy || (res.status !== 200 && res.status !== 304)) return res;
  const out = new Response(res.body, res);
  out.headers.set("cache-control", policy);
  return out;
}

/**
 * THE SECURITY HEADERS, on every response. The site loads nothing from any
 * other origin (a test holds that), so the policy can say so outright:
 * its own pictures, stylesheet and scripts, and nothing else. Inline style
 * ATTRIBUTES are allowed because the pages use them (a banner's focus, a
 * picture's aspect ratio); inline scripts are not, and there are none.
 *
 * /admin renders its own small pages with a <style> block and a form, so it
 * has its own policy. Neither may be framed by anyone.
 *
 * HSTS without includeSubDomains or preload: this Worker speaks for the one
 * host, and preload is a promise that is hard to take back.
 */
const SITE_CSP = [
  "default-src 'none'",
  "img-src 'self'",
  "media-src 'self'",
  "style-src 'self' 'unsafe-inline'",
  "script-src 'self'",
  "font-src 'self'",
  "connect-src 'self'",
  "form-action 'none'",
  "base-uri 'none'",
  "frame-ancestors 'none'",
].join("; ");
const ADMIN_CSP = [
  "default-src 'none'",
  "style-src 'unsafe-inline'",
  "form-action 'self'",
  "base-uri 'none'",
  "frame-ancestors 'none'",
].join("; ");

export function securityHeaders(pathname) {
  const admin = pathname === "/admin" || pathname.startsWith("/admin/");
  return {
    "content-security-policy": admin ? ADMIN_CSP : SITE_CSP,
    "strict-transport-security": "max-age=31536000",
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "referrer-policy": "strict-origin-when-cross-origin",
    "permissions-policy": "camera=(), microphone=(), geolocation=(), interest-cohort=()",
  };
}

function finish(res, pathname) {
  // Response.redirect() and anything from ASSETS has immutable headers.
  const out = new Response(res.body, res);
  for (const [k, v] of Object.entries(securityHeaders(pathname))) out.headers.set(k, v);
  return out;
}

/** The addresses allowed to publish, from ADMIN_EMAILS ("a@x, b@y"). */
export function admins(env) {
  return String(env.ADMIN_EMAILS || "").split(",")
    .map((s) => s.trim().toLowerCase()).filter(Boolean);
}

async function route(request, env, url) {
  const moved = redirect(url);
  if (moved) return moved;
  let path;
  try {
    path = decodeURIComponent(url.pathname);
  } catch {
    return new Response("400: that address is not valid\n",
      { status: 400, headers: { "content-type": TYPES.txt } });
  }

  if (path === "/admin" || path.startsWith("/admin/")) {
    // Fails closed, three times over: no Access config, no list of who may
    // publish, or a verified identity that is not on it, and it is refused.
    // The list used to be optional, so with it unset anyone the Access policy
    // let through could publish; the policy is one click from "everyone".
    if (!env.ACCESS_TEAM || !env.ACCESS_AUD) {
      return access.refuse("admin is not protected yet, so it is closed");
    }
    const allowed = admins(env);
    if (!allowed.length) {
      return access.refuse("ADMIN_EMAILS is not set, so admin is closed. " +
        "Set it with: npx wrangler secret put ADMIN_EMAILS");
    }
    const email = await access.identify(request, env);
    if (!email) return access.refuse("not signed in");
    if (!allowed.includes(email.toLowerCase())) {
      return access.refuse("this account is not on the admin list");
    }
    return admin.handle(request, env, email);
  }

  return serveAsset(request, env, path);
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    return finish(await route(request, env, url), url.pathname);
  },
};
