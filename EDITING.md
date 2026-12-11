# Editing the site

Everything a visitor reads is a text file under `content/`. Edit the file,
look at it, publish it. No code changes and no assistant needed.

```bash
make write                         # live preview, staged work included
make publish MSG="what changed"    # check, commit, push: live in a minute or two
```

**One rule before anything else: the mark is yours to keep true.** Every page
says how it was made (`mark:`). Nothing can check that for you. If a model
helps you draft or edit a paragraph, change the mark in the same edit.

## Where the words are

| You want to change | Edit |
|---|---|
| The landing page's opening | `content/fragments/home.md` |
| The words under every Midjourney Musings picture | `content/fragments/musings.md` (optional; must carry its own `mark:`) |
| A piece (Mana Map, ComicsNet, Fambam) | `content/work/<slug>/index.md` |
| A chapter of a piece | `content/work/<slug>/<chapter>/index.md` |
| An essay | `content/posts/<slug>/index.md` |
| Any heading, label or fixed sentence ("Recently updated", "Another →", the 404 page, page descriptions) | `content/site.toml` |

What is **not** content: addresses, the navigation, the list of marks and
categories, the design. Those are code (`src/sitegen/spec.py`, `design.py`).

The landing page and the Work page list pieces by themselves. You never add a
piece to a list.

## The top of a page (front matter)

```yaml
---
title: Fambam the First
slug: fambam                # must equal the folder name
date: 2026-12-09
updated: 2026-12-20         # optional; shows as "revised December 2026"
status: staged              # staged | published | archived
summary: "One sentence."    # shown under the title and in lists
mark: ai-assisted           # see below
disclosure: [prose, images] # the evidence for the mark
layout: full                # pieces only: prose | wide | full
order: 2                    # chapters only: its place in the piece
category: machine-learning  # essays only
tags: [comics]              # essays only
---
```

**Status.** `staged` shows in `make write` and nowhere public. `published` is
live. `archived` is kept in the repository and shown nowhere. To release a
page, change `staged` to `published`; the build then insists on `mark` and
`disclosure` (and `summary`, `category`, `tags` for an essay).

**Mark and disclosure.** They must agree, and the build refuses a pair that
does not.

| `mark` | True when | `disclosure` |
|---|---|---|
| `typewritten` | written on a typewriter; no spell-check, no model | `[]` |
| `no-ai` | no language model was involved in the words | `[]`, or `[images]` / `[code]` if those were generated |
| `ai-assisted` | your content; a model helped draft or edit; you read every word | must include `prose` |

`summary` in `disclosure` means a model drafted the summary line. **A summary
flagged that way is shown nowhere.** Rewrite the summary yourself, remove
`summary` from the list, and it appears.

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

It starts staged, with no mark: only you can say how it was made.

**Fambam's cards.** The grids between the `<!-- cards:… -->` markers are
written by `make fambam SRC=<the private folder>`. Edit the headings and
sentences around them freely; leave the markers.

## Looking at it

`make write` opens the whole site, staged pages included, at
http://127.0.0.1:8765/ and rebuilds on every save. If the build refuses an
edit, the last good version keeps showing with a red bar at the top naming
the file and the problem. Fix the file; the bar goes away.

`make dev` serves the public build through the real Worker (redirects, the
random Musings picture). You rarely need it for writing.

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

`https://seanmacrae.com/admin` lists the same files and edits them in a text
box. Saving makes a commit; the page then shows what CI did with it (live, or
refused and why). It cannot upload pictures, create or delete pages, or
preview an unsaved edit: do those locally. If a file changed since you opened
it, your version is not written over it; both are shown.

It is off until it has been set up once (`DEPLOY.md`, "/admin").
