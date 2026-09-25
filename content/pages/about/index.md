---
title: About
slug: about
date: 2026-09-25
status: published
summary: "Sean MacRae — data and machine learning since 2008. Essays, projects, and a gallery, on a site built by hand."
---

I have worked in data and machine learning since 2008, and for most of that time
everything I built lived behind a corporate firewall. Models that shipped, code
that ran for years, the arguments that made them good — none of it is anything I
can show anyone.

I put the first version of this site up in 2020 for exactly that reason, feeling
a lot like the cobbler with no shoes. It has been rebuilt once since, off
WordPress and onto something I control end to end. The reason has not changed.

## What is here

**Writing.** Some of it is worked problems — fitting an epidemiological model to
case data and then refusing to forecast with it, or following Koch's snowflake
out to a perimeter that runs to infinity around a finite area. Some of it is
argument: why technically excellent data scientists are so often not being
scientific, and why evaluating a model on out-of-time data is usually peeking
into the future. And some of it is neither, because a copy of a copy is more
interesting to me than most originals.

**Projects.** Things built far enough to be used rather than described. [Mana
Map](/projects/mana-map/) is the largest: a workbench for designing and
measuring Magic: the Gathering Commander decks, on an embedding atlas of ~34,900
cards and a seeded simulator, where a claim about a deck is worth what the
experiment behind it is worth.

**A [gallery](/gallery/)** of roughly 2,400 generated images. Its themes are not
hand-tagged — the distinct prompts are embedded, clustered, and named only from
words their members demonstrably share. When no word covers a group honestly,
the tool declines to name it rather than inventing one.

## How it is built

By hand. No framework, no CMS, no runtime backend. `content/` is markdown,
`docs/` is the rendered HTML and is committed, so pushing is deploying — and CI
rebuilds the whole tree and asserts it is byte-for-byte identical, which only
means anything because a file that stops being generated actually disappears.

That is not minimalism as a pose. I wanted something I could point at as readily
as write on, where the measurements behind a claim are in the repository next to
the claim. The parts that were tried and reverted are written down too, because
the measurement is usually the useful half.

## Otherwise

Comics, which is where four of these essays started and where a good deal of my
thinking about myth and character still lives. Magic, which is where Mana Map
came from. Two-thirds of an acre in the East Bay, and a family I would rather be
outside with than writing about.

You can reach me at [s.mac925@gmail.com](mailto:s.mac925@gmail.com), or find the
code at [github.com/macrae](https://github.com/macrae).
