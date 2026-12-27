"""The stylesheet, as one Python constant.

CSS lives here rather than in a .css file so that `stylesheet_version()` can
content-hash it and every page's <link> is cache-busted automatically. There is
no version integer for anyone to forget to bump; the committed docs/site.css is
a build artifact, and a test asserts it matches this constant so a hand-edit to
the output is caught rather than silently overwritten on the next build.

EVERY TOKEN IS NAMESPACED --sm-*, AND THAT IS ENFORCED BY A TEST.

The sibling mana-map repo carries two token sets — a dark web one in
viz/css/tokens.css and a light print one in pilot/poh_design.py — with a
comment insisting one is "a port, not a fork" of the other. That comment is a
scar: keeping them in sync by hand has already gone wrong twice, inside a
single repository where at least `grep` reaches both copies. Across two
repositories it is strictly worse.

So this is a PERMANENT FORK, and the namespace is what makes the decision
enforceable rather than documentary: a `--poh-` or a bare `--paper` pasted in
from either of those files fails tests/test_design_tokens.py immediately.

The register is editorial. A warm off-white ground, a serif for reading, a
measure around 46rem, figures that carry real captions, and print rules that
are actually print rules rather than @media print cosmetics — because 17,000
words of technical writing is the job, and some of it people will want on
paper.
"""

import hashlib

from . import spec

_TOKENS = """
:root {
  /* Ground and ink. Warm, not blue-white: a paper-like ground is easier on the
     eye for long-form than #fff, and it photographs and prints honestly. */
  --sm-paper:      #fbfaf7;
  --sm-paper-sunk: #f3f1ea;
  --sm-ink:        #1b1a17;
  --sm-ink-soft:   #5f5b52;
  /* Faint is still TEXT (datelines, captions, the footer), so it holds 4.5:1
     on the paper and on the sunk ground in both schemes. It was 3.4:1. */
  --sm-ink-faint:  #726d62;
  --sm-rule:       #ddd8cc;
  --sm-rule-soft:  #ebe7dd;

  /* One accent, used sparingly: links, the current nav item, figure numbers. */
  --sm-accent:      #7a2e1e;
  --sm-accent-soft: #a8543e;

  /* A departure -- a link that leaves this site entirely, such as the Mana Map
     subdomain. Styled to say so rather than pretending to be internal nav. */
  --sm-depart:     #2f4858;

  --sm-serif: ui-serif, "Iowan Old Style", "Palatino Linotype", Palatino,
              Georgia, Cambria, "Times New Roman", serif;
  --sm-sans:  ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI",
              Roboto, Helvetica, Arial, sans-serif;
  --sm-mono:  ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas,
              "Liberation Mono", monospace;

  /* The landing page's opening. Tune here, not in the rules. */
  --sm-banner-height:   68%;     /* of the first screen */
  --sm-banner-veil:     34%;     /* how much page colour lies over the photo's foot.
                                    Light paper washes a pale photo out, so less
                                    here than in the dark scheme below. */
  --sm-stage-foot:      4rem;    /* space under the opening words */

  /* The picture viewer is dark in both schemes. */
  --sm-viewer-room: #0d0c0b;
  --sm-viewer-ink:  #ece7dc;
  --sm-viewer-line: rgba(236, 231, 220, 0.22);

  --sm-emblem-width: clamp(8.5rem, 17vw, 12.5rem);
  --sm-emblem: none;             /* the file; set on the element from home.md */

  --sm-measure: MEASURE;
  --sm-wide:    62rem;
  --sm-step:    1.55;

  /* THE TYPE SCALE for everything that is not reading text. There were 22
     distinct sizes between 0.66 and 1.24rem, each chosen on the spot, and
     the gallery's labels had drifted to 0.7rem faint grey on their own.
     Four steps; a new control picks one rather than inventing a fifth. */
  --sm-text-xs: 0.72rem;   /* counts, badges, kickers, facet headings */
  --sm-text-sm: 0.8rem;    /* datelines, nav, captions, pills, footer */
  --sm-text-md: 0.9rem;    /* bylines, blurbs, tables, code blocks */
  --sm-text-lg: 1.1rem;    /* the wordmark, door and card titles, the intro */
  /* Three trackings: uppercase labels, the wider kicker, and buttons. */
  --sm-track-label: 0.08em;
  --sm-track-wide:  0.11em;

  /* Both schemes are real, so native controls and scrollbars follow the
     paper rather than staying light on a dark page. */
  color-scheme: light dark;
}

/* A restrained dark variant. The light palette above stays canonical -- it is
   what prints and what the design was drawn against -- but a site people read
   at night should not flashbang them. Only tokens are redefined; no rule below
   this point knows which scheme it is in. */
@media (prefers-color-scheme: dark) {
  :root {
    --sm-paper:      #161513;
    --sm-paper-sunk: #1e1c19;
    --sm-ink:        #ece7dc;
    --sm-ink-soft:   #a9a294;
    --sm-ink-faint:  #8a8375;
    --sm-rule:       #3a352c;
    --sm-rule-soft:  #2a261f;
    --sm-accent:     #e0937c;
    --sm-accent-soft:#c9755c;
    --sm-depart:     #8fb3c7;
    --sm-banner-veil: 70%;
  }
}
"""

