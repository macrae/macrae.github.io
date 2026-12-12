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
  --sm-ink-faint:  #8c877c;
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
  --sm-signature-width: clamp(11rem, 44vw, 16rem);
  --sm-signature: none;          /* the file; set on the element from home.md */

  /* The picture viewer is dark in both schemes. */
  --sm-viewer-room: #0d0c0b;
  --sm-viewer-ink:  #ece7dc;
  --sm-viewer-line: rgba(236, 231, 220, 0.22);

  --sm-measure: MEASURE;
  --sm-wide:    62rem;
  --sm-gallery: 108rem;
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
  --sm-track-ui:    0.04em;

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
    --sm-ink-faint:  #7d7668;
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
/* On the landing page under his signature the left-hand link is "Home", set
   like the nav beside it and marked as where you are. */
.sm-wordmark-here {
  font-family: var(--sm-sans); font-size: var(--sm-text-sm); font-weight: 400;
  letter-spacing: var(--sm-track-label); text-transform: uppercase;
  padding-bottom: 0; border-bottom: 2px solid var(--sm-accent);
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
  border-top: 1px solid var(--sm-rule); margin-top: 5rem; padding: 2rem 1.5rem 3rem;
  font-family: var(--sm-sans); font-size: var(--sm-text-sm); color: var(--sm-ink-faint);
}
.sm-foot-inner { max-width: var(--sm-wide); margin: 0 auto;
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
"""

_FIGURES = """
figure { margin: 2.5rem 0; }
figure img, figure video { display: block; width: 100%; border-radius: 2px; }
figcaption {
  font-family: var(--sm-sans); font-size: var(--sm-text-sm); line-height: 1.45;
  color: var(--sm-ink-faint); margin-top: 0.6rem;
}
figcaption b, figcaption strong { color: var(--sm-ink-soft); font-weight: 600; }

/* A gallery is a GROUP. Markdown cannot say "these four images are one
   thing", which is why the converter keeps galleries as raw HTML. */
.sm-gallery { display: grid; gap: 0.8rem; margin: 2.5rem 0;
              /* `min(220px, 100%)`: a bare minimum cannot shrink below
                 itself, and these grids hung off a phone screen. */
              grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); }
.sm-gallery figure { margin: 0; }

/* Playing cards. `auto-fill`, not `auto-fit`: a section holding ONE card must
   not stretch it across the page (the commander did, 1300px wide). */
.sm-cards { grid-template-columns: repeat(auto-fill, minmax(min(190px, 100%), 1fr));
            margin: 1.2rem 0 2.5rem; }
.sm-cards a { display: block; border-radius: 4.5%/3.2%; overflow: hidden; }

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
.sm-item h2 { font-size: 1.35rem; line-height: 1.25; font-weight: 600; margin: 0 0 0.3rem; }
.sm-item h2 a { color: var(--sm-ink); text-decoration: none; }
.sm-item h2 a:hover { color: var(--sm-accent); text-decoration: underline; }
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

/* A hand-off card: a link out of the page it is on, drawn as a card you
   leave through. Authored pages use it (the gallery piece, the Game Boy
   essay). */
.sm-depart-card {
  display: block; border: 1px solid var(--sm-rule); border-left: 3px solid var(--sm-depart);
  padding: 1.2rem 1.4rem; margin: 2rem 0; text-decoration: none; color: inherit;
  background: var(--sm-paper-sunk);
}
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

/* THE SIGNATURE. One file, an alpha mask, painted in the page's ink: cream on
   dark, near-black on light, and whatever a later palette makes --sm-ink.
   The name stays in the heading as text, hidden from sight only. */
