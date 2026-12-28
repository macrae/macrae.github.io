"""worker/src/index.js and access.js: what every response carries, how long a
file may be kept, and who gets into /admin. Run through node, when node is here.

The Worker is the only thing between a visitor and the files, so these drive
its real `fetch` with a stand-in for the asset store.
"""
import json
import pathlib
import re
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
INDEX = ROOT / "worker" / "src" / "index.js"
ACCESS = ROOT / "worker" / "src" / "access.js"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")

HARNESS = r"""
import worker, { securityHeaders, cacheFor } from %(index)s;
import { identify } from %(access)s;
const FILES = {
  "/index.html": "text/html", "/404.html": "text/html", "/writing/index.html": "text/html",
  "/site.css": "text/css", "/assets/viewer.js": "text/javascript",
  "/projects/fambam/cards/001.webp": "image/webp", "/robots.txt": "text/plain",
};
const ASSETS = { fetch: async (req) => {
  const type = FILES[new URL(req.url).pathname];
  if (!type) return new Response("no", { status: 404 });
  // What Cloudflare's asset store answers with, and immutable, as there.
  return fetch_like(type);
} };
const fetch_like = (type) => {
  const r = new Response("x", { headers: { "content-type": type,
    "cache-control": "public, max-age=0, must-revalidate" } });
  return r;
};
const env = { ASSETS, ACCESS_TEAM: "team", ACCESS_AUD: "aud", ...%(env)s };
const out = {};
const get = async (path, host = "seanmacrae.com") => {
  const res = await worker.fetch(new Request(`https://${host}${path}`), env, {});
  return { status: res.status, headers: Object.fromEntries(res.headers), body: await res.text() };
};
for (const path of %(paths)s) out[path] = await get(path);
out.www = await get("/writing/", "www.seanmacrae.com");
out.expected = { site: securityHeaders("/writing/"), admin: securityHeaders("/admin") };
out.cacheFor = %(cache)s.map((u) => cacheFor(new URL("https://seanmacrae.com" + u)));

// ---- Access: a real RS256 token, signed here, checked by identify().
const pair = await crypto.subtle.generateKey(
  { name: "RSASSA-PKCS1-v1_5", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" },
  true, ["sign", "verify"]);
const jwk = await crypto.subtle.exportKey("jwk", pair.publicKey);
globalThis.fetch = async () => new Response(JSON.stringify({ keys: [{ ...jwk, kid: "k1" }] }));
const b64 = (o) => Buffer.from(typeof o === "string" ? o : JSON.stringify(o)).toString("base64url");
const token = async (claims, head = { alg: "RS256", kid: "k1" }) => {
  const signed = `${b64(head)}.${b64(claims)}`;
  const sig = await crypto.subtle.sign("RSASSA-PKCS1-v1_5", pair.privateKey, new TextEncoder().encode(signed));
  return `${signed}.${Buffer.from(sig).toString("base64url")}`;
};
const now = Math.floor(Date.now() / 1000);
const base = { aud: ["aud"], iss: "https://team.cloudflareaccess.com", email: "me@x" };
const who = async (claims, head) => identify(
  new Request("https://seanmacrae.com/admin", { headers: { "Cf-Access-Jwt-Assertion": await token(claims, head) } }), env);
out.access = {
  good: await who({ ...base, exp: now + 60 }),
  expired: await who({ ...base, exp: now - 60 }),
  noExp: await who(base),
  wrongAud: await who({ ...base, aud: ["other"], exp: now + 60 }),
  wrongAlg: await who({ ...base, exp: now + 60 }, { alg: "none", kid: "k1" }),
};
// ---- /admin with a verified identity, on and off the list.
const admin = async (extra) => {
  const res = await worker.fetch(new Request("https://seanmacrae.com/admin",
    { headers: { "Cf-Access-Jwt-Assertion": await token({ ...base, exp: now + 60 }) } }), { ...env, ...extra }, {});
  return [res.status, await res.text()];
};
out.adminUnset = await admin({});
out.adminBlank = await admin({ ADMIN_EMAILS: " , " });
out.adminOther = await admin({ ADMIN_EMAILS: "someone@else" });
out.adminListed = await admin({ ADMIN_EMAILS: "someone@else, ME@X" });
console.log(JSON.stringify(out));
"""

PATHS = ["/", "/writing/", "/writing", "/site.css?v=abc12345", "/site.css", "/assets/viewer.js?v=1",
         "/projects/fambam/cards/001.webp", "/projects/fambam/cards/missing.webp", "/robots.txt",
         "/nope/", "/gallery/x", "/admin", "/%E0%A4%A", "/api/datasets"]
CACHE = ["/site.css?v=1", "/site.css", "/a/b.JS?v=2", "/x.webp", "/x.webp?v=1", "/x.PNG", "/x.svg",
         "/", "/x/index.html", "/data/results.json", "/data/x.csv?v=1"]