_BASE = """
*, *::before, *::after { box-sizing: border-box; }

html { -webkit-text-size-adjust: 100%; }

body {
  margin: 0;
  /* The footer sits at the foot of the window on a page shorter than it (the
     404 page, a short list) and after the content everywhere else. */
  min-height: 100vh; min-height: 100svh;
  display: flex; flex-direction: column;
  background: var(--sm-paper);
  color: var(--sm-ink);
  font-family: var(--sm-serif);
  font-size: 1.125rem;
  line-height: var(--sm-step);
  text-rendering: optimizeLegibility;
  -webkit-font-smoothing: antialiased;
}

.sm-trim { max-width: var(--sm-measure); margin: 0 auto; padding: 0 1.5rem; }
.sm-wide { max-width: var(--sm-wide);    margin: 0 auto; padding: 0 1.5rem; }
/* A piece that asked for the whole window. No maximum: it lays itself out. */
.sm-full { margin: 0 auto; padding: 0 1.5rem; }

a { color: var(--sm-accent); text-decoration-thickness: 1px; text-underline-offset: 2px; }
a:hover { color: var(--sm-accent-soft); }

/* <main> is a flex item with auto side margins, which would shrink it to its
   content; the width keeps it filling the column up to its own maximum. */
main { flex: 1 0 auto; width: 100%; }

hr { border: 0; border-top: 1px solid var(--sm-rule); margin: 2.5rem 0; }

img, video { max-width: 100%; height: auto; }

/* THE hidden ATTRIBUTE ONLY WORKS IF NOTHING OVERRIDES IT.
   `hidden` hides an element because the BROWSER's stylesheet says
   [hidden] { display: none }. Any author rule that sets display on the same
   element wins, because author origin beats user-agent origin -- so
   `.sm-lightbox { display: flex }` left a fixed, full-screen, opaque overlay
   permanently on top of the gallery, and `.sm-tile { display: block }` made
   the filter buttons do nothing visible while the JS dutifully set
   tile.hidden. One missing line, three broken features, and every one of them
   looked like a JavaScript bug.
   !important because the whole point is to beat every later display rule. */
[hidden] { display: none !important; }

/* ONE FOCUS RING, in the accent, on every focusable thing. There was none,
   so keyboard readers got the browser's blue default against a warm page --
   and on the gallery's dark tiles, nothing visible at all. */
:focus-visible { outline: 2px solid var(--sm-accent); outline-offset: 2px; }

/* The first thing in the tab order, and invisible until it has focus. */
.sm-skip {
  position: absolute; left: 1rem; top: -4rem; z-index: 60;
  padding: 0.5rem 0.9rem; background: var(--sm-ink); color: var(--sm-paper);
  font-family: var(--sm-sans); font-size: var(--sm-text-sm); text-decoration: none;
  border-radius: 0 0 3px 3px;
}
.sm-skip:focus { top: 0; }

/* An outbound link in prose says so, with the same arrow the nav uses for a
   departure. The class was emitted on every one for a year and styled on
   none of them. */
.sm-prose a.sm-external::after {
  content: "\\2197"; font-size: 0.7em; margin-left: 0.15em; vertical-align: 0.2em;
}

/* Nothing moves on its own for a reader who asked it not to. The gallery's
   hover rotation and the lightbox's slideshow check the same query in JS. */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    transition-duration: 0.01ms !important; animation-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
"""

_CHROME = """
.sm-head { border-bottom: 1px solid var(--sm-rule); margin-bottom: 3rem; }
.sm-head-inner {
  display: flex; flex-wrap: wrap; align-items: baseline;
  gap: 0.6rem 1.6rem; padding: 1.4rem 1.5rem;
  max-width: var(--sm-wide); margin: 0 auto;
}
.sm-wordmark {
  font-family: var(--sm-serif); font-size: var(--sm-text-lg); font-weight: 600;
  letter-spacing: 0.01em; color: var(--sm-ink); text-decoration: none;
  margin-right: auto;
}
.sm-nav { display: flex; flex-wrap: wrap; gap: 1.25rem; }
.sm-nav a {
  font-family: var(--sm-sans); font-size: var(--sm-text-sm); letter-spacing: var(--sm-track-label);
  text-transform: uppercase; text-decoration: none; color: var(--sm-ink-soft);
}
.sm-nav a:hover { color: var(--sm-accent); }
.sm-nav a[aria-current="page"] { color: var(--sm-ink); border-bottom: 2px solid var(--sm-accent); }

/* A DEPARTURE, not navigation. Mana Map is a different origin and a different
   visual world; the arrow and the colour say you are leaving. */
.sm-nav a.sm-depart { color: var(--sm-depart); }
.sm-nav a.sm-depart::after { content: " \\2197"; font-size: 0.9em; }

.sm-foot {
  border-top: 1px solid var(--sm-rule); margin-top: 5rem; padding: 2rem 0 3rem;
  font-family: var(--sm-sans); font-size: var(--sm-text-sm); color: var(--sm-ink-faint);
}
/* The same box as .sm-head-inner, so the footer starts on the header's edge. */
.sm-foot-inner { max-width: var(--sm-wide); margin: 0 auto; padding: 0 1.5rem;
                 display: flex; flex-wrap: wrap; gap: 0.5rem 1.5rem; }
.sm-foot a { color: var(--sm-ink-soft); }
"""