.sm-signature { margin: 0 0 1.4rem; font-size: 1rem; line-height: 1; }
.sm-signature-ink {
  display: block; width: var(--sm-signature-width);
  background: var(--sm-ink);
  -webkit-mask: var(--sm-signature) center / contain no-repeat;
          mask: var(--sm-signature) center / contain no-repeat;
}
.sm-signature-name {
  position: absolute; width: 1px; height: 1px; overflow: hidden;
  clip-path: inset(50%); white-space: nowrap;
}
/* No mask support: an ink-coloured box would be worse than his name in type. */
@supports not ((mask: url(x) center / contain no-repeat) or
               (-webkit-mask: url(x) center / contain no-repeat)) {
  .sm-signature-ink { display: none; }
  .sm-signature-name { position: static; width: auto; height: auto; clip-path: none;
                       font-size: clamp(2rem, 5vw, 2.9rem); font-weight: 600; }
}

/* THE STAGE. The landing page's first screen when home.md names a banner:
   the picture across the top, fading into the page's own colour (so it is
   right in light and in dark), and the opening words at the bottom of the
   screen. The lists start on scroll. */
.sm-has-stage .sm-head {
  position: absolute; top: 0; left: 0; right: 0; z-index: 2;
  border-bottom: 0; margin-bottom: 0;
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
/* The hand-set slots. Rows like the Work list, set off by rules above and
   below so they read as chosen. */
.sm-featured {
  margin: 3rem 0 0; padding: 1.6rem 0 0; border-top: 1px solid var(--sm-rule);
}
.sm-featured .sm-item:last-child { border-bottom: 0; }
.sm-all-work { margin: 0 0 1rem; }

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
.sm-all-work a { color: var(--sm-ink-soft); }
.sm-essays { margin-top: 1.6rem; }
/* A list directly under a page title, with no dateline between them to make
   the gap. */
.sm-title + .sm-list { margin-top: 2rem; }
/* A piece's pages, listed on the piece: chapters, sections of a report. */
.sm-contents { margin: 3rem 0 0; padding: 1.2rem 0 0 1.4rem; border-top: 1px solid var(--sm-rule); }
.sm-contents li + li { margin-top: 0.5em; }
.sm-contents a { text-decoration: none; }
.sm-contents a:hover { text-decoration: underline; }
.sm-page-nav { margin: 3rem 0 0; padding-top: 1rem; border-top: 1px solid var(--sm-rule); }
/* A piece wider than the reading measure keeps its title and its prose at the
   measure; only what the piece itself makes wide goes wide. */
.sm-piece-wide > *, .sm-piece-full > * { max-width: var(--sm-measure); }
.sm-piece-wide > .sm-bleed, .sm-piece-full > .sm-bleed { max-width: none; }

/* ONE AT RANDOM. The whole public gallery: a hero shot. The picture is sized
   against the VIEWPORT so it is seen whole, and it is the only thing on the
   first screen besides one quiet line and a way to ask for another. The
   prompt and the tags are inside a closed <details>: there for whoever asks. */
.sm-one { padding: 1.25rem 0 3rem; text-align: center; }
.sm-one-figure { margin: 0; }
.sm-one-figure img {
  display: block; margin: 0 auto; width: auto; height: auto;
  /* The window, less the header, the name line, the button and the reveal:
     the picture and everything a visitor can do are on one screen together. */
  max-width: 100%; max-height: max(20rem, calc(100vh - 17rem)); border-radius: 2px;
}
.sm-one-words { max-width: 40rem; margin: 1.25rem auto 0; }
.sm-one-meta {
  display: flex; flex-wrap: wrap; justify-content: center; align-items: baseline;
  gap: 0.2rem 0.5rem; margin: 0;
}
.sm-one-name { margin: 0; font: inherit; letter-spacing: inherit; color: var(--sm-ink-soft); }
.sm-one-nav { margin: 1.25rem 0 0; font-family: var(--sm-sans); }
.sm-one-again {
  display: inline-block; padding: 0.6rem 1.4rem; border: 1px solid var(--sm-rule);
  border-radius: 2px; color: var(--sm-ink); text-decoration: none;
  letter-spacing: 0.04em;
}
.sm-one-again:hover { border-color: var(--sm-accent); color: var(--sm-accent); }
.sm-one-reveal { margin: 1.25rem 0 0; }
.sm-one-reveal > summary {
  display: inline-block; cursor: pointer; list-style: none;
  font-family: var(--sm-sans); font-size: var(--sm-text-sm);
  color: var(--sm-ink-faint); text-decoration: underline; text-underline-offset: 0.2em;
}
.sm-one-reveal > summary::-webkit-details-marker { display: none; }
.sm-one-reveal > summary:hover { color: var(--sm-accent); }
.sm-one-hide, .sm-one-reveal[open] .sm-one-show { display: none; }
.sm-one-reveal[open] .sm-one-hide { display: inline; }
.sm-one-prompt {
  margin: 1.25rem 0 0; font-size: 1.2rem; line-height: 1.5; color: var(--sm-ink);
  overflow-wrap: anywhere;
}
.sm-one-tags {
  list-style: none; margin: 1rem 0 0; padding: 0;
  display: flex; flex-wrap: wrap; justify-content: center; gap: 0.3rem 1.1rem;
  font-family: var(--sm-sans); font-size: var(--sm-text-sm); color: var(--sm-ink-soft);
}
/* His words about the pictures, under every one of them, with their own mark. */
.sm-one-musing {
  max-width: 36rem; margin: 3.5rem auto 0; padding-top: 2rem;
  border-top: 1px solid var(--sm-rule-soft); text-align: left;
}
.sm-one-musing .sm-meta { margin: 1rem 0 0; }
@media (max-width: 30rem) {
  .sm-one { padding-top: 0.75rem; }
  .sm-one-figure img { max-height: max(16rem, calc(100vh - 14rem)); }
  .sm-one-prompt { font-size: 1.05rem; }
}

/* The gallery's provenance sentence, under the grid. Quiet, with a rule above
   it so it reads as a statement about the page. (Authored pages carry their
   mark beside the title instead: see .sm-mark.) */
.sm-disclosure {
  border-top: 1px solid var(--sm-rule); margin-top: 3rem; padding-top: 1rem;
  font-family: var(--sm-sans); font-size: var(--sm-text-sm); color: var(--sm-ink-faint);
}
.sm-disclosure a { color: var(--sm-ink-faint); }
.sm-disclosure a:hover { color: var(--sm-accent); }

.sm-depart-card:hover { border-color: var(--sm-depart); }
.sm-depart-card strong { display: block; font-size: var(--sm-text-lg); margin-bottom: 0.25rem; color: var(--sm-ink); }
.sm-depart-card span { font-family: var(--sm-sans); font-size: var(--sm-text-md); color: var(--sm-ink-soft); }
"""

_GALLERY = """
/* THE HEADER IS THE FILTER. A single full-width band -- title, count,
   controls, every facet -- above a page that is then nothing but pictures.
   It replaces a 210px sidebar that squeezed the grid into a strip and hid
   most of the values behind two <details>. */
.sm-gallery-head {
  margin: 0 0 1.2rem; padding-bottom: 0.7rem;
  border-bottom: 1px solid var(--sm-rule);
}
/* THE BAR: identity and controls on the left, the commonest filters filling
   the space beside them. Three earlier attempts stacked the facets UNDER the
   title instead and the header came out 587px, then 437px -- a wall either
   way. The horizontal room next to a two-word title is the space to use. */
.sm-gallery-bar {
  display: flex; flex-wrap: wrap; align-items: flex-start; gap: 0.5rem 1.8rem;
}
.sm-gallery-titles { flex: 0 0 auto; }
.sm-gallery-titles .sm-title { margin: 0; }
.sm-gallery-titles .sm-dateline { margin: 0.1rem 0 0; }
.sm-facets-lead { flex: 1 1 22rem; min-width: 0; }
.sm-facets-lead .sm-facet { margin-bottom: 0.45rem; }
.sm-facets-lead .sm-facet:last-child { margin-bottom: 0; }
.sm-facets {
  /* Tight on purpose. Showing all 76 values is what was asked for, so the
     space has to come from the gaps rather than from hiding any of them. */
  /* 240px, MEASURED. Narrower columns are not tighter: they make MORE of
     them, each group wraps more, and the header grows. Swept against the real
     76 values at 1440px wide --
         150px  8 cols  1049px      260px  5 cols   587px
         170px  7 cols   874px      300px  4 cols   689px
         190px  6 cols   622px      360px  3 cols   645px
         220px  5 cols   587px  <-- 240 sits in this plateau
     so this is the shortest the header gets without hiding a value. */
  display: grid; gap: 0.55rem 1.2rem; margin-top: 0.8rem;
  grid-template-columns: repeat(auto-fill, minmax(min(240px, 100%), 1fr));
  align-items: start;
}
.sm-facet[data-wide] { grid-column: 1 / -1; }
/* ONE DEFINITION. This was declared twice, 140 lines apart, with different
   margins, and the open-state marker's escape was written with a SINGLE
   backslash inside a plain Python string -- where backslash-221 is an octal
   escape -- so the stylesheet shipped a control character and a literal "2"
   where the minus sign should be. Every CSS escape in this module needs two
   backslashes, and a test now reads the output for stray control bytes. */
.sm-more-facets { margin: 0.4rem 0 1.4rem; }
.sm-more-facets > summary {
  cursor: pointer; font-family: var(--sm-sans); font-size: var(--sm-text-xs);
  letter-spacing: var(--sm-track-wide); text-transform: uppercase; color: var(--sm-ink-soft);
  padding: 0.35rem 0; border-top: 1px solid var(--sm-rule-soft); list-style: none;
}
.sm-more-facets > summary::-webkit-details-marker { display: none; }
.sm-more-facets > summary::before { content: "+ "; }
.sm-more-facets[open] > summary::before { content: "\\2212 "; }
.sm-more-facets > summary:hover { color: var(--sm-accent); }
.sm-more-facets > summary span { font-size: 0.78em; opacity: 0.8; }
.sm-more-facets[open] > summary { margin-bottom: 0.8rem; }
@media (max-width: 40rem) {
  .sm-facet[data-wide] { grid-column: auto; }
}

/* The gallery gets its own width. Everything else on the site is prose and
   wants a narrow measure; a grid of pictures wants the screen. */
/* CENTRED, or on a monitor wider than --sm-gallery the whole gallery is
   pinned to the left edge with a field of empty page to its right, which
   reads as the layout having run off the side. */
main.sm-gallery-wide { max-width: var(--sm-gallery); margin-inline: auto; }

/* The control row. Every button in it belongs in this selector -- `.sm-sort`
   once did not and rendered as a browser-default button beside pill-shaped
   ones. */
.sm-panel-head { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-top: 0.6rem; }
.sm-clear, .sm-play {
  font-family: var(--sm-sans); font-size: var(--sm-text-xs); letter-spacing: var(--sm-track-ui);
  padding: 0.3rem 0.75rem; border-radius: 999px; background: none; cursor: pointer;
  border: 1px solid var(--sm-rule); color: var(--sm-ink-soft);
}
.sm-clear:hover { border-color: var(--sm-accent); color: var(--sm-accent); }
.sm-play { border-color: var(--sm-depart); color: var(--sm-depart); }

.sm-facet { margin: 0; }
/* --sm-ink-soft, not -faint: at 0.7rem the faint ink measured 3.4:1 on the
   light paper, under the 4.5:1 small text needs. Same for the pill counts. */
.sm-facet h2 {
  font-size: var(--sm-text-xs); letter-spacing: var(--sm-track-wide); text-transform: uppercase;
  color: var(--sm-ink-soft); margin: 0 0 0.3rem; font-weight: 600;
}
/* A lexicon facet is a GUESS from prompt text, unlike a field or a measured
   dimension. The dotted rule is the quietest honest way to say so. */
.sm-facet[data-kind="lexicon"] h2 { border-bottom: 1px dotted var(--sm-rule); padding-bottom: 0.3rem; }

/* WRAPPING, not stacked. `flex-direction: column` was right in a 210px
   sidebar and is wrong across the page: 76 values in a single column each made
   the header 1489px tall -- taller than the viewport, with the pictures below
   the fold. */
.sm-facet-pills { display: flex; flex-wrap: wrap; gap: 0.3rem;
                  margin: 0; padding: 0; list-style: none; }
/* `.sm-pills .sm-pill`, two classes, because the generic `.sm-pills a` rule
   outranked a lone `.sm-pill` and forced inline-block -- which is why every
   count sat glued to its label ("game-boy73") for a year. */
.sm-pills .sm-pill {
  display: inline-flex; align-items: baseline; gap: 0.4rem;
  font-size: var(--sm-text-xs); padding: 0.18rem 0.55rem; border-radius: 999px;
  border: 1px solid var(--sm-rule); text-decoration: none;
  color: var(--sm-ink-soft); background: none; cursor: pointer;
  transition: border-color 0.1s ease-in, color 0.1s ease-in;
}
.sm-pill span { font-size: var(--sm-text-xs); color: var(--sm-ink-soft);
                font-variant-numeric: tabular-nums; }
.sm-pill:hover { border-color: var(--sm-accent); color: var(--sm-accent); }
.sm-pill.is-on { background: var(--sm-ink); color: var(--sm-paper);
                 border-color: var(--sm-ink); }
.sm-pill.is-on span { color: var(--sm-paper-sunk); }
/* Dimmed, not removed: a facet that vanishes when you pick something else
   makes the collection feel smaller than it is. */
.sm-pill.is-off { opacity: 0.55; }

/* ROW ORDER, which means a grid and not CSS columns.
   `columns` fills each column top-to-bottom before starting the next, so the
   second picture sits BELOW the first rather than beside it -- the reading
   order runs down the page while the eye expects it to run across. A grid
   places items across each row in document order, which for a gallery sorted
   newest-first is the only order that makes sense.
   `align-items: start` keeps every image at its own aspect ratio: these run
   1:1 and 3:4 and a few 16:9, and stretching a row to a common height would
   crop or letterbox most of them. Row bottoms are ragged as a result, which
   is the honest trade. */
.sm-grid {
  display: grid;
  /* `min(230px, 100%)` and not a bare 230px: a bare minimum cannot shrink, so
     on a screen narrower than one tile the track stayed 230px while its
     container went to 110px and the tiles hung off the edge. Measured at
     400px viewport: grid track 110px, tile 230px. */
  grid-template-columns: repeat(auto-fill, minmax(min(230px, 100%), 1fr));
  gap: 0.7rem;
  align-items: start;
}
/* TWO COLUMNS ON A PHONE. At 230px minimum a 390px screen got one tile per
   row, each the full width of the glass, and 216 of them in a column is a
   scroll measured in metres. */
@media (max-width: 40rem) {
  .sm-grid { grid-template-columns: repeat(auto-fill, minmax(min(150px, 100%), 1fr));
             gap: 0.4rem; }
}
/* MARGIN MUST STAY 0. An auto margin on a grid item disables `justify-self:
   stretch`, so the tile is sized to fit its content instead of filling its
   column -- and before the lazy images load, that content is nothing. It
   shipped as `margin: 0 auto` to centre capped tiles and made the whole
   gallery render EMPTY: 568 tiles, every one 0px wide, in three columns of
   298px. Capped tiles centre themselves with an inline width instead. */
.sm-tile { display: block; margin: 0; line-height: 0; position: relative; }
.sm-tile-link { display: block; line-height: 0; }
.sm-tile img { width: 100%; height: auto; border-radius: 2px;
               /* 0.18s, not 0.12s: this now carries the series rotation's
                  fade as well as the hover, and at 0.12s the dip read as a
                  flicker rather than a transition. */
               transition: opacity 0.18s ease-in-out; }
.sm-tile:hover img { opacity: 0.86; }
/* Preview only: a staged image is dimmed and corner-marked so curating is
   not guesswork about which of two thousand tiles is already live. */
.sm-tile[data-staged] img { opacity: 0.55; }
.sm-tile[data-staged]:hover img { opacity: 0.95; }
.sm-tile[data-staged]::after {
  content: ""; position: absolute; top: 5px; right: 5px; width: 7px; height: 7px;
  border-radius: 50%; background: var(--sm-accent);
}

/* The archive control exists ONLY while the local curation server is running
   -- gallery.js adds the class after probing /curate/health, which the
   deployed site does not have. A visitor never sees it. */
.sm-archive {
  position: absolute; top: 5px; left: 5px; width: 26px; height: 26px;
  border: 0; border-radius: 50%; cursor: pointer; line-height: 1;
  font-size: 1.05rem; background: rgba(20, 18, 15, 0.72); color: #fff;
  opacity: 0; transition: opacity 0.1s ease-in;
}
.sm-tile:hover .sm-archive, .sm-archive:focus { opacity: 1; }
.sm-archive:hover { background: var(--sm-accent); }
.sm-archive[disabled] { opacity: 1; background: var(--sm-ink-faint); cursor: wait; }

/* How many takes this tile stands for, while collapsed. */
.sm-takes {
  position: absolute; bottom: 6px; right: 6px; font-family: var(--sm-sans);
  font-size: var(--sm-text-xs); letter-spacing: var(--sm-track-ui); padding: 0.14rem 0.45rem;
  border-radius: 999px; background: rgba(20, 18, 15, 0.78); color: #fff;
  pointer-events: none;
}

.sm-param-list { list-style: none; padding: 0; margin: 0.6rem 0 0;
                 display: flex; flex-direction: column; gap: 0.35rem; }
.sm-param-list code { font-family: var(--sm-mono); font-size: var(--sm-text-sm);
                      background: var(--sm-paper-sunk); padding: 0.2em 0.5em;
                      border-radius: 3px; }
/* While collapsed the badge is a LINK to the whole run, so the obvious click
   goes to the interesting thing rather than to one frame of it. */
a.sm-takes { pointer-events: auto; text-decoration: none; }
a.sm-takes:hover { background: var(--sm-accent); }

/* Step through the takes of a collapsed run. Hidden until the tile is
   hovered, so a grid of a thousand tiles is not a grid of two thousand
   buttons -- and always visible where hover does not exist. */
.sm-takenav {
  position: absolute; bottom: 6px; left: 6px; display: flex; gap: 3px;
  opacity: 0; transition: opacity 0.12s ease-in;
}
.sm-tile:hover .sm-takenav, .sm-takenav:focus-within { opacity: 1; }
.sm-takenav button {
  font-family: var(--sm-sans); font-size: var(--sm-text-sm); line-height: 1;
  width: 1.4rem; height: 1.4rem; padding: 0; cursor: pointer;
  border: 0; border-radius: 999px; color: #fff;
  background: rgba(20, 18, 15, 0.78);
}
.sm-takenav button:hover { background: var(--sm-accent); }
@media (hover: none) {
  .sm-takenav { opacity: 1; }
}

/* NESTLED. This was a 1.6fr/1fr grid with `object-fit: contain`, so a portrait
   picture sat in a landscape box and left a wide band of dead space between
   the image and its text -- the boundary was inside the image's own frame, not
   in the gap. A flex row with `width: auto` on the image makes the frame match
   the picture exactly, so the text begins where the picture ends. */
.sm-hero {
  position: relative;
  display: flex; flex-wrap: wrap; align-items: flex-start; gap: 0 1.1rem;
  margin: 0 0 1.8rem; padding: 0 0 1.4rem;
  border-bottom: 1px solid var(--sm-rule);
}
.sm-hero-frame { display: block; flex: 0 1 auto; max-width: 68%; min-width: 0; }
.sm-hero img {
  /* 55vh, down from 62vh: a portrait pick stood ~1000px tall on a laptop and
     pushed every other picture below the fold. */
  display: block; max-height: 55vh; max-width: 100%;
  width: auto; height: auto;
  border-radius: 2px; cursor: zoom-in;
}
.sm-hero-side {
  /* A MEASURE, not the whole remaining width. Beside a portrait picture the
     leftover column was 1025px and the prompt ran in one enormous line. */
  flex: 1 1 15rem; min-width: 0; max-width: 34rem;
  font-family: var(--sm-sans); align-self: stretch;
}
/* The pane is dismissable. It is a landing device, and a reader who does not
   want it should not have to filter something to make it go away. */
.sm-hero-close {
  position: absolute; top: 0; right: 0; z-index: 1;
  width: 1.7rem; height: 1.7rem; padding: 0; line-height: 1;
  font-size: var(--sm-text-lg); cursor: pointer; border-radius: 999px;
  background: none; border: 1px solid var(--sm-rule); color: var(--sm-ink-faint);
}
.sm-hero-close:hover { border-color: var(--sm-accent); color: var(--sm-accent); }

.sm-hero-kicker {
  margin: 0 0 0.5rem; font-size: var(--sm-text-xs); letter-spacing: var(--sm-track-wide);
  text-transform: uppercase; color: var(--sm-accent);
}
.sm-hero-prompt {
  margin: 0 0 0.9rem; font-size: var(--sm-text-sm); line-height: 1.55;
  color: var(--sm-ink-soft);
}
.sm-hero-pills, .sm-hero-nav { display: flex; flex-wrap: wrap; gap: 0.35rem; }
.sm-hero-nav { margin-top: 0.9rem; }
.sm-hero-pill, .sm-hero-all, .sm-hero-again {
  font: inherit; font-size: var(--sm-text-xs); letter-spacing: var(--sm-track-ui);
  padding: 0.24rem 0.64rem; border-radius: 999px; background: none;
  cursor: pointer; border: 1px solid var(--sm-rule); color: var(--sm-ink-soft);
}
.sm-hero-pill.is-theme { border-color: var(--sm-depart); color: var(--sm-depart); }
.sm-hero-pill:hover, .sm-hero-all:hover, .sm-hero-again:hover {
  border-color: var(--sm-accent); color: var(--sm-accent);
}
@media (max-width: 52rem) {
  .sm-hero-frame { max-width: 100%; }
  .sm-hero img { max-height: 46vh; }
  .sm-hero-side { margin-top: 0.8rem; }
}

.sm-curate-off {
  font-family: var(--sm-sans); font-size: var(--sm-text-sm); margin: 0.2rem 0 1rem;
  padding: 0.5rem 0.7rem; border-left: 3px solid var(--sm-accent);
  background: rgba(0, 0, 0, 0.04); color: var(--sm-ink-soft);
}
.sm-lightbox {
  position: fixed; inset: 0; z-index: 50; background: rgba(12, 11, 9, 0.94);
  display: flex; align-items: center; justify-content: center; gap: 0.5rem;
  padding: 2rem 1rem;
}
.sm-lb-fig { margin: 0; max-width: 92vw; max-height: 88vh; display: flex;
             flex-direction: column; gap: 0.7rem; }
.sm-lb-fig img { max-width: 100%; max-height: 76vh; object-fit: contain;
                 border-radius: 2px; cursor: zoom-in; }

/* MAGNIFIED. The figure becomes a fixed window and the image sits inside it
   at its NATURAL size, panned by transform as the cursor moves -- so what you
   see is the actual pixels the model produced rather than an upscale of
   them. max-width/max-height have to be unset or the image would keep being
   squeezed to fit the very frame we are trying to look past. */
.sm-lightbox.is-zoomed .sm-lb-fig {
  overflow: hidden; width: 92vw; height: 82vh; max-width: none; max-height: none;
  cursor: zoom-out; align-items: flex-start;
}
.sm-lightbox.is-zoomed .sm-lb-fig img {
  max-width: none; max-height: none; width: auto; height: auto;
  cursor: zoom-out; transition: none; border-radius: 0;
}
/* The caption would push the image out of the window while magnified. */
.sm-lightbox.is-zoomed .sm-lb-fig figcaption { display: none; }
.sm-lightbox.is-zoomed .sm-lb-prev,
.sm-lightbox.is-zoomed .sm-lb-next { opacity: 0.25; }
.sm-lb-fig figcaption { font-family: var(--sm-sans); font-size: var(--sm-text-sm);
                        line-height: 1.5; color: #b9b2a3; max-width: 46rem;
                        margin: 0 auto; text-align: center;
                        max-height: 8em; overflow-y: auto; }
.sm-lightbox button {
  background: none; border: 0; color: #b9b2a3; font-size: 2.4rem; line-height: 1;
  cursor: pointer; padding: 0.4rem 0.8rem; flex: 0 0 auto;
}
.sm-lightbox button:hover { color: #fff; }
.sm-lb-close { position: absolute; top: 0.6rem; right: 1rem; font-size: 2rem; }

.sm-image-full { margin: 0 0 1.5rem; }
/* A series or image page title: the first clause of a prompt, which is
   longer than an essay's title and sits a step smaller. */
.sm-title-series { font-size: clamp(1.5rem, 3.4vw, 1.9rem); }
.sm-image-nav { margin: 2rem 0 0; }
/* The facts about a picture, as a labelled list. */
.sm-params { margin: 1.4rem 0 0; font-family: var(--sm-sans); font-size: var(--sm-text-sm);
             display: grid; grid-template-columns: max-content 1fr; gap: 0.3rem 1rem; }
.sm-params dt { color: var(--sm-ink-faint); text-transform: uppercase;
                letter-spacing: var(--sm-track-label); font-size: var(--sm-text-xs); padding-top: 0.15em; }
.sm-params dd { margin: 0; color: var(--sm-ink-soft); }
.sm-params dd + dd { grid-column: 2; }
.sm-params code { font-family: var(--sm-mono); font-size: var(--sm-text-sm);
                  background: var(--sm-paper-sunk); padding: 0.12em 0.4em; border-radius: 3px; }
/* NEVER LARGER THAN THE FILE. `width: 100%` stretched 133 images that are
   512px on a side to the 688px measure, which on a 2x display is a quarter of
   the pixels the frame has -- the "blurry site" the publish floor exists to
   prevent, reintroduced on the one page that shows the picture big. */
.sm-image-full img { width: auto; max-width: 100%; height: auto;
                     margin-inline: auto; border-radius: 2px; }
/* THE PROMPT IS THE CAPTION. It was set in the monospace face inside a sunk
   box, which reads as a terminal transcript; it is the words the picture
   was made from, and it reads in the serif like the rest of the site. */
.sm-prompt {
  font-family: var(--sm-serif); font-size: 1.05rem; line-height: 1.55;
  border-left: 2px solid var(--sm-rule); padding: 0.1rem 0 0.1rem 1.1rem;
  margin: 0 0 1rem; color: var(--sm-ink-soft); white-space: pre-wrap;
}

@media print {
  /* The filter header and the lightbox are screen furniture; printing the
     gallery should print the pictures. `.sm-panel` was the old sidebar. */
  .sm-gallery-head, .sm-lightbox, .sm-hero-nav, .sm-hero-close { display: none; }
  .sm-grid { grid-template-columns: repeat(2, 1fr); }
}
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
  body { font-size: 11pt; }
  .sm-head, .sm-foot, .sm-nav, .sm-anchor, .sm-skip, .sm-one-nav,
  .sm-read-next, .sm-pills, .sm-depart-card, .sm-all-work { display: none; }
  .sm-trim, .sm-wide, .sm-full { max-width: none; padding: 0; }
  /* The landing page on paper: no picture, no full-screen stage, and his
     name in type (a mask is a background, and backgrounds do not print). */
  .sm-banner, .sm-stage::before, .sm-signature-ink { display: none; }
  .sm-stage { min-height: 0; padding: 0; display: block; }
  .sm-signature-name { position: static; width: auto; height: auto; clip-path: none;
                       font-size: 2rem; font-weight: 600; }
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
             _PROSE, _FIGURES, _CARDS, _GALLERY, _CODE, _pygments_css(), _PRINT]
    return "\n".join(p.strip("\n") for p in parts) + "\n"


def stylesheet_version():
    """Content hash -> the cache-buster. No integer for anyone to forget."""
    return hashlib.sha256(stylesheet().encode("utf-8")).hexdigest()[:8]