@pytest.fixture(scope="module")
def out():
    script = HARNESS % {"index": json.dumps(INDEX.as_uri()), "access": json.dumps(ACCESS.as_uri()),
                        "env": "{}", "paths": json.dumps(PATHS), "cache": json.dumps(CACHE)}
    run = subprocess.run(["node", "--input-type=module", "-e", script],
                         capture_output=True, text=True, cwd=ROOT)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout.strip().splitlines()[-1])


def test_every_response_carries_the_security_headers(out):
    """There were none at all. A page, a file, a 404, a redirect, a refusal
    and a bad address all leave through the same door. Prove it by returning
    one of them without finish()."""
    checked = 0
    for path in PATHS:
        want = out["expected"]["admin" if path == "/admin" else "site"]
        for name, value in want.items():
            assert out[path]["headers"].get(name) == value, f"{path}: {name}"
        checked += 1
    for name, value in out["expected"]["site"].items():
        assert out["www"]["headers"].get(name) == value, f"www redirect: {name}"
    assert checked == len(PATHS) >= 10
    site = out["expected"]["site"]
    assert set(site) >= {"content-security-policy", "strict-transport-security",
                         "x-content-type-options", "referrer-policy"}
    assert "frame-ancestors 'none'" in site["content-security-policy"]
    assert "frame-ancestors 'none'" in out["expected"]["admin"]["content-security-policy"]


def test_the_statuses_are_still_what_they_were(out):
    assert out["/"]["status"] == out["/writing/"]["status"] == out["/writing"]["status"] == 200
    assert out["/nope/"]["status"] == 404
    assert out["/gallery/x"]["status"] == 301 and out["/gallery/x"]["headers"]["location"] == "https://seanmacrae.com/"
    assert out["www"]["status"] == 301 and out["www"]["headers"]["location"] == "https://seanmacrae.com/writing/"
    assert out["/%E0%A4%A"]["status"] == 400, "a malformed address must not crash the Worker"
    assert out["/api/datasets"]["status"] == 404, "/api is gone"


def test_what_may_be_kept_and_for_how_long(out):
    """Everything answered max-age=0. A hashed address keeps for a year, a
    picture for a day, and a page is always asked for again."""
    year, day = "public, max-age=31536000, immutable", "public, max-age=86400"
    assert out["cacheFor"] == [year, None, year, day, day, day, day, None, None, None, None]
    fresh = "public, max-age=0, must-revalidate"
    cc = lambda p: out[p]["headers"].get("cache-control")
    assert cc("/site.css?v=abc12345") == cc("/assets/viewer.js?v=1") == year
    assert cc("/site.css") == fresh, "an unversioned stylesheet must not be kept for a year"
    assert cc("/projects/fambam/cards/001.webp") == day
    assert cc("/") == cc("/writing/") == cc("/writing") == cc("/robots.txt") == fresh
    # A picture that is not there is the 404 page, and that is never kept.
    assert out["/projects/fambam/cards/missing.webp"]["status"] == 404
    assert cc("/projects/fambam/cards/missing.webp") == fresh


def test_admin_is_closed_without_a_list_of_who_may_publish(out):
    """ADMIN_EMAILS was optional: unset, anyone the Access policy admitted
    could publish. Prove it by letting an empty list through."""
    assert out["/admin"]["status"] == 403
    for key in ("adminUnset", "adminBlank"):
        status, body = out[key]
        assert status == 403 and "ADMIN_EMAILS is not set" in body, key
    status, body = out["adminOther"]
    assert status == 403 and "not on the admin list" in body
    assert "me@x" not in body, "a refusal must not echo the address"
    # On the list (case and spaces aside) it reaches the editor, which here
    # has no GitHub token and says so.
    status, body = out["adminListed"]
    assert status == 200 and "Not configured" in body


def test_access_refuses_a_token_that_never_expires(out):
    """`exp` was checked only when present. Prove it by restoring
    `body.exp && body.exp < now`."""
    assert out["access"] == {"good": "me@x", "expired": None, "noExp": None,
                             "wrongAud": None, "wrongAlg": None}


def test_the_policy_fits_the_pages(site):
    """The policy allows the site's own files and inline style attributes and
    nothing else, so a page that grows an inline script, a <style> block or a
    file from another origin would break in the browser, silently. Hold the
    pages to the policy here."""
    checked = 0
    for path, data in site.items():
        if not str(path).endswith(".html"):
            continue
        html = data.decode("utf-8") if isinstance(data, bytes) else data
        for tag in re.findall(r"<script\b[^>]*>", html):
            assert re.search(r'\bsrc="/[^/]', tag), f"{path}: {tag} is inline or not ours"
        assert "<style" not in html, f"{path}: a <style> block"
        assert not re.search(r"<[^>]*\son[a-z]+=\"", html), f"{path}: an inline event handler"
        for tag in re.findall(r"<(?:img|video|audio|source|iframe|embed|object|link)\b[^>]*>", html):
            if 'rel="canonical"' in tag:
                continue
            assert not re.search(r'\b(?:src|href|srcset|data)="(?:https?:)?//', tag), f"{path}: {tag}"
        assert "<iframe" not in html and "<form" not in html, path
        checked += 1
    assert checked >= 10