_PROSE = """
.sm-title {
  font-size: clamp(2rem, 5vw, 2.9rem); line-height: 1.12; font-weight: 600;
  letter-spacing: -0.015em; margin: 0 0 0.6rem;
}
.sm-dateline {
  font-family: var(--sm-sans); font-size: var(--sm-text-sm); letter-spacing: var(--sm-track-label);
  text-transform: uppercase; color: var(--sm-ink-faint); margin: 0 0 2.5rem;
}
.sm-dateline a { color: var(--sm-ink-soft); text-decoration: none; }
.sm-dateline a:hover { color: var(--sm-accent); }

/* THE PROVENANCE MARK. It rides in the dateline and in list rows, in their
   small capitals, one step darker than the date beside it: it is a statement
   about the piece and should be findable, and it is not a badge. No box, no
   colour, no icon. */
.sm-mark { color: var(--sm-ink-soft); white-space: nowrap; }
.sm-mark a { color: inherit; text-decoration: none; border-bottom: 1px solid var(--sm-rule); }
.sm-mark a:hover { color: var(--sm-accent); border-color: var(--sm-accent); }

.sm-lede { font-size: 1.24rem; line-height: 1.5; color: var(--sm-ink-soft); margin: 0 0 2.5rem; }
/* A PIECE'S HEAD READS AS ONE BLOCK: title, subtitle, date, trail, abstract.
   The date and the trail are the same small capitals and sat 40px apart, as
   if they were two things; together they are the piece's fine print. */
.sm-dateline:has(+ .sm-trail) { margin-bottom: 0.3rem; }
.sm-abstract { margin-bottom: 2rem; }
/* A piece's subtitle: one line between its title and its date. */
.sm-subtitle {
  font-size: 1.35rem; line-height: 1.35; font-style: italic; color: var(--sm-ink-soft);
  margin: -0.4rem 0 0.9rem;
}

.sm-prose > * + * { margin-top: 1.35em; }
.sm-prose h2 {
  font-size: 1.6rem; line-height: 1.2; font-weight: 600; letter-spacing: -0.01em;
  margin-top: 2.8em; margin-bottom: 0.2em;
}
.sm-prose h3 { font-size: 1.25rem; font-weight: 600; margin-top: 2.2em; margin-bottom: 0.2em; }
.sm-prose h4 { font-size: 1.05rem; font-weight: 600; margin-top: 2em; margin-bottom: 0.2em; }
.sm-prose h2 + *, .sm-prose h3 + *, .sm-prose h4 + * { margin-top: 0.4em; }

/* A heading anchor that is invisible until you want it. */
.sm-anchor {
  float: left; margin-left: -1.1em; padding-right: 0.35em;
  color: var(--sm-rule); text-decoration: none; opacity: 0;
  transition: opacity 0.12s ease-in;
}
:is(h2, h3, h4):hover .sm-anchor, .sm-anchor:focus { opacity: 1; }

.sm-prose blockquote {
  margin-left: 0; margin-right: 0; padding-left: 1.2rem;
  border-left: 2px solid var(--sm-rule); color: var(--sm-ink-soft); font-style: italic;
}
.sm-prose ul, .sm-prose ol { padding-left: 1.4rem; }
.sm-prose li + li { margin-top: 0.4em; }

.sm-prose table {
  width: 100%; border-collapse: collapse; font-size: var(--sm-text-md);
  font-family: var(--sm-sans);
}
.sm-prose th, .sm-prose td {
  text-align: left; padding: 0.5rem 0.7rem; border-bottom: 1px solid var(--sm-rule-soft);
}
.sm-prose th { font-weight: 600; border-bottom: 1px solid var(--sm-rule); }
.sm-table-scroll { overflow-x: auto; }

.sm-prose :not(pre) > code {
  font-family: var(--sm-mono); font-size: 0.87em;
  background: var(--sm-paper-sunk); padding: 0.12em 0.32em; border-radius: 3px;
}

/* Inline mathematics recovered from QuickLaTeX alt text. */
.sm-math { font-family: var(--sm-serif); font-style: italic; white-space: nowrap; }
/* A displayed equation (`$$...$$` alone in a paragraph): its own line,
   centred, scrolling sideways on a phone rather than overflowing. */
.sm-math-display { margin: 1.1em 0; overflow-x: auto; overflow-y: hidden; text-align: center; }
.sm-math-display math { font-size: 1.12em; }
"""

