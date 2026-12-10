---
title: ComicsNet
slug: comics-classifier
date: 2020-05-01
status: published
summary: "A neural network that reads comic book covers: 112,000 covers scraped from the Grand Comics Database, a multi-label character classifier, and a second network that strips the logos and barcodes the first one was secretly reading."
category: machine-learning
tags: [comics, fast-ai]
disclosure: [prose]
mark: ai-assisted
---

ComicsNet was built in 2020, a couple of years before diffusion models made
"a neural network and some pictures" an ordinary sentence. It is three pieces
of work, each written up as an essay at the time.

**The scraper.** 112,000 comic book covers and their metadata, collected from
the Grand Comics Database with a deliberately scrappy tool: JSONL over JSON,
an append-only log, and an argument for why data-collection code does not
deserve to be a proper package.
[Web Scraping by a Data Scientist](/web-scraping-by-a-data-scientist/).

**The classifier.** A multi-label network, trained with fast.ai, that says
which characters are drawn on a cover. It looked accurate. It was reading the
logos and the barcodes.
[Comic Book Character Classification](/classification-of-characters-on-comic-book-covers/).

**The restoration.** A second network that strips the logos, titles and
barcodes off a cover and leaves the drawing, so the first network has to look
at the art.
[Restoration of Original Drawings from Comic Book Covers](/restoration-of-original-drawings-from-comic-book-covers/).

Why do it at all is its own essay: [ComicsNet](/comicsnet/), on the fast.ai
course, the Oxford pets benchmark, and machine creativity as a reason to build
something.
