---
title: Mana Map
slug: mana-map
date: 2026-09-22
updated: 2026-12-10
status: published
summary: "About 35,000 Magic: The Gathering cards on one map, placed so that cards that do similar things sit near each other."
category: machine-learning
tags: [latent-space]
disclosure: [prose]
mark: ai-assisted
---

Magic: The Gathering has about 35,000 different cards. Mana Map puts all of them on one
map, placed so that cards that do similar things sit near each other. Each star is a card,
and the brighter the star, the more the card is played.

<a class="sm-depart-card" href="https://seanmacrae.com/manamap/" rel="noopener">
<strong>Open the card map &#8599;</strong>
<span>About 35,000 cards, placed so that cards that do similar things sit
near each other.</span>
</a>

## What you can do there

- **Look around.** You arrive on a card of the day. Click any card to stand on it and see
  the cards it reads like, the cards it plays well with, and the combos it is part of.
- **Walk between two cards.** Search for any other card and the map shows the way to it:
  a chain of cards, each one reading like the next.
- **Narrow the sky.** Filter by colour, type and cost, and only the matching cards stay lit.
- **Drill in.** Take any set of cards off the map (a card's neighbours, a filter, a search,
  a whole release) and see it as one figure, with a bond between every two cards that
  belong together. The bonds can mean "reads alike", "plays with" or "combos with".
- **Share a view.** Every view has its own address, so a link opens exactly what you saw.

Nothing is required to understand the map: it works without typing, and it works by touch.
It keeps nothing about you, and asks for nothing.

## How it works

A small neural network reads each card's rules text and turns it into a list of 128
numbers. Cards with similar numbers do similar jobs in a game. A second step flattens those
128 numbers into the two you see as a position on the map.

The network is trained on what a card does, not on what it looks like. Two cards of
different colours that both draw cards end up close together.

The three kinds of link come from three different sources:

- **Reads alike** is closeness in the network's 128 numbers.
- **Plays with** comes from written rules about which kinds of card help each other, such
  as a card that sacrifices creatures and a card that rewards a creature dying.
- **Combos** are about 41,600 known combinations collected by the community.

The map is a drawing of these relations, not a measurement. Two cards that sit close are
usually alike, but the lists beside each card are the precise answer.

## How it was made

The idea, the direction and the judgement are mine. Coding agents wrote the code: Claude,
from Anthropic, working in Claude Code.

Other tools: the text encoder all-MiniLM-L6-v2 (frozen, used as the network's input),
PaCMAP for the flattening to two dimensions, PyTorch for training, and d3 for drawing.

Card text and pictures come from Scryfall, combos from Commander Spellbook, and popularity
from EDHREC. None of them endorses this site.

The source is at [github.com/macrae/mana-map](https://github.com/macrae/mana-map).

## Fan content

Mana Map is unofficial Fan Content permitted under the Fan Content Policy. Not
approved/endorsed by Wizards. Portions of the materials used are property of Wizards of
the Coast. ©Wizards of the Coast LLC.