_FIGURES = """
figure { margin: 2.5rem 0; }
figure img, figure video { display: block; width: 100%; border-radius: 2px; }
/* A figure that should not fill the measure: a diagram meant to be taken in at once. */
.sm-figure-narrow img { max-width: 26rem; margin: 0 auto; }
.sm-figure-narrow figcaption { text-align: center; }
figcaption {
  font-family: var(--sm-sans); font-size: var(--sm-text-sm); line-height: 1.45;
  color: var(--sm-ink-faint); margin-top: 0.6rem;
}
figcaption b, figcaption strong { color: var(--sm-ink-soft); font-weight: 600; }

/* A picture with its table beside it: a card and what was read off it. Two
   children, always; one column on a phone. */
.sm-beside {
  display: grid; grid-template-columns: minmax(0, 13rem) minmax(0, 1fr);
  gap: 1.5rem; align-items: start; margin: 2.5rem 0;
}
.sm-beside > figure, .sm-beside > table { margin: 0; }
.sm-beside-wide { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
.sm-playing-card img { border-radius: 4.5%/3.2%; }
@media (max-width: 36rem) {
  .sm-beside { grid-template-columns: minmax(0, 1fr); }
  .sm-beside > .sm-playing-card { max-width: 15rem; }
}
/* A value a card cannot have, as against one that is zero or "no". */
.sm-absent { color: var(--sm-ink-faint); font-style: italic; }

/* A drawn diagram. It takes its colours from the page, so it is right in
   light and dark without a second file. */
.sm-diagram svg { display: block; width: 100%; height: auto; max-width: 34rem; margin: 0 auto; }
.sm-diagram text { font-family: var(--sm-sans); fill: var(--sm-ink); }
.sm-diagram .sm-d-soft { fill: var(--sm-ink-faint); }
.sm-diagram .sm-d-box { fill: var(--sm-paper-sunk); stroke: var(--sm-rule); }
.sm-diagram .sm-d-hot { fill: var(--sm-accent); }
.sm-diagram .sm-d-on-hot { fill: var(--sm-paper); }
.sm-diagram .sm-d-line { stroke: var(--sm-ink-faint); fill: none; }
.sm-diagram .sm-d-tip { fill: var(--sm-ink-faint); }
.sm-diagram .sm-d-hidden { fill: none; stroke: var(--sm-ink-faint); stroke-dasharray: 4 3; }
/* Geometry: an outline in ink, a shape filled faintly, what a step adds in
   the accent, a construction line dashed in the accent. */
.sm-diagram .sm-d-shape { fill: none; stroke: var(--sm-ink); stroke-width: 1.6; stroke-linejoin: round; }
.sm-diagram .sm-d-fill { fill: var(--sm-paper-sunk); stroke: var(--sm-ink); stroke-width: 1.4; stroke-linejoin: round; }
.sm-diagram .sm-d-new { fill: var(--sm-accent); stroke: var(--sm-accent); stroke-width: 1; stroke-linejoin: round; }
.sm-diagram .sm-d-cut { stroke: var(--sm-accent); stroke-width: 1.6; stroke-dasharray: 5 4; fill: none; }
.sm-diagram .sm-d-math { font-family: var(--sm-serif); font-style: italic; }
.sm-diagram .sm-d-label { fill: var(--sm-ink-soft); }
/* Charts: data in the accent and a few page colours, everything else pale.
   A series names its colour with sm-d-c1..c4 and is labelled in it. */
.sm-chart svg { max-width: 40rem; }
/* ON A PHONE A CHART KEEPS ITS SIZE AND SCROLLS SIDEWAYS. Scaled to a 342px
   column its 11px labels were 6px. The caption stays put while the chart
   moves under the thumb. */
@media (max-width: 36rem) {
  .sm-chart { overflow-x: auto; overscroll-behavior-x: contain; }
  .sm-chart svg { min-width: 34rem; margin: 0; }
  .sm-chart figcaption { position: sticky; left: 0; }
}
.sm-diagram .sm-d-c1 {
  --sm-d-c: var(--sm-accent);
}
.sm-diagram .sm-d-c2 {
  --sm-d-c: var(--sm-depart);
}
.sm-diagram .sm-d-c3 {
  --sm-d-c: var(--sm-ink-faint);
}
.sm-diagram .sm-d-c4 {
  --sm-d-c: var(--sm-accent-soft);
}
.sm-diagram .sm-d-grid { stroke: var(--sm-rule-soft); stroke-width: 1; }
.sm-diagram .sm-d-zero { stroke: var(--sm-rule); stroke-width: 1; }
.sm-diagram .sm-d-panel { fill: none; stroke: var(--sm-rule-soft); }
.sm-diagram .sm-d-series { fill: none; stroke: var(--sm-d-c); stroke-width: 2; stroke-linejoin: round; stroke-linecap: round; }
.sm-diagram .sm-d-thin { stroke-width: 1; }
.sm-diagram .sm-d-dash { stroke-dasharray: 6 4; }
.sm-diagram .sm-d-band { fill: var(--sm-d-c); stroke: none; opacity: 0.22; }
.sm-diagram .sm-d-shade { fill: var(--sm-paper-sunk); stroke: none; }
.sm-diagram text.sm-d-key { fill: var(--sm-d-c); }
.sm-diagram .sm-d-obs circle { fill: none; stroke: var(--sm-ink); stroke-width: 1.1; }
.sm-diagram .sm-d-dot-hot circle { fill: var(--sm-accent); stroke: none; }
.sm-diagram .sm-d-speck { stroke: var(--sm-ink-soft); stroke-width: 2.2; stroke-linecap: round; opacity: 0.55; }
.sm-diagram text.sm-d-big { fill: var(--sm-ink); font-variant-numeric: tabular-nums; }
.sm-gallery.sm-diagrams { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.sm-diagrams figure { margin: 0; }
.sm-diagrams figcaption { text-align: center; }

/* A gallery is a GROUP. Markdown cannot say "these four images are one
   thing", which is why the converter keeps galleries as raw HTML. */
.sm-gallery { display: grid; gap: 0.8rem; margin: 2.5rem 0;
              /* `min(220px, 100%)`: a bare minimum cannot shrink below
                 itself, and these grids hung off a phone screen. */
              grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); }
.sm-gallery figure { margin: 0; }
/* A fixed number of columns, when the columns mean something (input,
   prediction, actual). Labels go in a header row of figcaptions. */
.sm-gallery.sm-cols-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.sm-gallery.sm-cols-3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.sm-gallery figcaption { text-align: center; }
.sm-gallery .sm-col-head { font-size: var(--sm-text-sm); color: var(--sm-ink-soft); text-align: center;
                           letter-spacing: var(--sm-track-label); text-transform: uppercase; }
/* A screenshot of a web page stays one, framed, and a little dimmer in the dark. */
.sm-screenshot img { border: 1px solid var(--sm-rule); border-radius: 6px; }
@media (prefers-color-scheme: dark) { .sm-screenshot img { filter: brightness(0.84); } }
.sm-diagram .sm-d-dot-soft circle { fill: var(--sm-ink-faint); stroke: none; }
.sm-diagram .sm-d-down { stroke: var(--sm-accent); stroke-width: 1.4; fill: none; }
.sm-diagram .sm-d-up { stroke: var(--sm-depart); stroke-width: 1.4; fill: none; }

/* Playing cards. `auto-fill`, not `auto-fit`: a section holding ONE card must
   not stretch it across the page (the commander did, 1300px wide). */
.sm-cards { grid-template-columns: repeat(auto-fill, minmax(min(190px, 100%), 1fr));
            margin: 1.2rem 0 2.5rem; }
.sm-cards a { display: block; border-radius: 4.5%/3.2%; overflow: hidden; }

/* CARD PREVIEWS (content/assets/cardtip.js; `card_previews: true`). The card
   beside the pointer, as on Mana Map: name, type line, picture. It never
   takes the pointer, so it cannot get in the way of the link under it. */
a[data-card] { text-decoration-style: dotted; }
.sm-cardtip {
  position: fixed; z-index: 50; pointer-events: none; width: 260px;
  padding: 8px; border-radius: 10px; border: 1px solid var(--sm-rule);
  background: var(--sm-paper); color: var(--sm-ink);
  box-shadow: 0 18px 50px rgba(0, 0, 0, 0.28);
  opacity: 0; transition: opacity 0.12s;
}
.sm-cardtip.sm-on { opacity: 1; }
.sm-cardtip-name { font-family: var(--sm-serif); font-size: 1.25rem; line-height: 1.1; padding: 1px 2px 2px; }
.sm-cardtip-type { font-size: var(--sm-text-sm); color: var(--sm-ink-soft); padding: 0 2px;
                   letter-spacing: var(--sm-track-label); text-transform: uppercase;
                   white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.sm-cardtip img { display: block; width: 100%; aspect-ratio: 488 / 680; margin-top: 7px;
                  border-radius: 4.4% / 3.2%; background: var(--sm-paper-sunk);
                  opacity: 0; transition: opacity 0.15s; }
.sm-cardtip img.sm-in { opacity: 1; }
@media (hover: none) { .sm-cardtip { display: none; } }

/* THE PICTURE VIEWER (content/assets/viewer.js; `viewer: true`). One picture
   over the page, as large as the window allows, with the controls where a
   thumb reaches them: the bar is at the BOTTOM on every size of screen, the
   close button top right. Dark in both schemes: it is a room for looking at
   pictures, not a page. */
html.sm-viewer-open { overflow: hidden; }
dialog.sm-viewer {
  position: fixed; inset: 0; margin: 0; padding: 0; border: 0;
  width: 100vw; height: 100vh; height: 100dvh; max-width: none; max-height: none;
  background: var(--sm-viewer-room); color: var(--sm-viewer-ink);
  display: grid; grid-template-rows: minmax(0, 1fr) auto;
  overscroll-behavior: contain;
}
dialog.sm-viewer:not([open]) { display: none; }
dialog.sm-viewer::backdrop { background: var(--sm-viewer-room); }
.sm-viewer-stage {
  display: flex; align-items: center; justify-content: center; min-height: 0;
  padding: 3.25rem 0.75rem 0.5rem;
}
.sm-viewer-img {
  display: block; max-width: 100%; max-height: 100%; width: auto; height: auto;
  object-fit: contain; border-radius: 0.9rem;
}
.sm-viewer-bar {
  display: flex; align-items: center; justify-content: center; gap: 0.75rem;
  padding: 0.5rem 0.75rem calc(0.75rem + env(safe-area-inset-bottom));
}
.sm-viewer-caption {
  margin: 0; min-width: 0; flex: 0 1 26rem; text-align: center;
  font-family: var(--sm-sans); font-size: var(--sm-text-sm); line-height: 1.3;
}
.sm-viewer-name { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sm-viewer-count { display: block; opacity: 0.6; font-variant-numeric: tabular-nums; }
.sm-viewer-more { display: block; color: inherit; overflow: hidden; text-overflow: ellipsis;
                  white-space: nowrap; text-decoration-color: var(--sm-viewer-line);
                  text-underline-offset: 3px; padding: 0.15rem 0; }
.sm-viewer-more[hidden] { display: none; }
.sm-viewer-more::after { content: " \\2197"; font-size: 0.85em; }
.sm-viewer button {
  flex: none; width: 3rem; height: 3rem; border-radius: 50%;
  border: 1px solid var(--sm-viewer-line); background: transparent; color: inherit;
  font: 1.35rem/1 var(--sm-sans); cursor: pointer;
  display: grid; place-items: center; touch-action: manipulation;
}
.sm-viewer button:hover { background: var(--sm-viewer-line); }
.sm-viewer button:focus-visible { outline: 2px solid var(--sm-viewer-ink); outline-offset: 2px; }
.sm-viewer-close {
  position: absolute; top: calc(0.5rem + env(safe-area-inset-top)); right: 0.6rem;
  width: 2.75rem !important; height: 2.75rem !important; font-size: 1.6rem !important;
}
/* Room to spare: the arrows move out beside the picture, where a mouse
   expects them, and the caption stays beneath. */
@media (min-width: 60rem) {
  .sm-viewer-prev, .sm-viewer-next { position: absolute; top: 50%; transform: translateY(-50%); }
  .sm-viewer-prev { left: 1.25rem; }
  .sm-viewer-next { right: 1.25rem; }
  .sm-viewer-stage { padding-inline: 5.5rem; }
}
.sm-cards img { display: block; width: 100%; height: auto; }
/* Under a card: one short link (the real card it plays as). The selector
   names the figcaption's link so it does not catch the card itself. */
.sm-cards figcaption {
  margin: 0.35rem 0 0; text-align: center; line-height: 1.25;
  font-family: var(--sm-sans); font-size: var(--sm-text-xs);
}
.sm-cards figcaption a { display: inline; border-radius: 0; color: var(--sm-ink-soft);
                         text-decoration-color: var(--sm-rule); }
.sm-cards figcaption a:hover { color: var(--sm-accent); }
@media (max-width: 30rem) {
  .sm-cards { grid-template-columns: repeat(2, 1fr); gap: 0.5rem; }
}

/* A gallery that carries its OWN caption describing the whole grid, as
   distinct from captions on the individual images inside it. */
.sm-gallery-fig { margin: 2.5rem 0; }
.sm-gallery-fig .sm-gallery { margin: 0 0 0.6rem; }

/* The <noscript> fallback that every interactive page is required to carry. */
.sm-fallback { margin: 0; }
.sm-fallback figcaption::before { content: "Static view. "; font-weight: 600; }
"""

