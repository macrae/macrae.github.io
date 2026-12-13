# The front end

> **The gallery was removed on 12 December 2026.** Most of this page is the
> record of its grid and `gallery.js`, which no longer exist; the CSS lessons
> still hold.

> **Drawn figures (December 2026)** are not in this page: the `sm-d-*` chart
> classes, `.sm-cols-*` galleries and `.sm-screenshot`, and how they were
> checked, are in `notes/essays.md`.

One stylesheet generated from `design.py`, one script (`gallery.js`), no
framework and no build step for either. This is what that cost to get right.

## The shape of the gallery page

```
┌─ header ──────────────────────────────────────────────────┐
│ Gallery  N prompts of M takes   [Slideshow]  │  THEME …    │
│                                              │  YEAR  …    │
│ + ALL FILTERS  62 more                                     │
├─ active filters ──────────────────────────────────────────┤
│ Filtered by [ game boy × ] [ 2023 × ]        Clear all     │
├─ one at random ───────────────────────────────────────────┤
│ ┌────────┐  ONE AT RANDOM FROM 559                     [×] │
│ │ image  │  the full prompt                                │
│ └────────┘  [theme] [facet] [facet] …                      │
│             Browse all 219   Show me another               │
├─ the grid ────────────────────────────────────────────────┤
│  one tile per prompt, newest first, one long scroll        │
```

Four decisions worth keeping:

- **The header IS the filter.** It replaced a 210px sidebar that squeezed the
  grid into a strip. The primary groups sit *beside* the title — that is the
  horizontal space a two-word title leaves spare — and the long tail is one
  `<details>` away.
- **One per prompt is the gallery, not a mode.** Every prompt was run several
  times; showing all takes made the grid mostly repetition (568 tiles for 219
  ideas). The collapsed tile carries its "N takes" badge, flips through the run
  on hover, and steps with arrows.
- **One long scroll.** No pager. Every tile is lazily loaded, so rendering them
  all costs markup, not pictures.
- **Newest first, rendered by the SERVER.** Document order is display order, so
  a reader without JavaScript gets the same gallery.

## Layout bugs, and what each one taught

Four shipped in one session. Each was found only when reported, and the common
cause was measuring the thing just built rather than looking at the page.

**`[hidden]` needs an author rule.** `hidden` works only because the browser's
stylesheet says `[hidden]{display:none}` — and *any* author rule setting
`display` on the same element beats it, because author origin outranks
user-agent. `.sm-lightbox{display:flex}` left a fixed, full-screen, opaque
overlay permanently on top of the gallery; `.sm-tile{display:block}` made
filtering do nothing visible. One missing
`[hidden]{display:none!important}`, three broken features, all of which looked
like JavaScript bugs.

**An auto margin on a grid item disables stretch.** `margin: 0 auto`, added to
centre tiles capped below the cell width, made each tile size to its content —
and the content is a lazy `<img>` at `width:100%`, which depends on the tile.
Circular, resolves to zero. Measured: 568 tiles, every one 0px wide, inside
three grid columns of 298px. A capped tile gets an **explicit** inline
`width: min(<native>px, 100%)` instead; it must have a size before its image
loads.

**A two-column grid must have exactly two children.** `.sm-gallery-layout` was
`210px 1fr`; adding the hero as a third child put the grid into the *sidebar
column of the next row*, on top of the filters. Measured before the fix: panel
`24..234`, grid `24..234`.

**A bare `minmax` minimum cannot shrink.** At a 400px container the track went
to 110px while the tiles stayed 230px and hung off the edge.
`minmax(min(230px, 100%), 1fr)`.

And one that is not a bug but reads like one: **`main` had `margin: 0`**, so on
a monitor wider than `--sm-gallery` the whole gallery pinned to the left with
empty page beside it.

## Sizing the header: the obvious direction was wrong

Showing every facet value made a 587px band — taller than the sidebar it
replaced was wide. Tightening the columns from 190px to 170px made it **worse**
(874px): narrower columns mean *more* of them, so each group wraps more. Swept
against the real 76 values at 1440px:

```
150px  8 cols  1049px        260px  5 cols   587px
170px  7 cols   874px        300px  4 cols   689px
190px  6 cols   622px        360px  3 cols   645px
220px  5 cols   587px   <--  240px sits in this plateau
```

Even at the optimum it was a wall. The fix was not tuning: put the primary
groups **beside** the title and fold the rest. `587 → 437 → 253px`.

## JavaScript

`gallery.js` is one IIFE, no dependencies, and everything in it degrades. The
server renders the grid, the facet pills are real `<a>` links with the filter
in the fragment, and the script upgrades them in place.

- **`defer` is the default.** Scripts are emitted in `<head>`, so without it
  they run before the document they are about exists. The gallery shipped
  exactly like that once: `getElementById` returned null, the script's own
  guard returned early, and nothing filtered, errored or logged.
- **Scripts carry a content-hash cache-buster.** They did not, while the
  stylesheet always had one, so every JS change reached a first-time visitor
  and nobody else. It cost a real debugging detour: a feature measured as
  correct from `curl` and dead in the browser, on identical bytes.
- **An unknown fragment key is treated as a facet group.** `sort=date` became a
  group nothing satisfied and filtered the grid to zero. Every new key needs an
  explicit branch in `fromHash`.
- **Don't keep a second array of tiles.** `docOrder` held the pristine document
  order for the sort toggle; the archive handler pruned `tiles` and not it, so
  the next toggle resurrected archived tiles — detached from the DOM, invisible,
  but counted. The header read "977 of 974 images". Both the toggle and the
  array are gone; the hover-flip finds a run's siblings by filtering `tiles` at
  hover time rather than from a map, for the same reason.
- **A transition needs time to be seen.** The series rotation faded by dipping
  opacity and swapping on load — but every take is preloaded when the hover
  begins, so that was the same tick and the dip never painted. Sampling
  computed opacity every 55ms proved it never left its resting value. Holding
  the dip 150ms and waiting on *both* the image and the clock gives
  `0.55 → 0.40 → 0.25 → 0.44 → 0.55`.

## Curation

`tools/curate.py` serves `preview/` **and** a write endpoint, so the X button
on a tile archives an image for real. Two things about that:

- **Use the port it prints.** A plain `http.server` on the same directory
  serves an identical page with no `/curate`, the archive buttons never render,
  and clicking does nothing. The page now says so when the probe fails —
  "absent rather than broken" is right for the deployed site and wrong for a
  preview.
- **It writes while you work.** Any tool that reads `index.json`, computes for
  minutes and writes it back will silently restore whatever was archived in
  between. `gallery_index.write_fields()` merges only the fields a tool owns
  into a fresh read. It proved itself in production on the run that introduced
  it: *"6 image(s) were re-filed by the curation server while this ran."*

## Verifying in a browser

- **`preview/` is a SECOND RENDERED TREE and nothing keeps it current.** It is
  gitignored, so a stale copy never appears in `git status`, and `make site` does
  not touch it — only `make preview` does. After a renderer change it keeps
  serving the OLD markup from whatever port you left running, and the failure
  looks like a bug in the change you just made. It reported a Python
  `http.server` 404 on a link that had already been fixed in `docs/`: the tree
  was three commits old and the give-away was the error page's own format, which
  is neither GitHub's nor Cloudflare's. **Read which server answered before
  debugging what it said** — `lsof -a -p <pid> -d cwd -Fn` prints the directory,
  and more than one listener on a port is normal here.

- **Take a screenshot.** Numbers describe what you asked about; a screenshot
  shows what is there. The header measured 437px and "shorter than 587" read as
  success — it was still a wall, and one look said so two rounds earlier.
- **A backgrounded tab does not lazy-load.** `document.visibilityState` is
  `"hidden"` while a page is driven remotely, so captures show unpainted tiles
  and look like a broken grid. Check `naturalWidth` before believing it.
- **Synthetic `mouseenter` is not hover.** It fires listeners but leaves state
  that confuses the next assertion. Arrow clicks are reliable to test; hover
  rotation is better verified by watching `src` and opacity change.
