---
title: Mana Map
slug: mana-map
date: 2026-09-22
updated: 2026-12-12
status: published
subtitle: "A map of every Magic card, for building Commander decks"
summary: "About 35,000 Magic: The Gathering cards on one map, placed by what they do."
category: machine-learning
tags: [latent-space]
trail: Mana Map
card_previews: true
disclosure: [prose]
mark: ai-assisted
hero: hero.jpg
---

<a href="https://seanmacrae.com/manamap/?card=Harmonize" data-card="cards/harmonize.webp" data-type="Sorcery">Harmonize</a> is a green card. Look it up on the map and its closest neighbour is <a href="https://seanmacrae.com/manamap/?card=Concentrate" data-card="cards/concentrate.webp" data-type="Sorcery">Concentrate</a>,
which is blue, and nearly everything else nearby is blue too. Both cards say the same three
words: draw three cards. So that's where the map put them.

I built <a href="https://seanmacrae.com/manamap/">Mana Map</a> to find things like that. Each star is a card, and the brighter the star,
the more the card gets played.

It's the tool I wanted for my own Commander decks. When I'm brewing I keep asking the same
questions: what else does what this card does, is there a better version, and what does it
play well with. I'd like my pod to bookmark it too.

## What you can do there

You arrive looking at the whole sky: fifteen regions with names like Killing Fields
(removal) and Rot Farms (reanimation and graveyard). The card of the day is a good jump-off
point.

Click a card to stand on it and you get three lists: the cards it reads like, the cards it
plays well with, and the combos it's part of. Click a neighbour to look at it, click again
to travel there, and keep going. Your trail sits at the foot of the page and is forgotten
when you leave.

When the sky is too much, filter by colour, type and cost and only the matching cards stay
lit. Or drill in: pull any set of cards off the sky (a card's neighbours, a filter, a
search, a whole release, your own trail) and see just those, with a line between every two
that belong together. You choose what the lines mean: reads alike, plays with or combos.

Every view has its own address, so a link opens exactly what you saw. It works by touch and
without typing, and it keeps nothing about you.

## How it works

A small neural network reads each card's rules text and turns it into a list of 128
numbers. Cards with similar numbers do similar jobs in a game. A second step flattens those
128 numbers into the two you see as a position on the map.

The network goes by what a card does and ignores what it looks like, which is how a green
card ends up in a blue neighbourhood.

For the record: the input is a frozen text encoder (all-MiniLM-L6-v2), the network on top
is trained in PyTorch, PaCMAP does the flattening and d3 does the drawing.

Each card's three lists come from three different sources. Take Blood Artist, a vampire
that drains a player every time a creature dies:

- **Reads alike** is closeness in the 128 numbers. Blood Artist's list includes Zulaport
  Cutthroat and Cruel Celebrant, which do the same job.
- **Plays with** comes from written rules about which kinds of card help each other. Blood
  Artist rewards a creature dying, so its list is full of cards that sacrifice creatures,
  each tagged with the rule that matched it ("Sac + Death Trigger").
- **Combos** are about 41,600 known combinations collected by the community. Blood Artist
  is in 167 of them. Click one and the map joins its pieces across the sky.

Flattening 128 numbers into two throws information away. The map is a drawing of these
relations, not a measurement. Two cards that sit close are usually alike, but the lists
beside each card are the precise answer.

## How it was made

The idea, the direction and the judgement are mine. Coding agents wrote the code: Claude,
from Anthropic, working in Claude Code. It took a couple of iterations on the network to
get here.

Card text and pictures come from Scryfall, combos from Commander Spellbook, and popularity
from EDHREC. None of them endorses this site.

The source is at [github.com/macrae/mana-map](https://github.com/macrae/mana-map).

## Fan content

Mana Map is unofficial Fan Content permitted under the Fan Content Policy. Not
approved/endorsed by Wizards. Portions of the materials used are property of Wizards of
the Coast. ©Wizards of the Coast LLC.
