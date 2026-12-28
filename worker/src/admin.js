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
 */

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
  [new RegExp(`^content/fragments/(${SLUG})\\.md$`), "Site words", () => "/"],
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
      <p>${hit ? `<a href="/admin?path=${encodeURIComponent(path)}">edit again</a> &middot;
         <a href="${esc(hit.live)}">the page</a> &middot; ` : ""}<a href="/admin">everything</a></p>`,
      settled ? "" : '<meta http-equiv="refresh" content="15">');
  }

  if (path) {
    const hit = editable(path);
    if (!hit) return new Response("not an editable file", { status: 400 });
    const { text, sha } = await getFile(env, path);
    const f = facts(text);
    return page(`Edit ${label(path)}`, `
      <h1>${esc(f.title || label(path))}</h1>
      <p class="sub"><a href="/admin">&larr; everything</a> &middot;
        <a href="${esc(hit.live)}">the page</a>
        ${f.status ? `&middot; <span class="badge ${esc(f.status)}">${esc(f.status)}</span>` : ""}
</p>
      <form method="POST">
        <input type="hidden" name="path" value="${esc(path)}">
        <input type="hidden" name="sha" value="${esc(sha)}">
        <textarea name="text" spellcheck="true">${esc(text)}</textarea>
        <div class="bar"><button type="submit">Save and publish</button>
        <span class="sub" style="margin:0">Saving commits to the site and
        publishes it once the checks pass.</span></div>
      </form>`);
  }

  const files = await listFiles(env);
  const groups = {};
  for (const f of files) (groups[f.group] ||= []).push(f);
  const section = (name) => (groups[name] || []).length ? `<h2>${esc(name)}</h2><ul>${
    groups[name].map((f) => `<li><b><a href="/admin?path=${encodeURIComponent(f.path)}">${
      esc(label(f.path))}</a></b><a class="d" href="${esc(f.live)}">view</a></li>`).join("")}</ul>` : "";
  const token = expiry(files.expires);
  return page("Admin", `<h1>Edit</h1>
    <p class="sub">${files.length} files &middot; signed in as ${esc(email || "unknown")}</p>
    ${token ? `<p class="${token.soon ? "err" : "sub"}">${esc(token.text)}</p>` : ""}
    ${section("Side projects")}${section("Writing")}${section("Site words")}`);
}
