/**
 * The words of a file, apart from everything else in it.
 *
 * A page's file holds front matter, HTML figures, charts drawn as SVG and
 * generated card grids as well as sentences; one essay is 134 KB of which a
 * tenth is prose. The editor showed all of it in one box, and finding a
 * sentence meant reading markup. `parse` cuts a file into PARTS: the ones a
 * person writes (a title, a paragraph, a heading, a caption, a phrase in
 * site.toml) and the fixed text between them.
 *
 * THE INVARIANT: the parts' `raw` strings, joined, are the file, byte for
 * byte. `apply` replaces the raw of an edited part and nothing else, so a
 * save from the editor cannot touch a figure, a key it does not show or a
 * line ending. A test round-trips every file under content/.
 *
 * What counts as words is deliberately narrow. Anything this cannot classify
 * with confidence stays fixed, and is still reachable in the whole-file
 * editor.
 */

// Front-matter keys whose value is a sentence a visitor reads.
const FIELDS = {
  title: "Title",
  subtitle: "Subtitle (one line under the title)",
  summary: "Summary (the abstract, and the line in lists)",
  trail: "Its name in the line of pages",
  banner_alt: "What the banner picture shows",
  portrait_alt: "What the portrait shows",
};
export const STATUSES = ["staged", "published", "archived"];

class Parts {
  constructor() { this.list = []; }
  fixed(raw) {
    if (!raw) return;
    const last = this.list[this.list.length - 1];
    if (last && !last.edit) last.raw += raw;
    else this.list.push({ raw });
  }
  edit(raw, value, meta) {
    this.list.push({ raw, value, edit: true, ...meta });
  }
}

/** [{raw}, {raw, edit: true, value, kind, label, …}, …] */
export function parse(path, text) {
  const parts = new Parts();
  if (path.endsWith(".toml")) toml(text, parts); else markdown(text, parts);
  let n = 0;
  for (const p of parts.list) if (p.edit) p.index = n++;
  return parts.list;
}

/**
 * The file with some parts rewritten. `values` maps a part's index to its
 * new text; a value equal to what the part held leaves its bytes alone.
 */
export function apply(parts, values) {
  return parts.map((p) => {
    if (!p.edit || !values.has(p.index)) return p.raw;
    const value = clean(p, values.get(p.index));
    return value === p.value ? p.raw : encode(p, value);
  }).join("");
}

/** What a form field's text becomes before it is compared or written. */
export function clean(part, text) {
  const lf = String(text ?? "").replace(/\r\n?/g, "\n");
  if (part.kind === "block") return lf.replace(/^(?:[ \t]*\n)+|(?:\n[ \t]*)+$/g, "");
  return lf.replace(/\s*\n\s*/g, " ").trim();
}

