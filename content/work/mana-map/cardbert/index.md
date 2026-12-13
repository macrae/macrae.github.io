---
title: CardBERT
slug: cardbert
date: 2026-12-12
status: staged
order: 1
summary: "What the map is drawn from, how it is trained, and what it is good at."
disclosure: [prose]
mark: ai-assisted
---

The first CardBERT I shipped had never been trained. It ran 40 epochs, its loss fell, and
every check passed. The 128 numbers it produced for each card were a random projection of
an untrained state, and they scored like one: 0.093 recall@10, with 5.53 of 128 dimensions
in use. Nothing in the loss touched the one vector I was shipping, so nothing ever taught
it anything. Section 3 has the fix.

CardBERT is the model behind the map. It turns a card into a list of 128 numbers, so that
the distance between two lists can stand in for how alike two cards are. It is BERT, the
masked-language model, with a card's fields where the words would be. On the map it
replaced a small net trained on my own regexes, and it got there by winning one question
and losing another. The numbers on this page say which.

<table>
<tbody>
<tr><th scope="row">Input</th><td>73 typed fields and 6 text slots per card</td></tr>
<tr><th scope="row">Model</th><td>A 3-layer transformer, 1.37M parameters</td></tr>
<tr><th scope="row">Trained to</th><td>Fill in hidden groups of fields, and agree with itself across two maskings</td></tr>
<tr><th scope="row">Output</th><td>128 numbers per card, 34,964 cards</td></tr>
<tr><th scope="row">Beats the old model at</th><td>Tribe, theme, anything with deck averages</td></tr>
<tr><th scope="row">Loses to it at</th><td>"What else does this job?"</td></tr>
</tbody>
</table>

## 1 · A card is a row in a table

An earlier attempt of mine, a variational autoencoder, treated a card as a sentence. It
wrote every card out as one string, pushed the string through a sentence encoder and
reconstructed it behind a bottleneck.

Here is what it read for one card, Gishath, Sun's Avatar, whole and then with its type line hidden (one line each in the original, broken here to fit):

```
[TYPE] Legendary Creature — Dinosaur Avatar
[COST] {5}{R}{G}{W}
[PT] 7/6
[TEXT] Vigilance, trample, haste [LINE] Whenever Gishath deals combat
       damage to a player, reveal that many cards…

[TYPE] [MASK]
[COST] {5}{R}{G}{W}
[PT] 7/6
[TEXT] Vigilance, trample, haste [LINE] Whenever Gishath deals combat
       damage to a player, reveal that many cards…
```

<figure class="sm-diagram">
<svg viewBox="0 0 520 226" role="img" aria-label="The autoencoder: the card as one string with a block masked, through a frozen sentence encoder, squeezed to 128 numbers, from which a decoder guesses the hidden block's words.">
<rect class="sm-d-box" x="0.5" y="0.5" width="519" height="40" rx="3"/>
<text x="260" y="25" font-size="13" text-anchor="middle">the card as one string, one block replaced by [MASK]</text>
<line class="sm-d-line" x1="260" y1="41" x2="260" y2="55"/><polygon class="sm-d-tip" points="256,54 264,54 260,60"/>
<rect class="sm-d-box" x="0.5" y="62" width="519" height="40" rx="3"/>
<text x="260" y="86" font-size="13" text-anchor="middle">frozen sentence encoder (MiniLM): 384 numbers</text>
<line class="sm-d-line" x1="260" y1="102" x2="260" y2="117"/><polygon class="sm-d-tip" points="256,116 264,116 260,122"/>
<rect class="sm-d-hot" x="160" y="124" width="200" height="40" rx="3"/>
<text class="sm-d-on-hot" x="260" y="148" font-size="13" text-anchor="middle" font-weight="600">128 numbers</text>
<line class="sm-d-line" x1="260" y1="164" x2="260" y2="179"/><polygon class="sm-d-tip" points="256,178 264,178 260,184"/>
<rect class="sm-d-box" x="0.5" y="186" width="519" height="39.5" rx="3"/>
<text x="260" y="210" font-size="13" text-anchor="middle">guess the hidden block’s words, as an unordered set</text>
</svg>
<figcaption>The autoencoder. The encoder was frozen; only the layers after it were trained.</figcaption>
</figure>

Its own control beat it: a random 128-dimension projection of the frozen encoder did better
on theme (0.444 against 0.387), and PCA did better on everything.

