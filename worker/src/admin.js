/**
 * The admin: edit and publish from a browser, without ever touching git.
 *
 * THE DATABASE IS NOT THE SITE. Every page stays a file in the repository;
 * this writes to those files through the GitHub Contents API and lets the
 * normal pipeline publish the result: CI renders, checks and deploys. You
 * never make a commit; the Worker makes it for you, under your Access
 * identity, and in exchange you keep every guarantee the static build has:
 * full history, rollback, byte-identical rebuild, and a site that keeps
 * serving even if this Worker is broken.
 *
 * The cost, stated honestly: publishing takes a minute or two, because a
 * real build and deploy happen in between, and a save the build refuses is
 * reported here afterwards, not prevented beforehand.
 *
 * WHAT IT CAN TOUCH IS A CLOSED LIST (`editable`): the words. Pieces, their
 * chapters, essays, the fragments and site.toml. Never code, never images,
 * never a path the list does not match, whatever the request says.
 *
 * WHAT IT SHOWS IS THE WORDS (28 December 2026). It used to show each file
 * whole, in one box, and a sentence had to be found among front matter,
 * figures and drawn charts. Now a page opens as its title, its paragraphs,
 * its headings and its captions, each in a box of its own (`words.js` cuts
 * the file up and puts it back byte for byte), a search finds a phrase
 * anywhere on the site, and `?page=<address>` opens the editor for the page
 * at that address. The whole file is still one link away (`&raw=1`).
 */

import { parse, apply, clean, describe, STATUSES } from "./words.js";

const API = "https://api.github.com";
// The workflow whose verdict is the site's: it renders, checks and deploys.
const WORKFLOW = ".github/workflows/site.yml";

// One file per page. Slugs are lower-case words and hyphens, as the build
// requires; anything else (.., a second extension, an upper-case letter) is
// simply not editable.
const SLUG = "[a-z0-9]+(?:-[a-z0-9]+)*";
const EDITABLE = [
  [new RegExp(`^content/work/(${SLUG})/index\\.md$`), "Side projects", (m) => `/projects/${m[1]}/`],
  [new RegExp(`^content/work/(${SLUG})/(${SLUG})/index\\.md$`), "Side projects", (m) => `/projects/${m[1]}/${m[2]}/`],
  [new RegExp(`^content/posts/(${SLUG})/index\\.md$`), "Writing", (m) => `/${m[1]}/`],
  [/^content\/fragments\/home\.md$/, "Site words", () => "/"],
  [new RegExp(`^content/fragments/(${SLUG})\\.md$`), "Site words",
   (m) => ({ work: "/projects/", essays: "/writing/" }[m[1]] || "/")],
  [/^content\/site\.toml$/, "Site words", () => "/"],
];

/** {group, live} for a path this admin may edit, or null. */
export function editable(path) {
  if (typeof path !== "string") return null;
  for (const [re, group, live] of EDITABLE) {
    const m = re.exec(path);
    if (m) return { group, live: live(m) };
  }
  return null;
}

