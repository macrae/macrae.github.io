# Editing the site

Everything a visitor reads is a text file under `content/`. Edit the file,
look at it, publish it. No code changes and no assistant needed.

```bash
make write                         # live preview, staged work included
make publish MSG="what changed"    # check, commit, push: live in a minute or two
```

**Provenance marks are switched off** (11 December 2026). No page shows
"Written without AI", "AI-assisted" or any other label, and `mark:` and
`disclosure:` are not needed to publish. Pages that already carry them keep
them, unused, until you decide what replaces the scheme. The switch is
`MARKS_SHOWN` in `src/sitegen/spec.py`.

## Where the words are

| You want to change | Edit |
|---|---|
| The landing page's opening | `content/fragments/home.md` |
| The words at the top of the Side projects page | `content/fragments/work.md` |
| The words at the top of the Writing page | `content/fragments/essays.md` |
| A piece (Mana Map, ComicsNet, Fambam) | `content/work/<slug>/index.md` |
| A chapter of a piece | `content/work/<slug>/<chapter>/index.md` |
| An essay | `content/posts/<slug>/index.md` |
| Any heading, label or fixed sentence ("Recently updated", "Side projects", the 404 page, page descriptions) | `content/site.toml` |

What is **not** content: addresses, the navigation, the list of marks and
categories, the design. Those are code (`src/sitegen/spec.py`, `design.py`).

The landing page, the Side projects page and the Writing page list everything by
themselves. You never add a piece or an essay to a list. A category filter
shows up on the Writing page once three essays share it, and "Recently updated"
on the landing page once three things have moved.

## The top of a page (front matter)

```yaml
---
title: "Fambam, Hearth-Spark"
slug: fambam                # must equal the folder name
date: 2026-12-09
updated: 2026-12-20         # optional; shows as "revised December 2026"
status: staged              # staged | published | archived
subtitle: "One line."       # pieces only, required to publish: under the title
summary: "One sentence."    # a piece's abstract, under the date; also in lists
mark: ai-assisted           # optional; shown nowhere while marks are off
disclosure: [prose, images] # optional; `summary` here hides the summary
layout: full                # pieces only: prose | wide | full
order: 2                    # chapters only: its place in the piece
category: machine-learning  # essays only
tags: [comics]              # essays only
---
```

**Status.** `staged` shows in `make write` and nowhere public. `published` is
live. `archived` is kept in the repository and shown nowhere. To release a
page, change `staged` to `published` (an essay also needs `summary`,
`category` and `tags`; a piece needs `subtitle` and `summary`).

**Every piece's landing page opens the same way**, in this order: the title,
the subtitle (one line, at most 15 words), the date, the line naming its
pages, and the abstract (`summary`, at most 60 words). The site draws that
part; you write only the two lines. Everything below it is yours. The build
refuses a published piece without them.

**`trail: The cards`** on a piece puts one line under its date that names the
piece and its chapters (the page you are on is plain text, the others are
links), and one link at the foot to the next page. The value is the name the
page goes by in that line; a chapter can set its own shorter name the same
way. **A piece with chapters must have it**: the build refuses one without,
even while every chapter is staged. The foot link's wording is in
`content/site.toml` under `[pieces]`.

**`hero: hero.jpg`** on a piece is its picture: small beside it on the landing
page, across its row on the Side projects page, and what a shared link shows. Make
one with `.venv/bin/python tools/hero.py <slug> <picture> [<picture> ...]`
(one picture fills the frame; several sit side by side), which writes
`content/work/<slug>/hero.jpg`. Leave the line out and the piece has no
picture; nothing stands in for it.

**A photograph in a page goes through `make photo`, never by copying the
file in.** A phone photo records where it was taken, when, and on which
phone.

```bash
make photo TO=mana-map SRC=~/Downloads/IMG_4032.HEIC          # a piece
make photo TO=mana-map/cardbert SRC="~/a.jpg ~/b.jpg"         # a page of one
make photo TO=kochs-snowflake SRC=~/Downloads/board.jpg       # an essay
```