_CARDS = """
.sm-list { list-style: none; padding: 0; margin: 0; }
.sm-item { padding: 1.6rem 0; border-bottom: 1px solid var(--sm-rule-soft); }
.sm-item:first-child { padding-top: 0; }
.sm-item h2, .sm-item h3 { font-size: 1.35rem; line-height: 1.25; font-weight: 600; margin: 0 0 0.3rem; }
.sm-item :is(h2, h3) a { color: var(--sm-ink); text-decoration: none; }
.sm-item :is(h2, h3) a:hover { color: var(--sm-accent); text-decoration: underline; }
/* AN ENTRY'S PICTURE (`hero:`). On a list's own page it runs across the top
   of its row; every picture is cut to the same shape so the rows line up. */
.sm-item-picture { display: block; margin: 0 0 1rem; }
.sm-item-picture img {
  display: block; width: 100%; height: auto; aspect-ratio: 40 / 21; object-fit: cover;
  border-radius: 4px; border: 1px solid var(--sm-rule-soft); background: var(--sm-paper-sunk);
}
/* THE LANDING PAGE'S ROWS: a title and one line. With a picture, it sits
   small to the left. Two children, always: the picture and the words. */
.sm-item-brief { padding: 1rem 0; }
.sm-item-brief h3 { font-size: 1.2rem; margin: 0 0 0.15rem; }
.sm-item-brief p { margin: 0; }
.sm-item-beside {
  display: grid; grid-template-columns: minmax(0, 8.5rem) minmax(0, 1fr);
  gap: 1.1rem; align-items: center;
}
.sm-item-beside .sm-item-picture { margin: 0; }
@media (max-width: 26rem) {
  .sm-item-beside { grid-template-columns: minmax(0, 6rem) minmax(0, 1fr); gap: 0.9rem; }
}
.sm-item p { margin: 0.3rem 0 0; color: var(--sm-ink-soft); font-size: 1rem; }
.sm-meta {
  font-family: var(--sm-sans); font-size: var(--sm-text-xs); letter-spacing: var(--sm-track-label);
  text-transform: uppercase; color: var(--sm-ink-faint);
}
.sm-meta a { color: var(--sm-ink-faint); text-decoration: none; }
.sm-meta a:hover { color: var(--sm-accent); }

.sm-section-head {
  font-family: var(--sm-sans); font-size: var(--sm-text-sm); letter-spacing: var(--sm-track-wide);
  text-transform: uppercase; color: var(--sm-ink-faint);
  border-bottom: 1px solid var(--sm-rule); padding-bottom: 0.5rem; margin: 3.5rem 0 0;
}

.sm-pills { display: flex; flex-wrap: wrap; gap: 0.5rem; margin: 1.5rem 0 0; padding: 0; list-style: none; }
/* Inside an article the prose rule `li + li { margin-top }` reached these,
   so the second pill in every tag row sat 0.4em lower than the first. */
.sm-pills li + li { margin-top: 0; }
.sm-pills a {
  display: inline-block; font-family: var(--sm-sans); font-size: var(--sm-text-sm);
  padding: 0.25rem 0.6rem; border: 1px solid var(--sm-rule); border-radius: 999px;
  text-decoration: none; color: var(--sm-ink-soft);
}
.sm-pills a:hover { border-color: var(--sm-accent); color: var(--sm-accent); }

/* WHAT AN ESSAY HANDS A STRANGER. It sits OUTSIDE the <article> because it is
   not part of the piece: it exists because someone arriving from a search
   result finished the essay and found only the exit. */
.sm-read-next { margin-top: 2.5rem; max-width: var(--sm-measure); }
.sm-read-next ul { list-style: none; padding: 0; margin: 0; }
.sm-read-next li {
  padding: 0.6rem 0; border-bottom: 1px solid var(--sm-rule-soft);
}
.sm-read-next li:last-child { border-bottom: 0; }
.sm-read-next a { text-decoration: none; }
.sm-read-next a:hover { text-decoration: underline; }
.sm-next-meta {
  display: block; font-family: var(--sm-sans); font-size: var(--sm-text-xs);
  text-transform: uppercase; letter-spacing: var(--sm-track-label); color: var(--sm-ink-faint);
  margin-top: 0.15rem;
}

/* The landing page's opening statement. Wider measure than body prose and a
   touch larger: it is a masthead, not a paragraph of an essay. */
.sm-intro { font-size: var(--sm-text-lg); }
.sm-intro p:first-child { margin-top: 0; }
.sm-home-title { margin-bottom: 1.6rem; }

/* THE EMBLEM. His drawn mark, one alpha mask painted in the page's ink:
   cream on dark, near-black on light. Beside the opening words on a wide
   screen, above them on a narrow one. */
.sm-emblem {
  display: block; width: var(--sm-emblem-width); margin: 0 0 1.4rem;
  background: var(--sm-ink);
  -webkit-mask: var(--sm-emblem) center / contain no-repeat;
          mask: var(--sm-emblem) center / contain no-repeat;
}
.sm-home-title-quiet {
  position: absolute; width: 1px; height: 1px; overflow: hidden;
  clip-path: inset(50%); white-space: nowrap; margin: 0;
}
/* No mask support: an ink-coloured box would be worse than his name in type. */
@supports not ((mask: url(x) center / contain no-repeat) or
               (-webkit-mask: url(x) center / contain no-repeat)) {
  .sm-emblem { display: none; }
  .sm-home-title-quiet { position: static; width: auto; height: auto; clip-path: none;
                         margin: 0 0 1.6rem; }
}
@media (min-width: 40rem) {
  .sm-with-emblem {
    display: grid; grid-template-columns: auto minmax(0, 1fr);
    column-gap: 2.2rem; align-items: end; max-width: 46rem;
  }
  .sm-with-emblem > .sm-emblem { grid-row: 1 / span 3; margin: 0; }
  .sm-with-emblem > :not(.sm-emblem) { grid-column: 2; }
}

/* THE STAGE. The landing page's first screen when home.md names a banner:
   the picture across the top, fading into the page's own colour (so it is
   right in light and in dark), and the opening words at the bottom of the
   screen. The lists start on scroll. */
.sm-has-stage .sm-head {
  position: absolute; top: 0; left: 0; right: 0; z-index: 2;
  border-bottom: 0; margin-bottom: 0;
}
/* Over a photograph the nav is in full ink with the page colour behind each
   letter: grey capitals on a bright sky could not be read. */
.sm-has-stage .sm-nav a, .sm-has-stage .sm-wordmark {
  color: var(--sm-ink);
  text-shadow: 0 0 0.25rem var(--sm-paper), 0 0 0.75rem var(--sm-paper), 0 0 1.5rem var(--sm-paper);
}
.sm-stage-page { margin: 0; padding: 0; }
.sm-stage {
  position: relative; isolation: isolate;
  min-height: 100vh; min-height: 100svh;
  display: flex; align-items: flex-end;
  padding: 6rem 1.5rem var(--sm-stage-foot);
}
.sm-banner {
  position: absolute; top: 0; left: 0; z-index: -2;
  width: 100%; height: var(--sm-banner-height);
  object-fit: cover; object-position: 50% 0;
}
/* Two fades in the page colour: a long one up from the bottom that the words
   sit on, and a short one down from the top so the header stays legible on a
   bright sky. */
.sm-stage::before {
  content: ""; position: absolute; top: 0; left: 0; right: 0; z-index: -1;
  height: var(--sm-banner-height);
  background:
    linear-gradient(to top, var(--sm-paper) 0%,
      color-mix(in srgb, var(--sm-paper) var(--sm-banner-veil), transparent) 30%,
      transparent 75%),
    linear-gradient(to bottom,
      color-mix(in srgb, var(--sm-paper) var(--sm-banner-veil), transparent) 0%,
      transparent 22%);
}
.sm-stage-words { width: 100%; max-width: var(--sm-measure); margin: 0 auto; }
.sm-stage-rest .sm-featured { margin-top: 0; }

/* A DICTIONARY ENTRY, from plain markdown (`intro: entry` in home.md):
       headword *part of speech*
       1. a sense
       2. *(see: another)*
   The first paragraph is the headword, its emphasis the part of speech; the
   list is the senses; an emphasised sense is a cross-reference. */
.sm-entry > p:first-child {
  font-family: var(--sm-serif); font-weight: 500; line-height: 1;
  font-size: clamp(3rem, 13vw, 5.5rem); letter-spacing: -0.02em; margin: 0;
}
.sm-entry > p:first-child em {
  font-size: 1.25rem; font-weight: 400; letter-spacing: 0;
  color: var(--sm-ink-soft); margin-left: 0.5rem;
}
.sm-entry > ol {
  list-style: none; counter-reset: sm-sense;
  margin: 1.25rem 0 0; padding: 1.1rem 0 0; border-top: 1px solid var(--sm-rule);
  display: grid; gap: 0.6rem;
  font-family: var(--sm-mono); font-size: 0.95rem; line-height: 1.5;
}
.sm-entry > ol > li {
  counter-increment: sm-sense; margin: 0;
  display: grid; grid-template-columns: 1.8em 1fr;
}
.sm-entry > ol > li::before { content: counter(sm-sense) "."; color: var(--sm-ink-faint); }
.sm-entry > ol em {
  font-family: var(--sm-serif); font-size: 1.05rem; color: var(--sm-ink-soft);
}
.sm-entry > ol em a { color: inherit; text-decoration-color: var(--sm-rule); text-underline-offset: 4px; }
.sm-entry > ol em a:hover { color: var(--sm-ink); text-decoration-color: var(--sm-ink); }
.sm-intro-mark { margin: 1.2rem 0 0; }
/* Who he is, under the entry: plain words after the conceit (15 Dec 2026). */
.sm-entry > ol + p {
  margin: 1.4rem 0 0; font-family: var(--sm-serif); font-size: 1.15rem;
  line-height: 1.5; color: var(--sm-ink-soft);
}
/* A list's opening words, on the landing page and atop its own page. */
.sm-section-intro { margin: 0 0 1.2rem; color: var(--sm-ink-soft); }
/* The landing page's two lists: the heading's own rule is the divider. */
section.sm-featured { border-top: 0; padding-top: 0; margin-top: 3rem; }
.sm-section-head a { color: inherit; text-decoration: none; }
.sm-section-head a:hover { text-decoration: underline; }
/* The hand-set slots. Rows like the Work list, set off by rules above and
   below so they read as chosen. */
.sm-featured {
  margin: 3rem 0 0; padding: 1.6rem 0 0; border-top: 1px solid var(--sm-rule);
}
.sm-featured .sm-item:last-child { border-bottom: 0; }

/* The portrait leads the landing page, at the full reading measure. */
.sm-portrait { margin: 0 0 2.5rem; }
.sm-portrait img { display: block; width: 100%; height: auto; }

/* RECENTLY UPDATED. A small table: what, a word-sized graphic of the last
   twelve weeks, how many days, and when last. The graphic is twelve bars on
   one fixed scale (a day is the same height in every row), drawn in the text
   colour with no axis: the number beside it is the label. */
.sm-recent { width: 100%; border-collapse: collapse; margin: 0; }
.sm-recent caption {
  caption-side: top; text-align: left; padding: 0.7rem 0 0.9rem;
  font-family: var(--sm-sans); font-size: var(--sm-text-sm); color: var(--sm-ink-faint);
}
.sm-recent th, .sm-recent td {
  padding: 0.55rem 0; border-bottom: 1px solid var(--sm-rule-soft);
  vertical-align: baseline; text-align: left; font-weight: 400;
}
.sm-recent tr:last-child th, .sm-recent tr:last-child td { border-bottom: 0; }
.sm-recent th { font-weight: 600; padding-right: 1rem; }
.sm-recent th a { color: var(--sm-ink); text-decoration: none; }
.sm-recent th a:hover { color: var(--sm-accent); text-decoration: underline; }
.sm-recent td {
  font-family: var(--sm-sans); font-size: var(--sm-text-sm); color: var(--sm-ink-soft);
  white-space: nowrap; font-variant-numeric: tabular-nums;
}
.sm-recent td.sm-recent-spark { width: 1%; padding-right: 0.8rem; }
.sm-recent td.sm-recent-n { width: 1%; text-align: right; padding-right: 1.2rem; }
.sm-recent td.sm-recent-when { width: 1%; text-align: right; color: var(--sm-ink-faint); }
.sm-spark { display: inline-block; vertical-align: baseline; overflow: visible; }
.sm-spark rect { fill: var(--sm-ink-soft); }
.sm-spark-base { stroke: var(--sm-rule); stroke-width: 1; }
@media (max-width: 30rem) {
  /* The date is the first thing to go on a phone: the bars already say when. */
  .sm-recent td.sm-recent-when { display: none; }
  .sm-recent td.sm-recent-n { padding-right: 0; }
}
.sm-essays { margin-top: 1.6rem; }
/* A list directly under a page title, with no dateline between them to make
   the gap. */
.sm-title + .sm-list { margin-top: 2rem; }
/* A piece's pages, listed on the piece: chapters, sections of a report. */
.sm-trail { margin: 0 0 1.4rem; }
/* A line may break between two stops and never inside one ("Making / it"). */
.sm-trail a, .sm-trail span { white-space: nowrap; }
.sm-trail [aria-current] { color: var(--sm-ink); }
.sm-page-nav { margin: 3rem 0 0; padding-top: 1rem; border-top: 1px solid var(--sm-rule); }
/* A piece wider than the reading measure keeps its title and its prose at the
   measure; only what the piece itself makes wide goes wide. */
.sm-piece-wide > *, .sm-piece-full > * { max-width: var(--sm-measure); }
.sm-piece-wide > .sm-bleed, .sm-piece-full > .sm-bleed { max-width: none; }
"""

