---
title: ComicsNet
slug: comics-classifier
date: 2020-05-01
status: published
subtitle: "Teaching a neural network to read comic book covers, in 2020"
summary: "A neural network that reads comic book covers: 112,000 covers scraped from the Grand Comics Database, a multi-label character classifier, and a second network that removes the barcodes the first one was secretly reading."
category: machine-learning
tags: [comics, fast-ai]
disclosure: [prose]
mark: ai-assisted
trail: ComicsNet
hero: hero.jpg
---

I built ComicsNet in 2020, while I was working at Change Healthcare, about two
and a half years before ChatGPT, and a couple of years before diffusion models
made "a neural network and some pictures" an ordinary sentence. It is three pieces
of work and the reason for them, each written up at the time and collected
here as four chapters.

**The scraper.** 112,000 comic book covers and their metadata, collected from
the Grand Comics Database with a deliberately scrappy tool: JSONL over JSON,
an append-only log, and an argument for why data-collection code does not
deserve to be a proper package.
[Web Scraping by a Data Scientist](/projects/comics-classifier/scraping/).

**The classifier.** A multi-label network, trained with fast.ai, that says
which characters are drawn on a cover. It looked accurate. It was reading the
logos and the barcodes.
[Comic Book Character Classification](/projects/comics-classifier/classification/).

**The restoration.** A second network that removes the barcode from a cover
and restores the drawing underneath. Logos and titles are still there; taking
them off, and retraining the classifier on the result, was the next step and
was not done.
[Restoration of Original Drawings from Comic Book Covers](/projects/comics-classifier/restoration/).

Why do it at all is the first chapter: [ComicsNet](/projects/comics-classifier/motivation/), on the fast.ai
course, the Oxford pets benchmark, and machine creativity as a reason to build
something.