<div class="sm-beside sm-beside-wide">
<figure>
<a href="autoencoder-light.webp"><picture>
<source media="(prefers-color-scheme: dark)" srcset="autoencoder-dark.webp">
<img alt="A scatter plot of 12,000 cards in the autoencoder's space, coloured by colour identity. A few large blobs, with the colours mixed through each." height="712" loading="lazy" src="autoencoder-light.webp" width="690">
</picture></a>
</figure>
<table>
<tbody>
<tr><th scope="row">Effective dimensions</th><td>5.71 of 128</td></tr>
<tr><th scope="row">recall@10</th><td>0.167</td></tr>
<tr><th scope="row">Neighbour spread</th><td>0.0454</td></tr>
<tr><th scope="row">Centroid headroom</th><td>0.092</td></tr>
<tr><th scope="row">Hard-negative separation</th><td>0.0064</td></tr>
</tbody>
</table>
</div>

Its map is a few large blobs, with the colours mixed through each. Section 5 says what each
number measures.

*[Sean: this 0.167 is higher than CardBERT's own 0.125 in section 6 and the 0.093 in the
opening, so the model that lost reads as the one that won. If it is a different eval or a
different date, say so in the row, or drop the row.]*

A card is not a sentence. In a string, mana value never exists as a number and colour
identity never exists as a set. A card is a row in a table, and a few of the columns happen
to hold text. So CardBERT reads it that way.

Here is the same card as CardBERT gets it. The text goes into slots by kind of ability:

<div class="sm-beside">
<figure class="sm-playing-card">
<img alt="The card Gishath, Sun's Avatar: a legendary Dinosaur Avatar creature costing five generic, one red, one green and one white mana, with vigilance, trample and haste, power 7 and toughness 6." height="680" loading="lazy" src="gishath.webp" width="488">
<figcaption>Gishath, Sun's Avatar. Illustrated by Zack Stella. ©Wizards of the Coast. Image from Scryfall.</figcaption>
</figure>
<table>
<thead><tr><th>Text slot</th><th>What goes in</th></tr></thead>
<tbody>
<tr><td>name</td><td>Gishath, Sun's Avatar</td></tr>
<tr><td>spell</td><td><span class="sm-absent">absent</span></td></tr>
<tr><td>activated</td><td><span class="sm-absent">absent</span></td></tr>
<tr><td>triggered</td><td>Whenever ~ deals combat damage to a player, reveal that many cards from the top of your library. Put any number of Dinosaur creature cards from among them onto the battlefield and the rest on the bottom of your library in a random order.</td></tr>
<tr><td>keyword</td><td>Vigilance, trample, haste</td></tr>
<tr><td>static</td><td><span class="sm-absent">absent</span></td></tr>
</tbody>
</table>
</div>

Everything else on the card is a typed field. Three cards, and 14 of their 73 fields:

<div class="sm-table-scroll">
<table>
<thead><tr><th>Field</th><th>Blood Artist</th><th>Gishath, Sun's Avatar</th><th>Command Tower</th></tr></thead>
<tbody>
<tr><td><code>cmc</code></td><td>2</td><td>8</td><td>0</td></tr>
<tr><td><code>power</code></td><td>0</td><td>7</td><td><span class="sm-absent">absent</span></td></tr>
<tr><td><code>toughness</code></td><td>1</td><td>6</td><td><span class="sm-absent">absent</span></td></tr>
<tr><td><code>loyalty</code></td><td><span class="sm-absent">absent</span></td><td><span class="sm-absent">absent</span></td><td><span class="sm-absent">absent</span></td></tr>
<tr><td><code>color_identity</code></td><td>B</td><td>G, R, W</td><td><span class="sm-absent">absent</span></td></tr>
<tr><td><code>generic_pips</code></td><td>1</td><td>5</td><td><span class="sm-absent">absent</span></td></tr>
<tr><td><code>pips_B</code></td><td>1</td><td>0</td><td><span class="sm-absent">absent</span></td></tr>
<tr><td><code>pips_G</code></td><td>0</td><td>1</td><td><span class="sm-absent">absent</span></td></tr>
<tr><td><code>subtypes</code></td><td>Vampire</td><td>Dinosaur, Avatar</td><td><span class="sm-absent">absent</span></td></tr>
<tr><td><code>is_legendary</code></td><td>no</td><td>yes</td><td>no</td></tr>
<tr><td><code>kw_trample</code></td><td>no</td><td>yes</td><td>no</td></tr>
<tr><td><code>produces_W</code></td><td>no</td><td>no</td><td>yes</td></tr>
<tr><td><code>rarity</code></td><td>uncommon</td><td>mythic</td><td>common</td></tr>
<tr><td><code>edhrec_rank</code></td><td>141</td><td>2,446</td><td>2</td></tr>
</tbody>
</table>
</div>