/** What a list row calls the file: the part a person recognises. */
export function label(path) {
  return path.replace(/^content\//, "").replace(/\/index\.md$/, "");
}

/** status and mark, read off the front matter, for display only. */
export function facts(text) {
  const fm = /^---\n([\s\S]*?)\n---/.exec(text);
  const out = {};
  if (!fm) return out;
  for (const line of fm[1].split("\n")) {
    const m = /^(status|mark|title):\s*(.*)$/.exec(line);
    if (m) out[m[1]] = m[2].replace(/^"|"$/g, "");
  }
  return out;
}

function gh(env, path, init = {}) {
  return fetch(`${API}${path}`, {
    ...init,
    headers: {
      authorization: `Bearer ${env.GITHUB_TOKEN}`,
      accept: "application/vnd.github+json",
      "user-agent": "seanmacrae.com-admin",
      "content-type": "application/json",
      ...(init.headers || {}),
    },
  });
}

const branch = (env) => env.GITHUB_BRANCH || "main";
const b64decode = (s) => decodeURIComponent(escape(atob(s.replace(/\n/g, ""))));
const b64encode = (s) => btoa(unescape(encodeURIComponent(s)));

/** Every editable file, from ONE call (the whole tree), sorted for the list. */
async function listFiles(env) {
  const res = await gh(env, `/repos/${env.GITHUB_REPO}/git/trees/${branch(env)}?recursive=1`);
  if (!res.ok) throw new Error(`listing the repository: HTTP ${res.status}`);
  const out = [];
  out.expires = res.headers.get("github-authentication-token-expiration");
  for (const e of (await res.json()).tree || []) {
    if (e.type !== "blob") continue;
    const hit = editable(e.path);
    if (hit) out.push({ path: e.path, ...hit });
  }
  out.sort((a, b) => (a.path < b.path ? -1 : 1));
  return out;
}

/**
 * Every editable file WITH its text, for the list's titles and for search.
 * One GraphQL request carries them all; a Worker may make only so many
 * requests per visit, and one per file would run out as the site grows. If
 * that request fails, the files are read one by one.
 */
async function loadAll(env) {
  const files = await listFiles(env);
  const [owner, name] = String(env.GITHUB_REPO).split("/");
  const query = `query($owner:String!,$name:String!){repository(owner:$owner,name:$name){${
    files.map((f, i) => `f${i}:object(expression:${JSON.stringify(`${branch(env)}:${f.path}`)}){...on Blob{oid text}}`).join(" ")}}}`;
  const res = await gh(env, "/graphql", { method: "POST", body: JSON.stringify({ query, variables: { owner, name } }) });
  const repo = res.ok ? ((await res.json()).data || {}).repository : null;
  await Promise.all(files.map(async (f, i) => {
    const got = repo && repo[`f${i}`];
    if (got && typeof got.text === "string") { f.text = got.text; f.sha = got.oid; }
    else Object.assign(f, await getFile(env, f.path));
  }));
  return files;
}

const FRAGMENTS = {
  "content/fragments/home.md": "The landing page's opening",
  "content/fragments/work.md": "The top of the Side projects page",
  "content/fragments/essays.md": "The top of the Writing page",
  "content/site.toml": "Headings, labels and fixed phrases",
};

/** What a person calls the page a file holds. */
function name(path, text) {
  return FRAGMENTS[path] || facts(text || "").title || label(path);
}

async function getFile(env, path) {
  const res = await gh(env, `/repos/${env.GITHUB_REPO}/contents/${path}?ref=${branch(env)}`);
  if (!res.ok) throw new Error(`reading ${path}: HTTP ${res.status}`);
  const meta = await res.json();
  return { sha: meta.sha, text: b64decode(meta.content) };
}

class Stale extends Error {}

// THE REPOSITORY IS PUBLIC, so a commit made here never carries the address
// its author signed in with. It did: the Access email went in as committer.
const COMMITTER = { name: "seanmacrae.com admin", email: "noreply@seanmacrae.com" };

/**
 * When the token that makes these commits runs out, as GitHub reports it on
 * every answer. {text, soon}, or null for a token with no expiry (or a
 * header GitHub did not send).
 */
export function expiry(header, now = Date.now()) {
  if (!header) return null;
  const when = Date.parse(header.replace(/^(\d{4}-\d{2}-\d{2}) /, "$1T").replace(/ UTC$/, "Z").replace(/ ([+-]\d{2})(\d{2})$/, "$1:$2"));
  if (Number.isNaN(when)) return { text: `The publishing token expires ${header}.`, soon: true };
  const days = Math.floor((when - now) / 86400000);
  const date = new Date(when).toISOString().slice(0, 10);
  if (days < 0) return { text: `The publishing token expired on ${date}. Nothing can be saved until it is replaced (DEPLOY.md).`, soon: true };
  return { text: `The publishing token expires on ${date}, in ${days} day${days === 1 ? "" : "s"}.`,
           soon: days <= WARN_DAYS };
}
const WARN_DAYS = 30;

async function saveFile(env, path, text, sha) {
  const body = {
    message: `${label(path)}: edited in the browser`,
    content: b64encode(text),
    sha,
    branch: branch(env),
    committer: COMMITTER,
  };
  const res = await gh(env, `/repos/${env.GITHUB_REPO}/contents/${path}`,
                       { method: "PUT", body: JSON.stringify(body) });
  // 409: the file changed since this page loaded it. Never overwrite.
  if (res.status === 409 || res.status === 422) throw new Stale(path);
  if (!res.ok) throw new Error(`saving ${path}: HTTP ${res.status} ${await res.text()}`);
  return (await res.json()).commit.sha;
}

/** What CI did with a commit: {state, url, detail}. */
async function runFor(env, sha) {
  const res = await gh(env, `/repos/${env.GITHUB_REPO}/actions/runs?head_sha=${sha}&per_page=5`);
  if (!res.ok) return { state: "unknown", detail: `GitHub answered ${res.status}` };
  // ONLY THIS SITE'S WORKFLOW. GitHub also starts its own "pages build and
  // deployment" run for every commit (the mirror), and cancels it when CI's
  // rendering commit lands a moment later. Taking the first run in the list
  // reported that cancellation as "refused" on an edit that was live.
  const run = ((await res.json()).workflow_runs || [])
    .find((r) => (r.path || "").endsWith(WORKFLOW));
  if (!run) return { state: "waiting", detail: "The build has not started yet." };
  if (run.status !== "completed") return { state: "running", url: run.html_url,
                                           detail: "Rendering, checking and deploying." };
  if (run.conclusion === "success") return { state: "live", url: run.html_url,
                                             detail: "Checked and deployed." };
  let detail = "The build refused this edit, so it is NOT live. The site is unchanged.";
  const jobs = await gh(env, `/repos/${env.GITHUB_REPO}/actions/runs/${run.id}/jobs`);
  if (jobs.ok) {
    for (const job of (await jobs.json()).jobs || []) {
      const step = (job.steps || []).find((s) => s.conclusion === "failure");
      if (step) { detail += ` Failed at: ${step.name}.`; break; }
    }
  }
  return { state: "refused", url: run.html_url, detail };
}

const CSS = `
*{box-sizing:border-box}body{margin:0;background:#14130f;color:#efe9dd;
font:16px/1.55 ui-sans-serif,-apple-system,system-ui,sans-serif}
.w{max-width:860px;margin:0 auto;padding:1.5rem 1rem 4rem}
h1{font:600 1.5rem/1.2 ui-serif,Georgia,serif;margin:0 0 .2rem}
h2{font:600 .8rem/1.2 ui-sans-serif,system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:#8b8474;margin:2rem 0 .3rem}
.sub{color:#8b8474;font-size:.85rem;margin:0 0 1.8rem}
a{color:#e0937c;text-decoration:none}a:hover{text-decoration:underline}
ul{list-style:none;padding:0;margin:0}
li{padding:.85rem .2rem;border-bottom:1px solid #26221b;display:flex;gap:.8rem;align-items:baseline}
li b{font-weight:600;flex:1;min-width:0}
.badge{font-size:.68rem;letter-spacing:.06em;text-transform:uppercase;padding:.1rem .45rem;
border-radius:3px;border:1px solid #4a4436;color:#a9a294;white-space:nowrap}
.published{border-color:#3f6b3f;color:#7ec77e}.staged{border-color:#7a6a3a;color:#d4af4a}
.d{color:#6f6a5e;font-size:.8rem;white-space:nowrap}
textarea{width:100%;min-height:62vh;background:#1b1914;color:#efe9dd;border:1px solid #3a352c;
border-radius:4px;padding:1rem;font:14px/1.6 ui-monospace,Menlo,monospace;resize:vertical}
button{background:#7a2e1e;color:#fff;border:0;border-radius:4px;padding:.65rem 1.4rem;
font-size:1rem;cursor:pointer}
button:hover{background:#9a3a26}
.bar{display:flex;gap:1rem;align-items:center;margin-top:1rem;flex-wrap:wrap}
.ok{color:#7ec77e}.err{color:#e0937c;white-space:pre-wrap}
li small{display:block;color:#6f6a5e;font-size:.75rem;font-weight:400}
.find{display:flex;gap:.6rem;margin:0 0 .4rem}
input,select,.words textarea{width:100%;background:#1b1914;color:#efe9dd;border:1px solid #3a352c;
border-radius:4px;padding:.55rem .7rem;font:1rem/1.55 ui-serif,Georgia,serif}
select{width:auto}
.find input{flex:1;font-family:inherit}
.words textarea{min-height:0;field-sizing:content;resize:vertical}
.words textarea.tbl{font:13px/1.5 ui-monospace,Menlo,monospace;white-space:pre;overflow-x:auto}
input:focus,textarea:focus,select:focus{outline:2px solid #e0937c;outline-offset:1px;border-color:transparent}
.f{margin:.55rem 0;scroll-margin-top:1rem}
.f:target input,.f:target textarea{border-color:#d4af4a;background:#26221b}
.f label{display:block;color:#a9a294;font-size:.8rem;margin:.9rem 0 .2rem}
.f small{display:block;color:#6f6a5e;font-size:.78rem;margin:.15rem 0 0}
input.h{font-weight:700;font-size:1.25rem;margin-top:1.1rem}
input.h3,input.h4,input.h5,input.h6{font-size:1.05rem}
.fig{color:#6f6a5e;font-size:.8rem;border-left:2px solid #3a352c;padding:.1rem 0 .1rem .7rem;margin:.7rem 0}
.words .bar{position:sticky;bottom:0;background:#14130f;padding:.8rem 0;border-top:1px solid #26221b}
.hit{display:block}.hit p{margin:.15rem 0 0;color:#a9a294;font-size:.9rem}
mark{background:#d4af4a;color:#14130f;border-radius:2px;padding:0 .1em}
`;

const page = (title, body, extraHead = "") =>
  new Response(
    `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">${extraHead}
<title>${title}</title><style>${CSS}</style></head><body><div class="w">${body}</div></body></html>`,
    { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" } },
  );

const esc = (s) =>
  String(s).replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const back = '<p><a href="/admin">&larr; everything</a></p>';

const edit = (path, extra = "") => `/admin?path=${encodeURIComponent(path)}${extra}`;

/** How many rows a box needs to show its text without scrolling. */
const rows = (text) => text.split("\n").reduce((n, line) => n + Math.max(1, Math.ceil(line.length / 78)), 0);

/** A file's words as form fields, one per part, named v<index>. */
function fields(path, parts) {
  const isToml = path.endsWith(".toml");
  let body = -1;
  parts.forEach((p, i) => { if (p.top) body = i; });
  const hasTop = body >= 0;
  let html = hasTop ? "<h2>The top of the page</h2>" : "";
  let section = null;
  let opened = false;
  parts.forEach((p, i) => {
    if (hasTop && !opened && i > body && p.edit) { html += "<h2>The page</h2>"; opened = true; }
    if (!p.edit) {
      const what = !isToml && i > body ? describe(p.raw) : null;
      if (what) html += `<p class="fig">${esc(what)}</p>`;
      return;
    }
    const id = `i${p.index}`;
    const at = `name="v${p.index}" id="${id}"`;
    const box = (cls, n, aria) => `<textarea ${at} rows="${n}" spellcheck="true"${cls ? ` class="${cls}"` : ""}${
      aria ? ` aria-label="${aria}"` : ""}>${esc(p.value)}</textarea>`;
    const line = (cls, aria) => `<input ${at} value="${esc(p.value)}" spellcheck="true"${cls ? ` class="${cls}"` : ""}${
      aria ? ` aria-label="${aria}"` : ""}>`;
    let inner;
    if (p.kind === "toml") {
      if (p.section !== section) { section = p.section; html += `<h2>${esc(section)}</h2>`; }
      inner = `<label for="${id}">${esc(p.label.replace(/_/g, " "))}</label>${
        p.value.length > 70 ? box("", rows(p.value)) : line("")}${p.hint ? `<small>${esc(p.hint)}</small>` : ""}`;
    } else if (p.kind === "status") {
      inner = `<label for="${id}">Status</label><select ${at}>${STATUSES.map((s) =>
        `<option${s === p.value ? " selected" : ""}>${s}</option>`).join("")}</select>
        <small>staged: not public. published: live. archived: kept, shown nowhere.</small>`;
    } else if (p.kind === "field") {
      inner = `<label for="${id}">${esc(p.label)}</label>${p.key === "summary" ? box("", rows(p.value)) : line("")}`;
    } else if (p.kind === "caption") {
      inner = `<label for="${id}">Caption</label>${box("", rows(p.value))}`;
    } else if (p.kind === "heading") {
      inner = line(`h h${p.level}`, "Heading");
    } else {
      inner = box(/^\s*\|/.test(p.value) ? "tbl" : "", rows(p.value), "Paragraph");
    }
    html += `<div class="f" id="s${p.index}">${inner}</div>`;
  });
  return html;
}

/** The editor for one file: its words, each in a box of its own. */
function wordsForm(path, text, sha) {
  return `<form method="POST" class="words">
    <input type="hidden" name="mode" value="words">
    <input type="hidden" name="path" value="${esc(path)}">
    <input type="hidden" name="sha" value="${esc(sha)}">
    ${fields(path, parse(path, text))}
    <div class="bar"><button type="submit">Save and publish</button>
    <span class="sub" style="margin:0">Saving commits to the site and
    publishes it once the checks pass.</span></div>
  </form>`;
}

/** The values a words form posted: part index -> text. */
function posted(form) {
  const values = new Map();
  for (const [key, value] of form) {
    const m = /^v(\d+)$/.exec(key);
    if (m) values.set(Number(m[1]), String(value));
  }
  return values;
}

/**
 * A words save that met a newer file. Nothing is written. Every posted text
 * the current file does not already hold is shown back, above a fresh editor.
 */
function staleWords(path, now, values) {
  const parts = parse(path, now.text);
  const held = new Set(parts.filter((p) => p.edit).map((p) => p.value));
  const mine = [...values.values()]
    .map((v) => clean({ kind: "block" }, v)).filter((v) => v && !held.has(v));
  return page("Not saved", `<h1>Not saved</h1>
    <p class="err">${esc(name(path, now.text))} changed since you opened it, so
    nothing was written over it. What you had that the current version does
    not is below: copy what you need into the current one, then save.</p>
    <p class="sub">Yours, not saved</p>
    <div class="words">${mine.map((v) => `<div class="f"><textarea readonly rows="${rows(v)}">${esc(v)}</textarea></div>`).join("")
      || '<p class="sub">Nothing differs from the current version.</p>'}</div>
    <h2>The current version (this is what saving writes)</h2>
    ${wordsForm(path, now.text, now.sha)}${back}`);
}

/** A phrase where it was found, with the phrase marked. */
function snippet(value, at, length) {
  const from = Math.max(0, at - 70);
  const to = Math.min(value.length, at + length + 70);
  return `${from ? "…" : ""}${esc(value.slice(from, at))}<mark>${esc(value.slice(at, at + length))}</mark>${
    esc(value.slice(at + length, to))}${to < value.length ? "…" : ""}`;
}

const findBox = (q = "") => `<form class="find" method="GET" action="/admin">
  <input type="search" name="q" value="${esc(q)}" placeholder="Find any words on the site" aria-label="Find any words on the site"${q ? "" : " autofocus"}>
  <button type="submit">Find</button></form>`;

/** GitHub being down or the token being dead is a page, not a Worker crash. */
export async function handle(request, env, email) {
  try {
    return await respond(request, env, email);
  } catch (e) {
    const res = page("Error", `<h1>Something went wrong</h1><p class="err">${esc(e.message)}</p>${back}`);
    return new Response(res.body, { status: 502, headers: res.headers });
  }
}

async function respond(request, env, email) {
  const url = new URL(request.url);

  if (!env.GITHUB_TOKEN || !env.GITHUB_REPO) {
    return page("Admin", `<h1>Not configured</h1><p class="err">GITHUB_TOKEN or
      GITHUB_REPO is unset on the Worker. Set them with
      <code>wrangler secret put GITHUB_TOKEN</code>.</p>`);
  }

  if (request.method === "POST") {
    // A form on another site must not be able to post an edit with your
    // Access cookie attached.
    if (request.headers.get("origin") !== url.origin) {
      return new Response("cross-site post refused", { status: 403 });
    }
    const form = await request.formData();
    const path = form.get("path");
    if (!editable(path)) return new Response("not an editable file", { status: 400 });
    if (form.get("mode") === "words") {
      // Only the boxes come back. The rest of the file is read again here
      // and must be the version the boxes were cut from.
      const values = posted(form);
      const now = await getFile(env, path);
      if (now.sha !== form.get("sha")) return staleWords(path, now, values);
      const text = apply(parse(path, now.text), values);
      if (text === now.text) {
        return page("Nothing changed", `<h1>Nothing changed</h1>
          <p class="sub">Every box matched the page as it is, so nothing was saved.</p>
          <p><a href="${esc(edit(path))}">edit again</a> &middot; <a href="/admin">everything</a></p>`);
      }
      try {
        const commit = await saveFile(env, path, text, now.sha);
        return Response.redirect(`${url.origin}/admin?done=${commit}&path=${encodeURIComponent(path)}`, 303);
      } catch (e) {
        if (e instanceof Stale) return staleWords(path, await getFile(env, path), values);
        return page("Error", `<h1>Not saved</h1><p class="err">${esc(e.message)}</p>${back}`);
      }
    }
    try {
      // A browser submits a textarea with CRLF line endings, whatever the
      // file had. The repository's text is LF; the first save from here
      // rewrote every line of the landing page's words.
      const text = String(form.get("text") ?? "").replace(/\r\n?/g, "\n");
      const commit = await saveFile(env, path, text, form.get("sha"));
      return Response.redirect(`${url.origin}/admin?done=${commit}&path=${encodeURIComponent(path)}`, 303);
    } catch (e) {
      if (e instanceof Stale) {
        const now = await getFile(env, path);
        return page("Not saved", `<h1>Not saved</h1>
          <p class="err">${esc(label(path))} changed since you opened it, so your
          version was not written over it. Both are below: copy what you need
          from yours into the current one, then save.</p>
          <form method="POST">
            <input type="hidden" name="path" value="${esc(path)}">
            <input type="hidden" name="sha" value="${esc(now.sha)}">
            <p class="sub">The current version (this is what saving writes)</p>
            <textarea name="text" spellcheck="true">${esc(now.text)}</textarea>
            <p class="sub">Yours, not saved</p>
            <textarea readonly>${esc(form.get("text"))}</textarea>
            <div class="bar"><button type="submit">Save</button></div>
          </form>${back}`);
      }
      return page("Error", `<h1>Not saved</h1><p class="err">${esc(e.message)}</p>${back}`);
    }
  }

  const done = url.searchParams.get("done");
  const path = url.searchParams.get("path");

  if (done && /^[0-9a-f]{40}$/.test(done)) {
    const run = await runFor(env, done);
    const hit = editable(path);
    const settled = run.state === "live" || run.state === "refused";
    return page("Saved", `<h1>Saved</h1>
      <p class="sub">Committed <code>${esc(done.slice(0, 7))}</code>${hit ? ` to ${esc(label(path))}` : ""}.</p>
      <p class="${run.state === "refused" ? "err" : "ok"}"><b>${esc(run.state)}</b>: ${esc(run.detail)}
      ${run.url ? `<a href="${esc(run.url)}">the build</a>` : ""}</p>
      ${settled ? "" : '<p class="sub">This page checks again every 15 seconds.</p>'}
      <p>${hit ? `<a href="${esc(edit(path))}">edit again</a> &middot;
         <a href="${esc(hit.live)}">the page</a> &middot; ` : ""}<a href="/admin">everything</a></p>`,
      settled ? "" : '<meta http-equiv="refresh" content="15">');
  }

  if (path) {
    const hit = editable(path);
    if (!hit) return new Response("not an editable file", { status: 400 });
    const { text, sha } = await getFile(env, path);
    const f = facts(text);
    const raw = url.searchParams.get("raw") === "1";
    return page(`Edit ${label(path)}`, `
      <h1>${esc(name(path, text))}</h1>
      <p class="sub"><a href="/admin">&larr; everything</a> &middot;
        <a href="${esc(hit.live)}">the page</a> &middot;
        ${raw ? `<a href="${esc(edit(path))}">just the words</a>`
              : `<a href="${esc(edit(path, "&raw=1"))}">the whole file</a>`}
        ${f.status ? `&middot; <span class="badge ${esc(f.status)}">${esc(f.status)}</span>` : ""}
</p>
      ${raw ? `<form method="POST">
        <input type="hidden" name="path" value="${esc(path)}">
        <input type="hidden" name="sha" value="${esc(sha)}">
        <textarea name="text" spellcheck="true">${esc(text)}</textarea>
        <div class="bar"><button type="submit">Save and publish</button>
        <span class="sub" style="margin:0">Saving commits to the site and
        publishes it once the checks pass.</span></div>
      </form>` : wordsForm(path, text, sha)}`);
  }

  // ?page=/projects/fambam/ (or the whole address): the editor for that page.
  const want = url.searchParams.get("page");
  let note = "";
  if (want) {
    let at = "";
    try { at = new URL(want, url.origin).pathname; } catch { at = ""; }
    if (at && !at.endsWith("/")) at += "/";
    const found = (await listFiles(env)).find((f) => f.live === at);
    if (found) return Response.redirect(`${url.origin}${edit(found.path)}`, 302);
    note = `<p class="err">No page to edit at ${esc(want)}. Pick it below, or search for its words.</p>`;
  }

  const files = await loadAll(env);

  const q = (url.searchParams.get("q") || "").trim();
  if (q) {
    const needle = q.toLowerCase();
    let count = 0;
    const blocks = files.map((f) => {
      const parts = parse(f.path, f.text);
      const hits = [];
      for (const p of parts) {
        if (!p.edit || p.kind === "status") continue;
        const at = p.value.toLowerCase().indexOf(needle);
        if (at >= 0) hits.push(`<li><a class="hit" href="${esc(edit(f.path))}#s${p.index}">${
          p.label ? `<small>${esc((p.section ? `${p.section}: ` : "") + p.label.replace(/_/g, " "))}</small>` : ""}
          <p>${snippet(p.value, at, q.length)}</p></a></li>`);
      }
      count += hits.length;
      const buried = !hits.length && parts.some((p) => !p.edit && p.raw.toLowerCase().includes(needle));
      if (buried) hits.push(`<li><span class="d">Only inside a figure or a setting:
        <a href="${esc(edit(f.path, "&raw=1"))}">the whole file</a></span></li>`);
      return hits.length ? `<h2>${esc(name(f.path, f.text))}</h2><ul>${hits.join("")}</ul>` : "";
    }).join("");
    return page(`Find ${q}`, `<h1>Find</h1>${findBox(q)}
      <p class="sub">${count} place${count === 1 ? "" : "s"} &middot; <a href="/admin">everything</a></p>
      ${blocks || '<p class="sub">Those words are not on the site.</p>'}`);
  }

  const groups = {};
  for (const f of files) (groups[f.group] ||= []).push(f);
  const section = (title) => (groups[title] || []).length ? `<h2>${esc(title)}</h2><ul>${
    groups[title].map((f) => {
      const status = facts(f.text).status;
      return `<li><b><a href="${esc(edit(f.path))}">${esc(name(f.path, f.text))}</a>
        <small>${esc(label(f.path))}</small></b>${
        status && status !== "published" ? `<span class="badge ${esc(status)}">${esc(status)}</span>` : ""}
        <a class="d" href="${esc(f.live)}">view</a></li>`;
    }).join("")}</ul>` : "";
  const token = expiry(files.expires);
  return page("Admin", `<h1>Edit</h1>
    <p class="sub">${files.length} pages &middot; signed in as ${esc(email || "unknown")}</p>
    ${token ? `<p class="${token.soon ? "err" : "sub"}">${esc(token.text)}</p>` : ""}
    ${note}${findBox()}
    ${section("Side projects")}${section("Writing")}${section("Site words")}`);
}