It turns the picture upright, scales it to at most 1600 pixels, writes it as
WebP beside the page (in an essay's `media/`) with nothing in it but the
picture, and prints the line to paste, with the description left for you to
write. A test reads every picture under `content/` and fails on one that
carries anything else. The tool cannot see what is in the frame: look for a
face, a house number or a screen in the background before you publish.

**`viewer: true`** on a piece or a chapter turns its picture grids into a
viewer: click a picture and it opens large, with a close button and arrows to
step through every picture on the page (arrow keys and swipes work too). The
button labels are in `content/site.toml` under `[viewer]`.

**`mark` and `disclosure`** are optional and shown nowhere while marks are
off. One part still acts: `summary` listed in `disclosure` means a model
drafted the summary line, and **a summary flagged that way is shown nowhere**.
Rewrite the summary yourself, remove `summary` from the list, and it appears.

## The landing page's opening

Everything on the first screen is set in `content/fragments/home.md`. Every
key is optional; leave one out and that part is simply not there.

```
---
featured: [mana-map]                  # pieces pinned to the top of the list
banner: landing/banner.jpg            # the picture behind the opening
banner_alt: A hazy city skyline under a bright sun
banner_focus: 64% 62%                 # which part survives cropping: across, down
emblem: landing/emblem.png            # your drawn mark, beside the words
---
Father, husband, born and raised in the Bay Area.\
Applied scientist in statistics and machine learning.

These are the things I finished. And some of the things I started.
```

- **Your name** is printed large above the words, always. It is not in this
  file: it is the site's author.
- **The words** are ordinary markdown, set in one plain style. The last
  paragraph is printed a shade darker than the ones above it. Keep it short:
  on a desktop the name, these words and the first row of side projects
  share the first screen.
- **With a banner** the picture is a band across the top and your name sits
  on its lower edge. Without one the page is a single column.
- **The emblem** is your drawing, cut out of a photo and painted in the
  text colour (light or dark). It sits beside the words on a wide screen and
  above them on a phone. The header link says "Home" on every page (`home`
  under `[chrome]` in `content/site.toml`).
- **Below the opening** every side project is a picture with its title and
  `subtitle:`, and every piece of writing is its title and year. Nothing
  here is listed by hand. The two headings are `pieces_heading` and
  `essays_heading` under `[landing]` in `content/site.toml`.
- **The banner and the emblem** live in `content/assets/landing/`. To change one:

  ```
  make landing BANNER=~/Downloads/new-photo.jpg
  make landing EMBLEM=~/Downloads/drawing.jpg CROP=0.03,0.15,0.97,0.97
  ```

  `CROP` (left, top, right, bottom, as fractions) leaves out a table edge or
  a shadow. The emblem wants dark ink on lighter paper.

  It strips the photo's metadata (a phone photo records where it was taken)
  and keeps your original in `archive/landing/`, which is not published. Then
  `make write` to look, `make publish` to release.
- **Fine tuning** (banner height, how strongly it fades, the space under the
  words) is three `--sm-…` values at the top of `src/sitegen/design.py`.

The browser editor can change the words and the keys; pictures are a local
step.

## Writing

Plain markdown. Raw HTML passes through. Maths goes between dollar signs with
no space inside (`$n \le m$`); prices are safe (`$95 and $271`).

**Pictures.** Put the file in the page's own folder and reference it by name:
`![What it shows](diagram.webp)`. A piece ships every file beside its
`index.md`, so do not leave notes or drafts there. An essay ships only its
`media/`, `fig/`, `js/` and `data/` folders. Write alt text.

**A new page.**

```bash
make new KIND=piece SLUG=my-thing
make new KIND=chapter SLUG=part-two IN=my-thing
make new KIND=essay SLUG=an-essay
```

It starts staged.

**A display equation** is a paragraph that is only `$$…$$`.

**Charts and diagrams.** The figures in Koch's Snowflake, Inverse Modeling
COVID-19 and ComicsNet are drawn by `tools/koch_figures.py`,
`covid_figures.py` and `comicsnet_figures.py`, and sit in the page between
`<!-- koch:… -->`, `<!-- covid:… -->` and `<!-- comicsnet:… -->` markers.
Edit the caption (`<figcaption>`) and the words around a figure freely; to
change the figure itself, change the tool and run it with `--write`
(`.venv/bin/python tools/comicsnet_figures.py --write`). They follow light and
dark by themselves.

**Several pictures as one group**, captioned:

```html
<figure class="sm-gallery-fig"><div class="sm-gallery sm-cols-3">
<figure><img alt="What it shows" src="media/a.webp"/><figcaption>A</figcaption></figure>
…
</div><figcaption>What the group shows.</figcaption></figure>
```

Leave out `sm-cols-3` and the columns fit the width. A screenshot of a web
page goes in `<figure class="sm-screenshot">`, which gives it a thin frame.

**A Magic card's name that shows the card on hover**, as on Mana Map (the
Mana Map piece does it for Harmonize and Concentrate). Put the card's
picture beside the page (e.g. `cards/harmonize.webp`, Scryfall's `normal`
image saved as webp), add `card_previews: true` to the front matter, and
write the name as:

```html
<a href="https://seanmacrae.com/manamap/?card=Harmonize" data-card="cards/harmonize.webp" data-type="Sorcery">Harmonize</a>
```

The link opens the card on the map either way; the hover is extra.

**Fambam's cards.** The grids between the `<!-- cards:… -->` markers are
written by `make fambam SRC=<the private folder>`. Edit the headings and
sentences around them freely; leave the markers.

## Looking at it

`make write` opens the whole site, staged pages included, at
http://127.0.0.1:8765/ and rebuilds on every save. If the build refuses an
edit, the last good version keeps showing with a red bar at the top naming
the file and the problem. Fix the file; the bar goes away.

`make dev` serves the public build through the real Worker (redirects, the
404 status). You rarely need it for writing.

## Publishing

```bash
make publish MSG="mana map: clearer opening"
```

It runs every check, lists the pages that will change and any that are **new
to the public site**, asks once, commits `content/` and `docs/`, and pushes
`main`. CI then renders, checks and deploys. It refuses, and says why, if a
check fails, if you are not on `main`, if `main` is behind the remote
(`git pull --rebase` first), or if anything other than content has changed.

A plain `git push` of a content-only commit works too: on `main`, CI renders
`docs/` for you and commits it. After that, or after a browser edit, pull
before you edit locally.

**If CI refuses a push**, nothing goes live and the site is unchanged. The
run's log names the page and the reason, in the same words `make check`
prints locally.

To take something back: `git revert <commit>` and publish that.

## From a browser

`https://seanmacrae.com/admin` is the quickest way to change words. Nothing
to install, and it works on a phone.

- **Find.** Type any words from the site into the box at the top. Every place
  they appear is listed, with the page it is on; click one and the editor
  opens with that sentence highlighted.
- **Or pick the page** from the list, by its title.
- **Or go straight from a page you are reading.** Make a browser bookmark
  whose address is the line below. Clicking it on any page of the site opens
  the editor for that page.

  ```
  javascript:location.href='https://seanmacrae.com/admin?page='+encodeURIComponent(location.pathname)
  ```

A page opens as its words and nothing else: the title, subtitle and summary,
then each paragraph, heading and caption in a box of its own, in the order
they appear. Charts, pictures, equations and card grids are not shown; a grey
line marks where each one sits. `content/site.toml` opens as one labelled box
per phrase. Change what you like and press **Save and publish**: only the
boxes you changed are written, and the page then shows what CI did with the
save (live, or refused and why).

- To add a paragraph, leave an empty line inside a box and keep typing. To
  remove one, empty its box.
- Links and emphasis are markdown, as in the files: `[words](address)`,
  `*emphasis*`.
- **Status** releases a page (`published`) or takes it down (`staged`).
- **the whole file**, at the top of the editor, shows everything in one box,
  as before, for the rare change the boxes do not offer (a picture's
  description, a table inside a figure, a setting).

It cannot upload pictures, create or delete pages, or preview an unsaved
edit: do those locally. If a page changed since you opened it, nothing is
written over it; what you typed is shown back to you above the current
version.

It is off until it has been set up once (`DEPLOY.md`, "/admin").