Blood Artist's power is 0. Command Tower's is absent.

*[Sean: Command Tower's `color_identity` comes out absent, where the card's colour identity
is really the empty set. That is the same absent-versus-zero line this section draws, so
check the field code or change the row. Your build agent left a note on this.]*

**73 typed fields.** Mana value, a pip count for each colour, power, toughness, loyalty,
rarity, a yes/no flag for each card type and each evergreen keyword, the set of subtypes,
what the card taps for, and more. Each field is one of four kinds: a number, a yes/no, a
category, or a set. Laid end to end they are 623 columns.

**Three states per field.** Present, absent or masked. Absent is not zero. A land has no
power, and that is a different fact from a creature with 0 power. This earned its keep on a
case I did not predict: Scryfall omits `produced_mana` for the 32,190 cards that make no
mana, where I expected an empty list. A field that read a missing key as "no" would have
reported the whole corpus as making no mana, plausibly and silently. Command Tower went
from 5 populated fields to 38 once the production fields existed.

*[Sean: still open from the last pass. If Scryfall omits the key only for cards
that make no mana, reading a missing key as "no" gives the right answer for those cards.
Was the key missing from your card table for every card? If so, say that, because that is
what makes "the whole corpus" true.]*

**6 text slots.** The card's name, and its rules text sorted into five classes: spell text,
activated abilities, triggered abilities, keywords and static abilities. Each line of rules
text goes through a frozen sentence encoder (MiniLM, never trained here), and the lines in
a class are averaged into one 384-number vector. A card can carry 17 static abilities, so
"line 3" is not a stable slot. "This card's triggered abilities" is.

Two details in the text slots matter more than they look:

- **The line break is the ability boundary.** My card table had flattened it away, so read
  from there, every card had exactly one ability. The slots are built from the raw Scryfall
  file, where the corpus averages 1.90 lines per card.
- **The name comes out of the rules text.** 12.6% of cards say their own name in their own
  abilities ("Whenever Gishath deals combat damage…"), so the name slot and an ability slot
  shared a literal string. Hiding one hid nothing.

The text encoder stays frozen because there is not enough text to do better. The whole
corpus is about 1.4 million tokens. What 35,000 examples can support is learning how a
card's parts relate, so that is what gets learned.

## 2 · BERT, where the tokens are fields

| BERT | CardBERT |
|---|---|
| A word token | One field: `cmc`, `kw_flying`, `produces_U` |
| A shared vocabulary | One input projection per field, because a number is 4 columns wide and the subtype set is over 250 |
| Position embedding (order) | Field embedding (identity). A card has no reading order |
| One softmax over 30,000 words | One output head per field, typed to what the field holds |
| `[CLS]`, for classification | `[CLS]` is the product: the card's 128 numbers |

A card becomes 80 positions: `[CLS]`, 73 fields and 6 text slots. Each is projected to a
width of 128, summed with an embedding that says which field it is, and passed through 3
transformer layers with 4 attention heads each. Attention is bidirectional, so every field
can read every other field. A final linear layer turns the `[CLS]` position into the
128-number embedding, which is normalised to unit length.