_CODE = """
pre {
  font-family: var(--sm-mono); font-size: var(--sm-text-sm); line-height: 1.5;
  background: var(--sm-paper-sunk); border: 1px solid var(--sm-rule-soft);
  border-radius: 3px; padding: 0.9rem 1rem; overflow-x: auto;
}
pre code { font-family: inherit; font-size: inherit; background: none; padding: 0; }
"""

_PRINT = """
/* REAL print rules, not @media print cosmetics. The register is editorial and
   some of this is writing people will want on paper. Print is always
   ink-on-white regardless of the reader's colour scheme -- a dark page that
   prints as heavy grey is worse at the one job it has. */
@page { size: A4; margin: 20mm 18mm 22mm; }

@media print {
  :root {
    --sm-paper: #fff; --sm-paper-sunk: #f6f6f6; --sm-ink: #000;
    --sm-ink-soft: #333; --sm-ink-faint: #555;
    --sm-rule: #bbb; --sm-rule-soft: #ddd; --sm-accent: #000; --sm-depart: #000;
  }
  body { font-size: 11pt; display: block; min-height: 0; }
  .sm-head, .sm-foot, .sm-nav, .sm-anchor, .sm-skip,
  .sm-read-next, .sm-pills { display: none; }
  .sm-trim, .sm-wide, .sm-full { max-width: none; padding: 0; }
  /* The landing page on paper: no picture and no full-screen stage. */
  .sm-banner, .sm-stage::before, .sm-emblem { display: none; }
  .sm-home-title-quiet { position: static; width: auto; height: auto; clip-path: none; }
  .sm-stage { min-height: 0; padding: 0; display: block; }
  a { color: inherit; text-decoration: none; }
  /* A printed page cannot be clicked, so an external link must say where it
     went. Internal ones resolve against the site and are left alone. */
  .sm-prose a[href^="http"]::after {
    content: " (" attr(href) ")"; font-size: 0.85em; color: #555; word-break: break-all;
  }
  h2, h3, h4 { break-after: avoid; }
  figure, pre, table, blockquote { break-inside: avoid; }
  p, li { orphans: 3; widows: 3; }
}
"""


def _pygments_css():
    """Generated at build time from the PINNED pygments version.

    This is why the committed docs/site.css doubles as a lockfile check: a
    pygments bump changes these bytes, the byte-diff gate goes red, and someone
    looks at it. That is the gate working, not the gate failing.
    """
    from pygments.formatters import HtmlFormatter
    light = HtmlFormatter(style="tango").get_style_defs(".hl")
    dark = HtmlFormatter(style="nord").get_style_defs(".hl")
    dark = "\n".join("  " + ln for ln in dark.split("\n") if ln.strip())
    return (light
            + "\n@media (prefers-color-scheme: dark) {\n" + dark + "\n}\n"
            + "@media print {\n"
            + "\n".join("  " + ln for ln in light.split("\n") if ln.strip())
            + "\n}\n")


def stylesheet():
    parts = [_TOKENS.replace("MEASURE", spec.MEASURE), _BASE, _CHROME,
             _PROSE, _FIGURES, _CARDS, _CODE, _pygments_css(), _PRINT]
    return "\n".join(p.strip("\n") for p in parts) + "\n"


def stylesheet_version():
    """Content hash -> the cache-buster. No integer for anyone to forget."""
    return hashlib.sha256(stylesheet().encode("utf-8")).hexdigest()[:8]
