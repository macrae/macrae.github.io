/**
 * seanmacrae.com — one Worker in front of everything.
 *
 *   /api/*          -> D1      the queryable data behind the visualisations
 *   /admin*         -> GitHub  edit and publish, gated by Cloudflare Access
 *   everything else -> assets  the committed static site, served from docs/
 *
 * THERE WAS A FOURTH ROUTE. `/mana-map/data/*` served 237 MiB of a sibling
 * repository's artifacts from this origin, because that repo's JavaScript
 * hardcodes `../data/<file>` and needed `viz/` and `data/` to stay siblings.
 * Mana Map now lives on its own subdomain and its own GitHub Pages deploy,
 * where those links are siblings again for free — so the route, the R2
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

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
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

    return serveAsset(request, env, path);
  },
};