<figure class="sm-diagram">
<svg viewBox="0 0 520 236" role="img" aria-label="A card becomes 80 positions: [CLS], 73 typed fields and 6 text slots. All pass through 3 transformer layers. The [CLS] position comes out as the card's 128 numbers; the other positions feed prediction heads used only in training.">
<rect class="sm-d-hot" x="0.5" y="8" width="56" height="32" rx="3"/>
<text class="sm-d-on-hot" x="28.5" y="29" font-size="13" text-anchor="middle" font-weight="600">[CLS]</text>
<rect class="sm-d-box" x="64" y="8" width="320" height="32" rx="3"/>
<text x="224" y="29" font-size="13" text-anchor="middle">73 typed fields</text>
<rect class="sm-d-box" x="392" y="8" width="127.5" height="32" rx="3"/>
<text x="456" y="29" font-size="13" text-anchor="middle">6 text slots</text>
<line class="sm-d-line" x1="28.5" y1="40" x2="28.5" y2="65"/><polygon class="sm-d-tip" points="24.5,64 32.5,64 28.5,70"/>
<line class="sm-d-line" x1="224" y1="40" x2="224" y2="65"/><polygon class="sm-d-tip" points="220,64 228,64 224,70"/>
<line class="sm-d-line" x1="456" y1="40" x2="456" y2="65"/><polygon class="sm-d-tip" points="452,64 460,64 456,70"/>
<rect class="sm-d-box" x="0.5" y="72" width="519" height="56" rx="3"/>
<text x="260" y="96" font-size="13" text-anchor="middle" font-weight="600">3 transformer layers, 4 attention heads each</text>
<text class="sm-d-soft" x="260" y="115" font-size="12" text-anchor="middle">every position reads every other</text>
<line class="sm-d-line" x1="28.5" y1="128" x2="28.5" y2="153"/><polygon class="sm-d-tip" points="24.5,152 32.5,152 28.5,158"/>
<line class="sm-d-line" x1="224" y1="128" x2="224" y2="153"/><polygon class="sm-d-tip" points="220,152 228,152 224,158"/>
<line class="sm-d-line" x1="456" y1="128" x2="456" y2="153"/><polygon class="sm-d-tip" points="452,152 460,152 456,158"/>
<rect class="sm-d-hot" x="0.5" y="160" width="150" height="56" rx="3"/>
<text class="sm-d-on-hot" x="75.5" y="184" font-size="13" text-anchor="middle" font-weight="600">128 numbers</text>
<text class="sm-d-on-hot" x="75.5" y="203" font-size="12" text-anchor="middle">the embedding</text>
<rect class="sm-d-hidden" x="164" y="160" width="355.5" height="56" rx="3"/>
<text x="342" y="184" font-size="13" text-anchor="middle">one prediction head per field and slot</text>
<text class="sm-d-soft" x="342" y="203" font-size="12" text-anchor="middle">used in training only</text>
</svg>
<figcaption>CardBERT. The prediction heads are used in training only.</figcaption>
</figure>

It is a small model on purpose. It has 1.37M parameters and about two field observations
per parameter, so overfitting is the expected failure, and the held-out loss is what I
watch. The autoencoder had 0.94M and nothing to learn.

## 3 · What it is trained to do

### Fill in the blanks, in groups

BERT hides 15% of the words and predicts them. That does not transfer, and an audit said
why before I trained anything. I fitted a simple linear probe to predict each field from
all the others. 19 of the 73 fields are solved by it. Mana value is the pips added up
(R² 0.96). Colour identity is the coloured pips (0.956). Hiding one of those is arithmetic,
not a task.

So masking hides correlated groups, one or two per card per pass:

| Group hidden | What the model still has |
|---|---|
| Mana (cost, every pip, colour identity) | The text, the types, the body |
| Body (power, toughness, loyalty) | The text, the cost |
| Types (card types, subtypes, layout) | The text, the cost, the body |
| Keywords | The rest of the text |
| Production (what it taps for) | The text |
| Playability (rarity, popularity rank) | Everything else |
| Any one text slot | Every other slot and every field |

99% of keywords appear word for word in the rules text, so hiding the keyword flags also
hides the keyword text. Otherwise the answer is sitting in a slot the model can still read.

The loss is scored only where a field was hidden, and each kind of field gets its own:
Huber for numbers, cross-entropy for yes/no flags, categories and sets. The fields the
probe already solves keep a small weight, so they still fail loudly if the model forgets
how to add.

### The text slots are contrastive, never a regression

A hidden text slot's target is a 384-number vector. Ask the model to get close to it and
there is a cheap way to win: predict the average of every vector in the corpus. The loss
falls smoothly, every prediction is the same, and nothing has been learned. That is the
failure the autoencoder kept producing under other names.

So the text head is scored against the true text and every other card's text in the batch
(InfoNCE, temperature 0.07). The average now scores no better than a guess, because it is
equally close to all of them. Being right means being closer to this card's text than to
the other 255.

### The bug, and the fix

Everything above trains the positions the fields sit in. Nothing above reads `[CLS]`. I
found that out by checking the gradient on the layer that produces the embedding after a
full backward pass. It was `None`.