function encode(part, value) {
  switch (part.kind) {
    case "toml": return JSON.stringify(value);
    case "status": return STATUSES.includes(value) ? value : part.raw;
    case "field":
      if (part.quote) return part.quote + value + part.quote;
      return /^[\p{L}\p{N}][^:#"']*$/u.test(value) || value === "" ? value : `"${value}"`;
    case "heading": return value ? part.prefix + value : "";
    default: return value;
  }
}

// ---- site.toml: every `key = "phrase"` line.

function toml(text, parts) {
  let section = "";
  let hint = [];
  const lines = text.split("\n");
  lines.forEach((line, i) => {
    const nl = i < lines.length - 1 ? "\n" : "";
    const head = /^\[([\w.-]+)\]\s*$/.exec(line);
    const pair = /^([\w-]+)(\s*=\s*)(".*")(\s*)$/.exec(line);
    let value = null;
    if (pair) { try { value = JSON.parse(pair[3]); } catch { value = null; } }
    if (typeof value === "string") {
      parts.fixed(pair[1] + pair[2]);
      parts.edit(pair[3], value, { kind: "toml", label: pair[1], section, hint: hint.join(" ") });
      parts.fixed(pair[4] + nl);
      hint = [];
      return;
    }
    if (head) section = head[1];
    const note = /^#\s?(.*)$/.exec(line);
    if (note && section) hint.push(note[1]); else hint = [];
    parts.fixed(line + nl);
  });
}

// ---- A page: front matter, then a body of blocks.

const FENCE = /^ {0,3}(`{3,}|~{3,})/;

function markdown(text, parts) {
  const lines = text.split("\n");
  const n = lines.length;
  const tok = (i) => lines[i] + (i < n - 1 ? "\n" : "");
  let i = 0;

  if (lines[0].trim() === "---") {
    let end = 1;
    while (end < n && lines[end].trim() !== "---") end++;
    parts.fixed(tok(0));
    for (i = 1; i < end; i++) {
      const m = /^([a-z_]+)(:[ \t]*)(.*?)([ \t]*)$/.exec(lines[i]);
      if (m && m[1] === "status" && STATUSES.includes(m[3])) {
        parts.fixed(m[1] + m[2]);
        parts.edit(m[3], m[3], { kind: "status", label: "Status", top: true });
        parts.fixed(m[4] + (i < n - 1 ? "\n" : ""));
      } else if (m && FIELDS[m[1]]) {
        const q = m[3].length >= 2 && m[3][0] === m[3][m[3].length - 1] && "\"'".includes(m[3][0]) ? m[3][0] : "";
        parts.fixed(m[1] + m[2]);
        parts.edit(m[3], q ? m[3].slice(1, -1) : m[3],
                   { kind: "field", label: FIELDS[m[1]], key: m[1], quote: q, top: true });
        parts.fixed(m[4] + (i < n - 1 ? "\n" : ""));
      } else {
        parts.fixed(tok(i));
      }
    }
    if (end < n) parts.fixed(tok(end));
    i = end + 1;
  }

  // Between `<!-- name:start -->` and `<!-- name:end -->` a tool wrote
  // everything (Fambam's card grids): nothing in there is offered.
  let generated = false;
  while (i < n) {
    if (lines[i].trim() === "") { parts.fixed(tok(i)); i++; continue; }

    const fence = FENCE.exec(lines[i]);
    if (fence) {
      const close = new RegExp(`^ {0,3}${fence[1][0]}{${fence[1].length},}\\s*$`);
      let k = i + 1;
      while (k < n && !close.test(lines[k])) k++;
      for (; i <= k && i < n; i++) parts.fixed(tok(i));
      continue;
    }

    let k = i;
    while (k < n && lines[k].trim() !== "" && !(k > i && FENCE.test(lines[k]))) k++;
    const first = lines[i];

    if (generated || /^\s*</.test(first)) {
      for (; i < k; i++) {
        if (/^<!--.*:start\s*-->\s*$/.test(lines[i])) generated = true;
        if (/^<!--.*:end\s*-->\s*$/.test(lines[i])) { generated = false; parts.fixed(tok(i)); continue; }
        if (generated) { parts.fixed(tok(i)); continue; }
        let at = 0;
        const line = tok(i);
        for (const m of line.matchAll(/<figcaption>(.+?)<\/figcaption>/g)) {
          const start = m.index + "<figcaption>".length;
          parts.fixed(line.slice(at, start));
          parts.edit(m[1], m[1], { kind: "caption", label: "Caption" });
          at = start + m[1].length;
        }
        parts.fixed(line.slice(at));
      }
      continue;
    }

    // An equation, indented code: not words.
    if (/^\$\$/.test(first) || /^(?: {4}|\t)/.test(first)) {
      for (; i < k; i++) parts.fixed(tok(i));
      continue;
    }

    const heading = k === i + 1 && /^(#{1,6} +)(.*?)\s*$/.exec(first);
    if (heading && heading[2]) {
      parts.edit(heading[1] + heading[2], heading[2],
                 { kind: "heading", prefix: heading[1], level: heading[1].trim().length });
      parts.fixed(tok(i).slice(heading[1].length + heading[2].length));
    } else {
      const raw = lines.slice(i, k).join("\n");
      parts.edit(raw, raw, { kind: "block" });
      parts.fixed(k < n ? "\n" : "");
    }
    i = k;
  }
}

/**
 * One line naming what a fixed stretch of a body holds, for the editor to
 * show in its place: "Chart: …", "Picture: …", or null for blank space.
 */
export function describe(raw) {
  if (!raw.trim()) return null;
  const said = /(?:aria-label|alt)="([^"]{1,400})"/.exec(raw);
  const what = /<svg/.test(raw) ? "Chart" : /<img|<picture|<video/.test(raw) ? "Picture"
    : /^\s*\$\$/m.test(raw) ? "Equation" : FENCE.test(raw.trimStart()) ? "Code"
    : /<table/.test(raw) ? "Table" : null;
  if (!what) return null;
  const pictures = (raw.match(/<img/g) || []).length;
  if (pictures > 1) return `${pictures} pictures`;
  if (!said) return what;
  const text = said[1].length > 90 ? `${said[1].slice(0, 90).trimEnd()}…` : said[1];
  return `${what}: ${text}`;
}