This is a known result that I reached the slow way. A raw `[CLS]` is a poor embedding,
which is why Sentence-BERT exists. BERT survives it because it is fine-tuned on something
downstream. Here the embedding is the product, so it has to be trained on purpose.

The fix uses what was already there. Mask the same card twice, independently, and the model
sees two different subsets of one object. Those are two views. A second loss (NT-Xent,
temperature 0.2, weight 1.0) asks the two `[CLS]` vectors of one card to agree, and to
differ from every other card in the batch. A card is the same card whether or not you can
see its mana cost.

<figure class="sm-diagram">
<svg viewBox="0 0 520 290" role="img" aria-label="The same card masked two ways. In view 1 the mana group is hidden; in view 2 the triggered text is hidden. Each view produces its own 128 numbers, and the two are asked to agree.">
<text x="0.5" y="14" font-size="13" text-anchor="start" font-weight="600">View 1: mana hidden</text>
<rect class="sm-d-hidden" x="0.5" y="24" width="249" height="22" rx="3"/>
<text class="sm-d-soft" x="8.5" y="39.5" font-size="12" text-anchor="start">Mana</text>
<text class="sm-d-soft" x="241.5" y="39.5" font-size="12" text-anchor="end">hidden</text>
<rect class="sm-d-box" x="0.5" y="50" width="249" height="22" rx="3"/>
<text class="sm-d-soft" x="8.5" y="65.5" font-size="12" text-anchor="start">Body</text>
<text x="241.5" y="65.5" font-size="12" text-anchor="end">7/6</text>
<rect class="sm-d-box" x="0.5" y="76" width="249" height="22" rx="3"/>
<text class="sm-d-soft" x="8.5" y="91.5" font-size="12" text-anchor="start">Types</text>
<text x="241.5" y="91.5" font-size="12" text-anchor="end">Legendary Dinosaur Avatar</text>
<rect class="sm-d-box" x="0.5" y="102" width="249" height="22" rx="3"/>
<text class="sm-d-soft" x="8.5" y="117.5" font-size="12" text-anchor="start">Keywords</text>
<text x="241.5" y="117.5" font-size="12" text-anchor="end">vigilance, trample, haste</text>
<rect class="sm-d-box" x="0.5" y="128" width="249" height="22" rx="3"/>
<text class="sm-d-soft" x="8.5" y="143.5" font-size="12" text-anchor="start">Production</text>
<text x="241.5" y="143.5" font-size="12" text-anchor="end">makes no mana</text>
<rect class="sm-d-box" x="0.5" y="154" width="249" height="22" rx="3"/>
<text class="sm-d-soft" x="8.5" y="169.5" font-size="12" text-anchor="start">Playability</text>
<text x="241.5" y="169.5" font-size="12" text-anchor="end">mythic, rank 2,446</text>
<rect class="sm-d-box" x="0.5" y="180" width="249" height="22" rx="3"/>
<text class="sm-d-soft" x="8.5" y="195.5" font-size="12" text-anchor="start">Triggered text</text>
<text x="241.5" y="195.5" font-size="12" text-anchor="end">“Whenever ~ deals…”</text>
<line class="sm-d-line" x1="125.0" y1="204" x2="125.0" y2="223"/><polygon class="sm-d-tip" points="121.0,222 129.0,222 125.0,228"/>
<rect class="sm-d-hot" x="0.5" y="230" width="249" height="30" rx="3"/>
<text class="sm-d-on-hot" x="125.0" y="250" font-size="13" text-anchor="middle" font-weight="600">[CLS]: 128 numbers</text>
<text x="270.5" y="14" font-size="13" text-anchor="start" font-weight="600">View 2: triggered text hidden</text>
<rect class="sm-d-box" x="270.5" y="24" width="249" height="22" rx="3"/>
<text class="sm-d-soft" x="278.5" y="39.5" font-size="12" text-anchor="start">Mana</text>
<text x="511.5" y="39.5" font-size="12" text-anchor="end">{5}{R}{G}{W}</text>
<rect class="sm-d-box" x="270.5" y="50" width="249" height="22" rx="3"/>
<text class="sm-d-soft" x="278.5" y="65.5" font-size="12" text-anchor="start">Body</text>
<text x="511.5" y="65.5" font-size="12" text-anchor="end">7/6</text>
<rect class="sm-d-box" x="270.5" y="76" width="249" height="22" rx="3"/>
<text class="sm-d-soft" x="278.5" y="91.5" font-size="12" text-anchor="start">Types</text>
<text x="511.5" y="91.5" font-size="12" text-anchor="end">Legendary Dinosaur Avatar</text>
<rect class="sm-d-box" x="270.5" y="102" width="249" height="22" rx="3"/>
<text class="sm-d-soft" x="278.5" y="117.5" font-size="12" text-anchor="start">Keywords</text>
<text x="511.5" y="117.5" font-size="12" text-anchor="end">vigilance, trample, haste</text>
<rect class="sm-d-box" x="270.5" y="128" width="249" height="22" rx="3"/>
<text class="sm-d-soft" x="278.5" y="143.5" font-size="12" text-anchor="start">Production</text>
<text x="511.5" y="143.5" font-size="12" text-anchor="end">makes no mana</text>
<rect class="sm-d-box" x="270.5" y="154" width="249" height="22" rx="3"/>
<text class="sm-d-soft" x="278.5" y="169.5" font-size="12" text-anchor="start">Playability</text>
<text x="511.5" y="169.5" font-size="12" text-anchor="end">mythic, rank 2,446</text>
<rect class="sm-d-hidden" x="270.5" y="180" width="249" height="22" rx="3"/>
<text class="sm-d-soft" x="278.5" y="195.5" font-size="12" text-anchor="start">Triggered text</text>
<text class="sm-d-soft" x="511.5" y="195.5" font-size="12" text-anchor="end">hidden</text>
<line class="sm-d-line" x1="395.0" y1="204" x2="395.0" y2="223"/><polygon class="sm-d-tip" points="391.0,222 399.0,222 395.0,228"/>
<rect class="sm-d-hot" x="270.5" y="230" width="249" height="30" rx="3"/>
<text class="sm-d-on-hot" x="395.0" y="250" font-size="13" text-anchor="middle" font-weight="600">[CLS]: 128 numbers</text>
<path class="sm-d-line" d="M125 260 V272 H395 V260"/>
<text x="260" y="287" font-size="12" text-anchor="middle">same card, so these two are asked to agree</text>
</svg>
<figcaption>Two maskings of one card: the six field groups and one of its text slots.</figcaption>
</figure>

## 4 · The training run

- 34,964 cards, 15% held out. The split hashes the rules text, because 2,705 cards share an
  exact rules text with another card. A row split puts the same text on both sides and
  every held-out number comes back inflated.
- Batch 256, AdamW, learning rate 3e-4, 40 epochs. Held-out loss fell from 28.35 to 19.49
  and was still improving when the cap stopped it. A longer run is an open experiment.
- By the end, two maskings of a held-out card find each other 95.4% of the time. The
  nearest vector across views is the card's own.
- Shown a card with its triggered abilities hidden, the model picks the right text out of
  the batch 28% of the time. Chance is 1 in 256.
- The model, the embeddings and the history are written together on every improving epoch.
  An earlier run killed at epoch 19 left three files in three different states with nothing
  on disk saying so.

## 5 · How to read the numbers

Every figure below carries its definition, because a number a reader has to look up gets
guessed at, and the guesses go one way.

**recall@10.** Of a hand-authored set of cards that should be neighbours, how many turn up
in the nearest 10. The retrieval question.

**candidate pool (100 / 500).** Recall measured against a realistic number of competitors
rather than all 34,964. Nothing on the map ranks against the whole corpus. Function recall
uses 28 hand-authored groups ("these all do the same job"). Theme recall uses 55 groups
built from tribes that real decks play together.

**effective dimensions.** How many of a space's dimensions carry real variance. Low means
the space has collapsed into a narrow cone, where ranking is float noise. Pure noise scores
high, so this detects collapse and never proves quality.

**neighbour spread.** How far apart a card's top 50 neighbours actually are. Near zero
means the ordering is rounding error.

**centroid headroom.** Average a random 20 cards into one vector, do it again, and measure
how distinguishable the two averages are. This is the deck question. A space where every
deck averages to nearly the same vector has nothing left to rank on.

**hard-negative separation.** Hand-picked pairs that should not look alike, such as the
fastland/slowland cycle, where one word inverts which stage of the game the card is good
in. Higher is better.

Every comparison carries the interval on the difference. Two overlapping error bars imply
nothing at all. Where a gap below is called real, its 95% interval excludes zero.

## 6 · What the measurements say

"function" is the model CardBERT replaced on the map: a small net trained with contrastive
pairs mined from my own role and mechanical-tag regexes. "text" is frozen MiniLM, the bar
any trained space has to clear.

### Against the space it replaced

CardBERT's recall minus function's, held-out split, measured 10 October 2026 after the last
retrain.

| candidates | function, 28 groups | theme, 55 groups |
|---|---|---|
| 100 | −0.158 | +0.083 |
| 500 | −0.271 | +0.171 |

CardBERT loses function at both pool sizes and wins theme at both, and each of those gaps
has an interval that excludes zero. Against the whole corpus the gaps shrink to −0.107 and
+0.006. There its recall@10 is 0.125, and a card that should be a neighbour sits at a
median rank of 278 out of 34,964.

That is the split I expected once I had said it out loud. The function space was trained on
roles and tags, so function is what it knows, and "Vampire" is neither a role nor a tag.
CardBERT reads types, subtypes, keywords and ability text, so tribe is legible to it.

### The same cards, two ways

<figure>
<a href="spaces-light.webp"><picture>
<source media="(prefers-color-scheme: dark)" srcset="spaces-dark.webp">
<img alt="Two scatter plots of the same 12,000 cards, coloured by colour identity. In the function space the colours are mixed through every cluster. In CardBERT each cluster splits into a wedge per colour." height="672" loading="lazy" src="spaces-light.webp" width="1416">
</picture></a>
<figcaption>12,000 of the cards in each space, flattened to two dimensions with the same PaCMAP settings and seed, and coloured by colour identity. The September model.</figcaption>
</figure>

Colour identity is a field, and CardBERT reads fields, so each of its clusters splits into
a wedge per colour. The function space reads only rules text and mixes them. Of a card's 10 nearest neighbours on each map, 25% share its
exact colour identity in function and 54% in CardBERT.

The flattening is itself a model. The same settings make the two panels comparable; they
do not make either one true.

### The shape of the space

Measured on the September model. These have not been re-run since the retrain.

*[Sean: still the blocker. Re-run the eval on the current model and replace this table, and
the commander-search one below it, before publishing.]*

| space | eff. dims | spread | centroid headroom | hard-neg sep |
|---|---|---|---|---|
| function | 27.31 | 0.0323 | 0.019 | 0.0133 |
| text (frozen MiniLM) | 51.39 of 384 | 0.1341 | 0.075 | 0.0197 |
| cardbert | 16.72 | 0.1347 | 0.976 | 0.0377 |

CardBERT uses fewer dimensions than function and spreads its neighbours four times wider.
It keeps deck averages 50× more distinguishable, and it separates the pairs that only sound
alike 2.8× better.

### Commander search

Rank 79 candidate commanders against a deck's average. Also the September model.

| space | top-1 | top-5 | top-20 |
|---|---|---|---|
| function | 0.410 | 0.811 | 0.967 |
| cardbert | 0.458 | 0.908 | 1.000 |
| text | 0.584 | 0.962 | 0.996 |

CardBERT is the better of the two trained spaces and the only one with a perfect top-20.
Frozen text still wins top-1 and top-5.

## 7 · Where it is used

The map has drawn from CardBERT since 10 October 2026. That was my call. One map, one
meaning of "similar", no picker. I made the switch knowing the trade above: it loses
function and wins theme, and a map people explore is a theme question more often than a
substitution question.

*[Sean: that last clause is the only place the page says why you chose it. Is it your
reason? If not, replace it with yours.]*

The tools I use to build and tune my own decks still read the function space. When the
question is "what else does this job in this slot", the measurement says to ask the model
that was built for it.

## 8 · What is still open

**Why it loses function.** My working guess is the second loss. It makes every other card
in the batch a negative, so two cards that ramp the same way are pushed apart. I tested
whether the weight on that loss was the lever. It is not: a 4× change moved view agreement
from 0.953 to 0.922 and left imputation untouched. The next experiment is VICReg, which has
no negatives at all. It is built and tested and has not produced a result yet.

## Fan content

Mana Map is unofficial Fan Content permitted under the Fan Content Policy. Not
approved/endorsed by Wizards. Portions of the materials used are property of Wizards of
the Coast. ©Wizards of the Coast LLC.
