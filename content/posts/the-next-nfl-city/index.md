---
title: The Next NFL City
slug: the-next-nfl-city
date: 2026-12-15
status: published
summary: "Thirty-two teams is not much data. Where should the NFL put its next one? A small-data model on public numbers, the traps it walks past on the way, and a pick: Austin."
category: data-science
tags: [evaluation]
disclosure: [summary, prose, code]
mark: ai-assisted
---

I asked a model where the NFL should put its next team, and the most useful
thing it told me was how little it knew. The answer, Austin, came from the
markets themselves. This is how I got there, and every small-data trap I
stepped over (or into) along the way.

## Thirty-two rows

I keep coming back to small data. Most of the modelling advice out there
assumes millions of rows, and most of the questions I actually care about come
with a few dozen. At that size the tricks that work at scale quietly stop
working, and the model doesn't tell you. It just hands back a confident
answer.

So I went looking for a small-data question I'd enjoy chewing on, and landed
on this one: if the NFL added a team, where should it go? Sure, I could have
picked something with more rows. But I learn best when I'm invested in the
answer, and this one had been rattling around in my head for a while.

The NFL has 32 teams. That's the dataset. Thirty-two rows.

The plan is simple enough. Describe each team's metro area with numbers, learn
which numbers go with valuable franchises, then score every metro that doesn't
have a team. Everything is public:

- franchise values, from [Forbes's 2026
  list](https://www.forbes.com/sites/justinteitelbaum/2026/09/09/the-nfls-most-valuable-teams-2026/):
  $8.0 billion (the Bengals) to $17 billion (the Cowboys);
- population, from the Census Bureau's 2025 estimates;
- personal income and GDP for 2025, from the Bureau of Economic Analysis;
- household incomes and college enrollment, from the 2024 American Community
  Survey;
- the MLB, NBA, NHL and MLS teams already in each metro.

Getting the data together was the usual grind (Connecticut redrew its counties
in 2022, which I now know more about than I ever wanted to). The numbers are
in this page's [data folder](data/metros.csv), and the code is in the [site's
tools](https://github.com/macrae/macrae.github.io/tree/main/tools)
(`nfl_data.py`, `nfl_model.py`).

## Does the market even matter?

_With a small dataset, before any modelling, I like to ask myself: how much is
there to find?_

Here, less than you'd think. One number does most of the work: the metro's
personal income, split between its NFL teams (New York and Los Angeles have
two each).

<figure class="sm-diagram sm-chart">
<!-- nfl:value -->
<svg viewBox="0 0 620 340" role="img" aria-label="Each team's Forbes 2026 value against its metro's personal income per NFL team. The fitted line rises gently: twice the income, about 8% more value. The Cowboys sit far above it, and so do the Packers, in by far the smallest market.">
<line class="sm-d-grid" x1="70" y1="265.5" x2="590" y2="265.5"/>
<text class="sm-d-label" x="63" y="269.5" font-size="12" text-anchor="end">$8bn</text>
<line class="sm-d-grid" x1="70" y1="216.4" x2="590" y2="216.4"/>
<text class="sm-d-label" x="63" y="220.4" font-size="12" text-anchor="end">$10bn</text>
<line class="sm-d-grid" x1="70" y1="167.3" x2="590" y2="167.3"/>
<text class="sm-d-label" x="63" y="171.3" font-size="12" text-anchor="end">$12bn</text>
<line class="sm-d-grid" x1="70" y1="118.2" x2="590" y2="118.2"/>
<text class="sm-d-label" x="63" y="122.2" font-size="12" text-anchor="end">$14bn</text>
<line class="sm-d-grid" x1="70" y1="69.1" x2="590" y2="69.1"/>
<text class="sm-d-label" x="63" y="73.1" font-size="12" text-anchor="end">$16bn</text>
<line class="sm-d-grid" x1="70" y1="20" x2="590" y2="20"/>
<text class="sm-d-label" x="63" y="24" font-size="12" text-anchor="end">$18bn</text>
<line class="sm-d-grid" x1="130.6" y1="20" x2="130.6" y2="290"/>
<text class="sm-d-label" x="130.6" y="307" font-size="12" text-anchor="middle">$25bn</text>
<line class="sm-d-grid" x1="212.9" y1="20" x2="212.9" y2="290"/>
<text class="sm-d-label" x="212.9" y="307" font-size="12" text-anchor="middle">$50bn</text>
<line class="sm-d-grid" x1="295.1" y1="20" x2="295.1" y2="290"/>
<text class="sm-d-label" x="295.1" y="307" font-size="12" text-anchor="middle">$100bn</text>
<line class="sm-d-grid" x1="377.4" y1="20" x2="377.4" y2="290"/>
<text class="sm-d-label" x="377.4" y="307" font-size="12" text-anchor="middle">$200bn</text>
<line class="sm-d-grid" x1="459.6" y1="20" x2="459.6" y2="290"/>
<text class="sm-d-label" x="459.6" y="307" font-size="12" text-anchor="middle">$400bn</text>
<line class="sm-d-grid" x1="541.9" y1="20" x2="541.9" y2="290"/>
<text class="sm-d-label" x="541.9" y="307" font-size="12" text-anchor="middle">$800bn</text>
<path class="sm-d-series sm-d-c1" d="M124.3,289.5 L570.1,197.2"/>
<g class="sm-d-obs"><circle cx="525.5" cy="44.5" r="4"/><circle cx="504.3" cy="130.5" r="4"/><circle cx="570.1" cy="167.3" r="4"/><circle cx="498.5" cy="201.6" r="4"/><circle cx="521.9" cy="204.1" r="4"/><circle cx="512.1" cy="206.5" r="4"/><circle cx="570.1" cy="207.8" r="4"/><circle cx="358.6" cy="209" r="4"/><circle cx="495.4" cy="210.2" r="4"/><circle cx="480.3" cy="213.9" r="4"/><circle cx="512.3" cy="221.3" r="4"/><circle cx="542.4" cy="223.7" r="4"/><circle cx="513.2" cy="225" r="4"/><circle cx="473.6" cy="226.2" r="4"/><circle cx="424.2" cy="231.1" r="4"/><circle cx="403" cy="238.5" r="4"/><circle cx="350.9" cy="240.9" r="4"/><circle cx="354.3" cy="245.8" r="4"/><circle cx="368.4" cy="248.3" r="4"/><circle cx="124.3" cy="250.7" r="4"/><circle cx="372.8" cy="253.2" r="4"/><circle cx="504.3" cy="258.1" r="4"/><circle cx="434.3" cy="259.3" r="4"/><circle cx="398.4" cy="260.5" r="4"/><circle cx="265.6" cy="261.8" r="4"/><circle cx="390.2" cy="263" r="4"/><circle cx="359.7" cy="263.5" r="4"/><circle cx="452.9" cy="264" r="4"/><circle cx="327.7" cy="264.2" r="4"/><circle cx="432.5" cy="264.5" r="4"/><circle cx="246.9" cy="265" r="4"/><circle cx="359.1" cy="265.5" r="4"/></g>
<text class="sm-d-label" x="517.5" y="36.5" font-size="12" text-anchor="end">Cowboys</text>
<text class="sm-d-label" x="511.3" y="122.5" font-size="12" text-anchor="start">Rams</text>
<text class="sm-d-label" x="562.1" y="159.3" font-size="12" text-anchor="end">Giants</text>
<text class="sm-d-label" x="528.9" y="196.1" font-size="12" text-anchor="start">49ers</text>
<text class="sm-d-label" x="577.1" y="225.8" font-size="12" text-anchor="start">Jets</text>
<text class="sm-d-label" x="365.6" y="201" font-size="12" text-anchor="start">Raiders</text>
<text class="sm-d-label" x="131.3" y="241.7" font-size="12" text-anchor="start">Packers</text>
<text class="sm-d-label" x="366.1" y="283.5" font-size="12" text-anchor="start">Bengals</text>
<text class="sm-d-label" x="330" y="330" font-size="12" text-anchor="middle">Personal income of the metro, per NFL team (log scale)</text>
</svg>
<figcaption>Richer markets carry more valuable teams, but not by much. Forbes 2026 values; personal income from BEA, 2025.</figcaption>
</figure>

A market with twice the income carries a team worth about 8% more. Market
income explains a third of the spread in values, and about a fifth when each
team is predicted by a model that never saw it.

That's not much, and once you think about how the league works, it makes
sense. The NFL splits most of its money (the national TV deals, the
merchandise) evenly, so a team in Green Bay and a team in New York start from
the same floor. No team is worth less than $8 billion. The market moves you
up from there, slowly.

## Flags on the play

Thirty-two rows is enough to answer the question, and more than enough to
fool yourself. Here are the ways I could have, each one measured on this
data. Think of them as penalties: none of them stops the game, and every one
of them moves you backwards.

### False start: the feature that's too good

Forbes publishes its revenue estimate for every team alongside the value.
Throw it in and the fit jumps from 0.33 to 0.83. Huzzah!

<figure class="sm-diagram sm-chart">
<!-- nfl:leak -->
<svg viewBox="0 0 620 280" role="img" aria-label="Two panels. Franchise value plotted against Forbes's own revenue estimate lines up tightly, R² 0.83, because Forbes values teams largely from revenue. Against the market's income, the honest feature, R² is 0.33.">
<line class="sm-d-grid" x1="60" y1="227.8" x2="300" y2="227.8"/>
<text class="sm-d-label" x="53" y="231.8" font-size="12" text-anchor="end">$8bn</text>
<line class="sm-d-grid" x1="60" y1="155.1" x2="300" y2="155.1"/>
<text class="sm-d-label" x="53" y="159.1" font-size="12" text-anchor="end">$12bn</text>
<line class="sm-d-grid" x1="60" y1="82.4" x2="300" y2="82.4"/>
<text class="sm-d-label" x="53" y="86.4" font-size="12" text-anchor="end">$16bn</text>
<line class="sm-d-grid" x1="78.8" y1="46" x2="78.8" y2="246"/>
<text class="sm-d-label" x="78.8" y="263" font-size="12" text-anchor="middle">$600m</text>
<line class="sm-d-grid" x1="189.4" y1="46" x2="189.4" y2="246"/>
<text class="sm-d-label" x="189.4" y="263" font-size="12" text-anchor="middle">$900m</text>
<line class="sm-d-grid" x1="267.9" y1="46" x2="267.9" y2="246"/>
<text class="sm-d-label" x="267.9" y="263" font-size="12" text-anchor="middle">$1200m</text>
<g class="sm-d-dot-hot"><circle cx="285.1" cy="64.2" r="3.5"/><circle cx="188.8" cy="127.8" r="3.5"/><circle cx="146.5" cy="155.1" r="3.5"/><circle cx="151.8" cy="180.5" r="3.5"/><circle cx="140.4" cy="182.4" r="3.5"/><circle cx="160.7" cy="184.2" r="3.5"/><circle cx="127" cy="185.1" r="3.5"/><circle cx="185.4" cy="186" r="3.5"/><circle cx="125.9" cy="186.9" r="3.5"/><circle cx="159" cy="189.6" r="3.5"/><circle cx="118.5" cy="195.1" r="3.5"/><circle cx="103.2" cy="196.9" r="3.5"/><circle cx="129.3" cy="197.8" r="3.5"/><circle cx="104.4" cy="198.7" r="3.5"/><circle cx="118.9" cy="202.4" r="3.5"/><circle cx="103.6" cy="207.8" r="3.5"/><circle cx="128.5" cy="209.6" r="3.5"/><circle cx="98.1" cy="213.3" r="3.5"/><circle cx="101.9" cy="215.1" r="3.5"/><circle cx="140.8" cy="216.9" r="3.5"/><circle cx="82" cy="218.7" r="3.5"/><circle cx="89.1" cy="222.4" r="3.5"/><circle cx="96.4" cy="223.3" r="3.5"/><circle cx="103.2" cy="224.2" r="3.5"/><circle cx="86.4" cy="225.1" r="3.5"/><circle cx="99" cy="226" r="3.5"/><circle cx="90.4" cy="226.4" r="3.5"/><circle cx="78.8" cy="226.7" r="3.5"/><circle cx="74.7" cy="226.9" r="3.5"/><circle cx="86.4" cy="227.1" r="3.5"/><circle cx="97.3" cy="227.5" r="3.5"/><circle cx="84.7" cy="227.8" r="3.5"/></g>
<text class="sm-d-label" x="60" y="18" font-size="12" text-anchor="start">against Forbes's revenue estimate</text>
<text class="sm-d-label" x="60" y="34" font-size="12" text-anchor="start">R² 0.83</text>
<line class="sm-d-grid" x1="370" y1="227.8" x2="610" y2="227.8"/>
<line class="sm-d-grid" x1="370" y1="155.1" x2="610" y2="155.1"/>
<line class="sm-d-grid" x1="370" y1="82.4" x2="610" y2="82.4"/>
<line class="sm-d-grid" x1="398" y1="46" x2="398" y2="246"/>
<text class="sm-d-label" x="398" y="263" font-size="12" text-anchor="middle">$25bn</text>
<line class="sm-d-grid" x1="473.9" y1="46" x2="473.9" y2="246"/>
<text class="sm-d-label" x="473.9" y="263" font-size="12" text-anchor="middle">$100bn</text>
<line class="sm-d-grid" x1="549.8" y1="46" x2="549.8" y2="246"/>
<text class="sm-d-label" x="549.8" y="263" font-size="12" text-anchor="middle">$400bn</text>
<g class="sm-d-obs"><circle cx="580.2" cy="64.2" r="3.5"/><circle cx="570.4" cy="127.8" r="3.5"/><circle cx="600.8" cy="155.1" r="3.5"/><circle cx="567.7" cy="180.5" r="3.5"/><circle cx="578.6" cy="182.4" r="3.5"/><circle cx="574" cy="184.2" r="3.5"/><circle cx="600.8" cy="185.1" r="3.5"/><circle cx="503.2" cy="186" r="3.5"/><circle cx="566.3" cy="186.9" r="3.5"/><circle cx="559.4" cy="189.6" r="3.5"/><circle cx="574.1" cy="195.1" r="3.5"/><circle cx="588" cy="196.9" r="3.5"/><circle cx="574.6" cy="197.8" r="3.5"/><circle cx="556.3" cy="198.7" r="3.5"/><circle cx="533.5" cy="202.4" r="3.5"/><circle cx="523.7" cy="207.8" r="3.5"/><circle cx="499.6" cy="209.6" r="3.5"/><circle cx="501.2" cy="213.3" r="3.5"/><circle cx="507.7" cy="215.1" r="3.5"/><circle cx="395.1" cy="216.9" r="3.5"/><circle cx="509.7" cy="218.7" r="3.5"/><circle cx="570.4" cy="222.4" r="3.5"/><circle cx="538.1" cy="223.3" r="3.5"/><circle cx="521.6" cy="224.2" r="3.5"/><circle cx="460.3" cy="225.1" r="3.5"/><circle cx="517.8" cy="226" r="3.5"/><circle cx="503.7" cy="226.4" r="3.5"/><circle cx="546.7" cy="226.7" r="3.5"/><circle cx="488.9" cy="226.9" r="3.5"/><circle cx="537.3" cy="227.1" r="3.5"/><circle cx="451.6" cy="227.5" r="3.5"/><circle cx="503.4" cy="227.8" r="3.5"/></g>
<text class="sm-d-label" x="370" y="18" font-size="12" text-anchor="start">against market income</text>
<text class="sm-d-label" x="370" y="34" font-size="12" text-anchor="start">R² 0.33</text>
</svg>
<figcaption>R² is the share of the spread in values a model explains: 1 is all of it, 0 is no better than the average.</figcaption>
</figure>

Not huzzah. Forbes builds its values largely *from* revenue, so revenue
predicts value because it's half the recipe. That's target leakage, and it
also answers the wrong question: a city without a team has no revenue to put
in. **If a feature looks too good, find out how the target was made.**

### Holding: one team moves the line

The Cowboys are worth $17 billion. Their market says $10.3 billion. They are,
after all, the Cowboys.

Fit the line without them and doubling a market's income is worth about 7%,
not 8%. One team out of 32 is a sixth of the slope. With small data, **check
what each point is doing to the answer**, and say so when one of them is
doing a lot.

### Illegal formation: twins

Population and personal income move together: across all 385 US metros, their
logs correlate at 0.98. Put both in a model and it can't tell them apart, so
it splits the credit between them in ways that swing wildly from one sample to
the next. **Pick one.** I picked income, because that's what pays for tickets.

### Offside: choosing features on the test

This is the big one, and the one I'd have walked right into. Give the model
fourteen public descriptions of each market and let it keep whichever fit
best, one at a time:

<figure class="sm-diagram sm-chart">
<!-- nfl:overfit -->
<svg viewBox="0 0 700 320" role="img" aria-label="Share of the variation in franchise value explained, as more market features are chosen. Judged on the 32 teams it was fitted to, it climbs from 0.34 to 0.48. Judged on each team left out in turn, it falls below zero, to -0.23.">
<line class="sm-d-grid" x1="60" y1="242.2" x2="530" y2="242.2"/>
<text class="sm-d-label" x="53" y="246.2" font-size="12" text-anchor="end">−0.2</text>
<line class="sm-d-grid" x1="60" y1="186.7" x2="530" y2="186.7"/>
<text class="sm-d-label" x="53" y="190.7" font-size="12" text-anchor="end">0</text>
<line class="sm-d-grid" x1="60" y1="131.1" x2="530" y2="131.1"/>
<text class="sm-d-label" x="53" y="135.1" font-size="12" text-anchor="end">0.2</text>
<line class="sm-d-grid" x1="60" y1="75.6" x2="530" y2="75.6"/>
<text class="sm-d-label" x="53" y="79.6" font-size="12" text-anchor="end">0.4</text>
<line class="sm-d-grid" x1="60" y1="20" x2="530" y2="20"/>
<text class="sm-d-label" x="53" y="24" font-size="12" text-anchor="end">0.6</text>
<line class="sm-d-grid" x1="60" y1="20" x2="60" y2="270"/>
<text class="sm-d-label" x="60" y="287" font-size="12" text-anchor="middle">1</text>
<line class="sm-d-grid" x1="112.2" y1="20" x2="112.2" y2="270"/>
<text class="sm-d-label" x="112.2" y="287" font-size="12" text-anchor="middle">2</text>
<line class="sm-d-grid" x1="164.4" y1="20" x2="164.4" y2="270"/>
<text class="sm-d-label" x="164.4" y="287" font-size="12" text-anchor="middle">3</text>
<line class="sm-d-grid" x1="216.7" y1="20" x2="216.7" y2="270"/>
<text class="sm-d-label" x="216.7" y="287" font-size="12" text-anchor="middle">4</text>
<line class="sm-d-grid" x1="268.9" y1="20" x2="268.9" y2="270"/>
<text class="sm-d-label" x="268.9" y="287" font-size="12" text-anchor="middle">5</text>
<line class="sm-d-grid" x1="321.1" y1="20" x2="321.1" y2="270"/>
<text class="sm-d-label" x="321.1" y="287" font-size="12" text-anchor="middle">6</text>
<line class="sm-d-grid" x1="373.3" y1="20" x2="373.3" y2="270"/>
<text class="sm-d-label" x="373.3" y="287" font-size="12" text-anchor="middle">7</text>
<line class="sm-d-grid" x1="425.6" y1="20" x2="425.6" y2="270"/>
<text class="sm-d-label" x="425.6" y="287" font-size="12" text-anchor="middle">8</text>
<line class="sm-d-grid" x1="477.8" y1="20" x2="477.8" y2="270"/>
<text class="sm-d-label" x="477.8" y="287" font-size="12" text-anchor="middle">9</text>
<line class="sm-d-grid" x1="530" y1="20" x2="530" y2="270"/>
<text class="sm-d-label" x="530" y="287" font-size="12" text-anchor="middle">10</text>
<line class="sm-d-zero" x1="60" y1="186.7" x2="530" y2="186.7"/>
<path class="sm-d-series sm-d-c3" d="M60,92.1 L112.2,76.4 L164.4,73 L216.7,67.2 L268.9,62 L321.1,57.1 L373.3,55.8 L425.6,54.6 L477.8,53.5 L530,53.4"/>
<path class="sm-d-series sm-d-c1" d="M60,158.3 L112.2,161.1 L164.4,187.6 L216.7,187.9 L268.9,188.1 L321.1,208.9 L373.3,235.6 L425.6,240.3 L477.8,248.2 L530,249.3"/>
<g class="sm-d-c3"><text class="sm-d-key" x="538" y="57.4" font-size="12" text-anchor="start">fit to all 32</text></g>
<g class="sm-d-c1"><text class="sm-d-key" x="538" y="253.3" font-size="12" text-anchor="start">on a team it never saw</text></g>
<text class="sm-d-label" x="295" y="310" font-size="12" text-anchor="middle">Features chosen</text>
<text class="sm-d-label" x="18" y="145" font-size="12" text-anchor="middle">R²</text>
</svg>
<figcaption>In-sample fit against honest fit, as features are added, best first. Honest: leave one team out, choose the features again without it, predict it, repeat for all 32.</figcaption>
</figure>

Judged on the teams it was fitted to, every feature looks like progress: 0.34,
0.40, all the way to 0.48. Judged honestly, the model is no better than the
average by the third feature, and by the tenth it's worse (−0.23). It isn't
learning football. _It's memorizing 32 rows._

**With 32 rows, choose your features before you look, and judge the model on
data it never saw.** Here that means one feature.

### Out of bounds: off the edge of the map

What does that ten-feature model say about cities without a team? Here are
its predictions for every open market, next to the simple model's:

<figure class="sm-diagram sm-chart">
<!-- nfl:extrapolate -->
<svg viewBox="0 0 600 170" role="img" aria-label="Predicted franchise values for 84 open markets. The one-feature model keeps them between $7bn and $9.3bn. The ten-feature model scatters them up to $13.8bn, for Midland, population 193,139.">
<line class="sm-d-grid" x1="140" y1="30" x2="140" y2="140"/>
<text class="sm-d-label" x="140" y="157" font-size="12" text-anchor="middle">$4bn</text>
<line class="sm-d-grid" x1="202.9" y1="30" x2="202.9" y2="140"/>
<text class="sm-d-label" x="202.9" y="157" font-size="12" text-anchor="middle">$6bn</text>
<line class="sm-d-grid" x1="265.7" y1="30" x2="265.7" y2="140"/>
<text class="sm-d-label" x="265.7" y="157" font-size="12" text-anchor="middle">$8bn</text>
<line class="sm-d-grid" x1="328.6" y1="30" x2="328.6" y2="140"/>
<text class="sm-d-label" x="328.6" y="157" font-size="12" text-anchor="middle">$10bn</text>
<line class="sm-d-grid" x1="391.4" y1="30" x2="391.4" y2="140"/>
<text class="sm-d-label" x="391.4" y="157" font-size="12" text-anchor="middle">$12bn</text>
<line class="sm-d-grid" x1="454.3" y1="30" x2="454.3" y2="140"/>
<text class="sm-d-label" x="454.3" y="157" font-size="12" text-anchor="middle">$14bn</text>
<line class="sm-d-grid" x1="517.1" y1="30" x2="517.1" y2="140"/>
<text class="sm-d-label" x="517.1" y="157" font-size="12" text-anchor="middle">$16bn</text>
<line class="sm-d-grid" x1="580" y1="30" x2="580" y2="140"/>
<text class="sm-d-label" x="580" y="157" font-size="12" text-anchor="middle">$18bn</text>
<rect class="sm-d-band sm-d-c3" x="265.7" y="30" width="282.9" height="110"/>
<text class="sm-d-label" x="407.1" y="22" font-size="11" text-anchor="middle">every real team: $8bn to $17bn</text>
<text class="sm-d-label" x="130" y="64" font-size="13" text-anchor="end">one feature</text>
<g class="sm-d-obs"><circle cx="301.2" cy="60" r="3"/><circle cx="308.1" cy="60" r="3"/><circle cx="276.7" cy="60" r="3"/><circle cx="275.8" cy="60" r="3"/><circle cx="296.8" cy="60" r="3"/><circle cx="275.1" cy="60" r="3"/><circle cx="273.6" cy="60" r="3"/><circle cx="294" cy="60" r="3"/><circle cx="292.7" cy="60" r="3"/><circle cx="270.1" cy="60" r="3"/><circle cx="268.9" cy="60" r="3"/><circle cx="268.2" cy="60" r="3"/><circle cx="267.9" cy="60" r="3"/><circle cx="301.9" cy="60" r="3"/><circle cx="288.7" cy="60" r="3"/><circle cx="267.3" cy="60" r="3"/><circle cx="265.4" cy="60" r="3"/><circle cx="264.1" cy="60" r="3"/><circle cx="263.8" cy="60" r="3"/><circle cx="263.5" cy="60" r="3"/><circle cx="263.2" cy="60" r="3"/><circle cx="262.9" cy="60" r="3"/><circle cx="262.3" cy="60" r="3"/><circle cx="282.7" cy="60" r="3"/><circle cx="294.6" cy="60" r="3"/><circle cx="260.7" cy="60" r="3"/><circle cx="259.4" cy="60" r="3"/><circle cx="259.4" cy="60" r="3"/><circle cx="259.4" cy="60" r="3"/><circle cx="259.1" cy="60" r="3"/><circle cx="257.5" cy="60" r="3"/><circle cx="257.5" cy="60" r="3"/><circle cx="257.5" cy="60" r="3"/><circle cx="276.1" cy="60" r="3"/><circle cx="255" cy="60" r="3"/><circle cx="254.7" cy="60" r="3"/><circle cx="254.4" cy="60" r="3"/><circle cx="254.4" cy="60" r="3"/><circle cx="254.1" cy="60" r="3"/><circle cx="254.1" cy="60" r="3"/><circle cx="253.8" cy="60" r="3"/><circle cx="253.5" cy="60" r="3"/><circle cx="252.8" cy="60" r="3"/><circle cx="251.9" cy="60" r="3"/><circle cx="251.9" cy="60" r="3"/><circle cx="251.9" cy="60" r="3"/><circle cx="251.6" cy="60" r="3"/><circle cx="251.3" cy="60" r="3"/><circle cx="270.4" cy="60" r="3"/><circle cx="250.6" cy="60" r="3"/><circle cx="249.4" cy="60" r="3"/><circle cx="280.8" cy="60" r="3"/><circle cx="248.1" cy="60" r="3"/><circle cx="247.8" cy="60" r="3"/><circle cx="247.5" cy="60" r="3"/><circle cx="247.5" cy="60" r="3"/><circle cx="247.2" cy="60" r="3"/><circle cx="245.6" cy="60" r="3"/><circle cx="244.7" cy="60" r="3"/><circle cx="244.7" cy="60" r="3"/><circle cx="274.5" cy="60" r="3"/><circle cx="244" cy="60" r="3"/><circle cx="243.7" cy="60" r="3"/><circle cx="243.7" cy="60" r="3"/><circle cx="241.2" cy="60" r="3"/><circle cx="241.2" cy="60" r="3"/><circle cx="240.3" cy="60" r="3"/><circle cx="240.3" cy="60" r="3"/><circle cx="239.9" cy="60" r="3"/><circle cx="239.6" cy="60" r="3"/><circle cx="238.7" cy="60" r="3"/><circle cx="238.7" cy="60" r="3"/><circle cx="238.7" cy="60" r="3"/><circle cx="238.4" cy="60" r="3"/><circle cx="238.4" cy="60" r="3"/><circle cx="237.7" cy="60" r="3"/><circle cx="237.1" cy="60" r="3"/><circle cx="236.8" cy="60" r="3"/><circle cx="236.5" cy="60" r="3"/><circle cx="236.5" cy="60" r="3"/><circle cx="235.9" cy="60" r="3"/><circle cx="235.9" cy="60" r="3"/><circle cx="235.5" cy="60" r="3"/><circle cx="235.5" cy="60" r="3"/></g>
<text class="sm-d-label" x="130" y="114" font-size="13" text-anchor="end">ten features</text>
<g class="sm-d-obs"><circle cx="268.5" cy="110" r="3"/><circle cx="306.3" cy="110" r="3"/><circle cx="239" cy="110" r="3"/><circle cx="265.1" cy="110" r="3"/><circle cx="261" cy="110" r="3"/><circle cx="272.6" cy="110" r="3"/><circle cx="252.2" cy="110" r="3"/><circle cx="305.6" cy="110" r="3"/><circle cx="316.9" cy="110" r="3"/><circle cx="261.6" cy="110" r="3"/><circle cx="272.3" cy="110" r="3"/><circle cx="279.9" cy="110" r="3"/><circle cx="266.7" cy="110" r="3"/><circle cx="278.3" cy="110" r="3"/><circle cx="283.9" cy="110" r="3"/><circle cx="320.7" cy="110" r="3"/><circle cx="242.5" cy="110" r="3"/><circle cx="347.1" cy="110" r="3"/><circle cx="278" cy="110" r="3"/><circle cx="300" cy="110" r="3"/><circle cx="234.6" cy="110" r="3"/><circle cx="259.7" cy="110" r="3"/><circle cx="283.3" cy="110" r="3"/><circle cx="302.8" cy="110" r="3"/><circle cx="330.1" cy="110" r="3"/><circle cx="267.9" cy="110" r="3"/><circle cx="246.5" cy="110" r="3"/><circle cx="289.6" cy="110" r="3"/><circle cx="252.2" cy="110" r="3"/><circle cx="282.7" cy="110" r="3"/><circle cx="266.7" cy="110" r="3"/><circle cx="319.5" cy="110" r="3"/><circle cx="277.3" cy="110" r="3"/><circle cx="287.7" cy="110" r="3"/><circle cx="255.3" cy="110" r="3"/><circle cx="273.9" cy="110" r="3"/><circle cx="258.5" cy="110" r="3"/><circle cx="251.6" cy="110" r="3"/><circle cx="285.8" cy="110" r="3"/><circle cx="356.9" cy="110" r="3"/><circle cx="246.5" cy="110" r="3"/><circle cx="430.7" cy="110" r="3"/><circle cx="287.7" cy="110" r="3"/><circle cx="268.9" cy="110" r="3"/><circle cx="311.3" cy="110" r="3"/><circle cx="268.2" cy="110" r="3"/><circle cx="247.8" cy="110" r="3"/><circle cx="334.9" cy="110" r="3"/><circle cx="286.5" cy="110" r="3"/><circle cx="269.5" cy="110" r="3"/><circle cx="350.3" cy="110" r="3"/><circle cx="286.8" cy="110" r="3"/><circle cx="255" cy="110" r="3"/><circle cx="265.7" cy="110" r="3"/><circle cx="297.5" cy="110" r="3"/><circle cx="271.1" cy="110" r="3"/><circle cx="266" cy="110" r="3"/><circle cx="268.9" cy="110" r="3"/><circle cx="292.1" cy="110" r="3"/><circle cx="247.2" cy="110" r="3"/><circle cx="377" cy="110" r="3"/><circle cx="257.9" cy="110" r="3"/><circle cx="301.5" cy="110" r="3"/><circle cx="340.5" cy="110" r="3"/><circle cx="274.8" cy="110" r="3"/><circle cx="448" cy="110" r="3"/><circle cx="281.7" cy="110" r="3"/><circle cx="262.3" cy="110" r="3"/><circle cx="301.9" cy="110" r="3"/><circle cx="256.9" cy="110" r="3"/><circle cx="292.4" cy="110" r="3"/><circle cx="310.3" cy="110" r="3"/><circle cx="387" cy="110" r="3"/><circle cx="286.8" cy="110" r="3"/><circle cx="283.3" cy="110" r="3"/><circle cx="298.7" cy="110" r="3"/><circle cx="264.8" cy="110" r="3"/><circle cx="241.2" cy="110" r="3"/><circle cx="264.8" cy="110" r="3"/><circle cx="276.1" cy="110" r="3"/><circle cx="247.8" cy="110" r="3"/><circle cx="300.9" cy="110" r="3"/><circle cx="251.6" cy="110" r="3"/><circle cx="274.2" cy="110" r="3"/></g>
<text class="sm-d-label" x="452" y="96" font-size="11" text-anchor="start">Midland</text>
<text class="sm-d-label" x="426.7" y="96" font-size="11" text-anchor="end">Provo</text>
</svg>
<figcaption>Predicted franchise value for 84 open markets, one model per row. Each mark is a metro.</figcaption>
</figure>

According to the ten-feature model, a team in Midland, Texas (population
193,139) would be worth $13.8 billion, more than the Rams. Provo, Utah comes
in at $13.3 billion. Neither city looks like any NFL market, and a model with
ten knobs will happily turn every one of them past anything it learned from.
**A prediction is only as good as its nearest training example.**

The simple model has its own version of this. It says most small markets would
be worth less than $8 billion, below every real team. That's not a fact about
those cities. It's the league's floor, which a line through 32 points doesn't
know about.

### Wrong game: asking the wrong question

Even a good value model answers "what would a team there be worth?" A model
trained only on cities that already have teams can't tell you whether a new
city could keep one. Those are different questions. The first barely depends
on the market. The second is all market.

So the model gets a smaller role, and the markets get the ball.

## Expansion draft

Two rules decide who's in the running:

1. **No team there, and none within 75 miles.** That's an NFL team's home
   territory, so Riverside, San Jose and Providence are out.
2. **Enough money to go around.** Divide the metro's personal income by its
   big-league teams (NFL, MLB, NBA, NHL), counting the new one. Today's NFL
   markets run from $24 billion a team (Green Bay, the famous exception) to
   $226 billion (New York), with half below $119 billion.

<figure class="sm-diagram sm-chart">
<!-- nfl:candidates -->
<svg viewBox="0 0 620 330" role="img" aria-label="The ten open markets with the most personal income per big-league team once an NFL team is added: Austin $237bn, San Diego $146bn, Virginia Beach $108bn, Richmond $105bn, Portland $103bn, Hartford $103bn, Louisville $97bn, Orlando $94bn, San Antonio $91bn, Birmingham $86bn. The band marks the lower half of today's NFL markets, from $24bn to $119bn.">
<line class="sm-d-grid" x1="170" y1="30" x2="170" y2="290"/>
<text class="sm-d-label" x="170" y="307" font-size="12" text-anchor="middle">$0bn</text>
<line class="sm-d-grid" x1="250.8" y1="30" x2="250.8" y2="290"/>
<text class="sm-d-label" x="250.8" y="307" font-size="12" text-anchor="middle">$50bn</text>
<line class="sm-d-grid" x1="331.5" y1="30" x2="331.5" y2="290"/>
<text class="sm-d-label" x="331.5" y="307" font-size="12" text-anchor="middle">$100bn</text>
<line class="sm-d-grid" x1="412.3" y1="30" x2="412.3" y2="290"/>
<text class="sm-d-label" x="412.3" y="307" font-size="12" text-anchor="middle">$150bn</text>
<line class="sm-d-grid" x1="493.1" y1="30" x2="493.1" y2="290"/>
<text class="sm-d-label" x="493.1" y="307" font-size="12" text-anchor="middle">$200bn</text>
<line class="sm-d-grid" x1="573.8" y1="30" x2="573.8" y2="290"/>
<text class="sm-d-label" x="573.8" y="307" font-size="12" text-anchor="middle">$250bn</text>
<rect class="sm-d-band sm-d-c3" x="208.3" y="30" width="154.4" height="260"/>
<text class="sm-d-label" x="285.5" y="20" font-size="11" text-anchor="middle">lower half of today's NFL markets</text>
<g class="sm-d-dot-hot"><circle cx="553.3" cy="43" r="5"/></g>
<text class="sm-d-label" x="160" y="47" font-size="13" text-anchor="end">Austin</text>
<text class="sm-d-label" x="563.3" y="47" font-size="11" text-anchor="start">$237bn</text>
<g class="sm-d-obs"><circle cx="405.8" cy="69" r="5"/></g>
<text class="sm-d-label" x="160" y="73" font-size="13" text-anchor="end">San Diego</text>
<text class="sm-d-label" x="415.8" y="73" font-size="11" text-anchor="start">$146bn</text>
<g class="sm-d-obs"><circle cx="344.8" cy="95" r="5"/></g>
<text class="sm-d-label" x="160" y="99" font-size="13" text-anchor="end">Virginia Beach</text>
<text class="sm-d-label" x="354.8" y="99" font-size="11" text-anchor="start">$108bn</text>
<g class="sm-d-obs"><circle cx="339.1" cy="121" r="5"/></g>
<text class="sm-d-label" x="160" y="125" font-size="13" text-anchor="end">Richmond</text>
<text class="sm-d-label" x="349.1" y="125" font-size="11" text-anchor="start">$105bn</text>
<g class="sm-d-obs"><circle cx="336.5" cy="147" r="5"/></g>
<text class="sm-d-label" x="160" y="151" font-size="13" text-anchor="end">Portland</text>
<text class="sm-d-label" x="346.5" y="151" font-size="11" text-anchor="start">$103bn</text>
<g class="sm-d-obs"><circle cx="336.2" cy="173" r="5"/></g>
<text class="sm-d-label" x="160" y="177" font-size="13" text-anchor="end">Hartford</text>
<text class="sm-d-label" x="346.2" y="177" font-size="11" text-anchor="start">$103bn</text>
<g class="sm-d-obs"><circle cx="327.2" cy="199" r="5"/></g>
<text class="sm-d-label" x="160" y="203" font-size="13" text-anchor="end">Louisville</text>
<text class="sm-d-label" x="337.2" y="203" font-size="11" text-anchor="start">$97bn</text>
<g class="sm-d-obs"><circle cx="322.7" cy="225" r="5"/></g>
<text class="sm-d-label" x="160" y="229" font-size="13" text-anchor="end">Orlando</text>
<text class="sm-d-label" x="332.7" y="229" font-size="11" text-anchor="start">$94bn</text>
<g class="sm-d-obs"><circle cx="316.7" cy="251" r="5"/></g>
<text class="sm-d-label" x="160" y="255" font-size="13" text-anchor="end">San Antonio</text>
<text class="sm-d-label" x="326.7" y="255" font-size="11" text-anchor="start">$91bn</text>
<g class="sm-d-obs"><circle cx="309.7" cy="277" r="5"/></g>
<text class="sm-d-label" x="160" y="281" font-size="13" text-anchor="end">Birmingham</text>
<text class="sm-d-label" x="319.7" y="281" font-size="11" text-anchor="start">$86bn</text>
<text class="sm-d-label" x="380" y="324" font-size="12" text-anchor="middle">Personal income per big-league team, with an NFL team added</text>
</svg>
<figcaption>Personal income per big-league team once an NFL team is added, 2025.</figcaption>
</figure>

| metro | growth 2020–25 | income per team | miles to a stadium | predicted value |
|---|---:|---:|---:|---:|
| Austin | +14.0% | $237bn | 146 | $9.1bn |
| San Diego | −0.6% | $146bn | 105 | $9.4bn |
| Virginia Beach | +0.9% | $108bn | 155 | $8.4bn |
| Richmond | +5.5% | $105bn | 101 | $8.3bn |
| Portland | +1.0% | $103bn | 145 | $9.0bn |
| Orlando | +10.3% | $94bn | 81 | $8.9bn |
| San Antonio | +9.5% | $91bn | 190 | $8.9bn |

Austin, far and away. Its $237 billion per team is more than any NFL market
has today, New York included. The predicted values, meanwhile, are all around
$9 billion, give or take about 30%, which is the model telling you it can't
separate these cities. It shouldn't be asked to.

Two things about that result bugged me.

## Isn't Austin a college town?

Fair question. It's home to the Texas Longhorns, and college towns are exactly
what a careless model ranks first: a famous program, a stadium full every
Saturday, and not much else. So I checked the share of residents enrolled in
college.

<figure class="sm-diagram sm-chart">
<!-- nfl:college -->
<svg viewBox="0 0 620 140" role="img" aria-label="Share of residents (age 3 and up) enrolled in college or graduate school, 2024. NFL markets run from 4.8% to 8.4%; Austin is 6.7%. College towns: Provo 14%, Ann Arbor 17%, Gainesville 19%, State College 26%.">
<line class="sm-d-grid" x1="40" y1="40" x2="40" y2="100"/>
<text class="sm-d-label" x="40" y="117" font-size="12" text-anchor="middle">0%</text>
<line class="sm-d-grid" x1="136.4" y1="40" x2="136.4" y2="100"/>
<text class="sm-d-label" x="136.4" y="117" font-size="12" text-anchor="middle">5%</text>
<line class="sm-d-grid" x1="232.9" y1="40" x2="232.9" y2="100"/>
<text class="sm-d-label" x="232.9" y="117" font-size="12" text-anchor="middle">10%</text>
<line class="sm-d-grid" x1="329.3" y1="40" x2="329.3" y2="100"/>
<text class="sm-d-label" x="329.3" y="117" font-size="12" text-anchor="middle">15%</text>
<line class="sm-d-grid" x1="425.7" y1="40" x2="425.7" y2="100"/>
<text class="sm-d-label" x="425.7" y="117" font-size="12" text-anchor="middle">20%</text>
<line class="sm-d-grid" x1="522.1" y1="40" x2="522.1" y2="100"/>
<text class="sm-d-label" x="522.1" y="117" font-size="12" text-anchor="middle">25%</text>
<rect class="sm-d-band sm-d-c3" x="132.8" y="40" width="69.6" height="60"/>
<text class="sm-d-label" x="167.6" y="32" font-size="11" text-anchor="middle">NFL markets</text>
<g class="sm-d-obs"><circle cx="169.2" cy="70" r="3"/><circle cx="179.6" cy="70" r="3"/><circle cx="202.4" cy="70" r="3"/><circle cx="170.6" cy="70" r="3"/><circle cx="149.2" cy="70" r="3"/><circle cx="168.2" cy="70" r="3"/><circle cx="162.3" cy="70" r="3"/><circle cx="132.8" cy="70" r="3"/><circle cx="160" cy="70" r="3"/><circle cx="149" cy="70" r="3"/><circle cx="146.8" cy="70" r="3"/><circle cx="146.8" cy="70" r="3"/><circle cx="165.2" cy="70" r="3"/><circle cx="139.5" cy="70" r="3"/><circle cx="148.8" cy="70" r="3"/><circle cx="139.3" cy="70" r="3"/><circle cx="145.5" cy="70" r="3"/><circle cx="196.4" cy="70" r="3"/><circle cx="165.9" cy="70" r="3"/><circle cx="151.9" cy="70" r="3"/><circle cx="145.9" cy="70" r="3"/><circle cx="157.8" cy="70" r="3"/><circle cx="172.1" cy="70" r="3"/><circle cx="171.1" cy="70" r="3"/><circle cx="162.3" cy="70" r="3"/><circle cx="156.3" cy="70" r="3"/><circle cx="176.3" cy="70" r="3"/><circle cx="163.2" cy="70" r="3"/><circle cx="148.2" cy="70" r="3"/><circle cx="180" cy="70" r="3"/></g>
<g class="sm-d-dot-hot"><circle cx="169.8" cy="70" r="6"/></g>
<text class="sm-d-label" x="169.8" y="92" font-size="12" text-anchor="middle">Austin</text>
<g class="sm-d-obs"><circle cx="300.5" cy="70" r="5"/></g>
<text class="sm-d-label" x="300.5" y="92" font-size="11" text-anchor="middle">Provo</text>
<g class="sm-d-obs"><circle cx="376.3" cy="70" r="5"/></g>
<text class="sm-d-label" x="376.3" y="58" font-size="11" text-anchor="middle">Ann Arbor</text>
<g class="sm-d-obs"><circle cx="410.3" cy="70" r="5"/></g>
<text class="sm-d-label" x="410.3" y="92" font-size="11" text-anchor="middle">Gainesville</text>
<g class="sm-d-obs"><circle cx="535.3" cy="70" r="5"/></g>
<text class="sm-d-label" x="535.3" y="58" font-size="11" text-anchor="middle">State College</text>
</svg>
<figcaption>Share of residents (age 3 and up) enrolled in college or graduate school. American Community Survey, 2024.</figcaption>
</figure>

Nope. In Austin it's 6.7%, inside the range of today's NFL markets (4.8% to
8.4%) and about the same as Seattle's. Real college towns run two to four
times that: Provo 13.5%, Ann Arbor 17.4%, Gainesville 19.2%, State College
25.7%. Austin has a big university. It isn't run by one.

The Longhorns do compete for the same football money, and nothing here counts
that. Plenty of NFL markets share a city with a big college program, so it
isn't disqualifying, but it's a real cost.

What else backs Austin up:

- **Its money is growing faster than anyone's.** Personal income is up 61%
  since 2020, the fastest of any US metro over a million people (Miami is
  next, at 56%).
- **The people keep coming.** Up 14% in five years, the fastest of any city
  in the table.
- **It's rich, not just big.** About one household in five earns over
  $200,000, close to San Diego (23%).
- **Nobody else is competing for that money yet.** It's the largest metro in
  the country with no MLB, NBA or NHL team and no NFL team within 75 miles.

## Can Southern California carry a third team?

San Diego looks like the obvious runner-up: the biggest economy left without
a team. But it's 105 miles from the Rams and the Chargers, and the Chargers
*were* San Diego's team until 2017.

On paper, the region can afford it. Put Los Angeles, Riverside, San Diego and
Ventura County together and a third NFL team leaves $181 billion per
big-league team, below New York's $226 billion but well above most NFL
markets. The money is there.

The teams tell a different story. In the two markets that already have two
NFL teams, here's what each team is worth against what its market predicts:

<figure class="sm-diagram sm-chart">
<!-- nfl:shared -->
<svg viewBox="0 0 600 190" role="img" aria-label="The four teams that share a market, actual value against what their market predicts: Rams $13.5bn against $10.1bn; Chargers $8.3bn against $10.1bn; Giants $12.0bn against $10.8bn; Jets $10.35bn against $10.8bn.">
<line class="sm-d-grid" x1="217.1" y1="20" x2="217.1" y2="140"/>
<text class="sm-d-label" x="217.1" y="157" font-size="12" text-anchor="middle">$8bn</text>
<line class="sm-d-grid" x1="331.4" y1="20" x2="331.4" y2="140"/>
<text class="sm-d-label" x="331.4" y="157" font-size="12" text-anchor="middle">$10bn</text>
<line class="sm-d-grid" x1="445.7" y1="20" x2="445.7" y2="140"/>
<text class="sm-d-label" x="445.7" y="157" font-size="12" text-anchor="middle">$12bn</text>
<line class="sm-d-grid" x1="560" y1="20" x2="560" y2="140"/>
<text class="sm-d-label" x="560" y="157" font-size="12" text-anchor="middle">$14bn</text>
<line class="sm-d-line" x1="338.3" y1="35" x2="531.4" y2="35"/>
<g class="sm-d-obs"><circle cx="338.3" cy="35" r="4"/></g>
<g class="sm-d-dot-hot"><circle cx="531.4" cy="35" r="5"/></g>
<text class="sm-d-label" x="150" y="39" font-size="13" text-anchor="end">Rams</text>
<line class="sm-d-line" x1="338.3" y1="65" x2="234.3" y2="65"/>
<g class="sm-d-obs"><circle cx="338.3" cy="65" r="4"/></g>
<g class="sm-d-dot-hot"><circle cx="234.3" cy="65" r="5"/></g>
<text class="sm-d-label" x="150" y="69" font-size="13" text-anchor="end">Chargers</text>
<line class="sm-d-line" x1="376" y1="95" x2="445.7" y2="95"/>
<g class="sm-d-obs"><circle cx="376" cy="95" r="4"/></g>
<g class="sm-d-dot-hot"><circle cx="445.7" cy="95" r="5"/></g>
<text class="sm-d-label" x="150" y="99" font-size="13" text-anchor="end">Giants</text>
<line class="sm-d-line" x1="376" y1="125" x2="351.4" y2="125"/>
<g class="sm-d-obs"><circle cx="376" cy="125" r="4"/></g>
<g class="sm-d-dot-hot"><circle cx="351.4" cy="125" r="5"/></g>
<text class="sm-d-label" x="150" y="129" font-size="13" text-anchor="end">Jets</text>
<text class="sm-d-label" x="160" y="176" font-size="11" text-anchor="start">open: what the market predicts · filled: Forbes 2026</text>
</svg>
<figcaption>The four teams that share a market. Predicted by income per NFL team; values from Forbes 2026.</figcaption>
</figure>

The first team in each market beats its prediction. The second falls short,
and the Chargers fall short by $1.8 billion. Two markets is nowhere near
enough to call that a law, but it fits what happened in San Diego: the region
had the money, and the team still left. A third team in Southern California
would be the third claim on the same fans.

## Upon further review

"Enough money" depends on what you count as competition. So I counted it four
ways and ranked the top six each time:

| metro | big-league teams | MLS counts too | income only | Austin + San Antonio as one market |
|---|---:|---:|---:|---:|
| Austin | 1 | 1 | 2 | 2 |
| San Diego | 2 | 5 | 1 | 1 |
| Virginia Beach | 3 | 2 | 4 | 3 |
| Richmond | 4 | 3 | 5 | 4 |
| Portland | 5 | 6 | 3 | 5 |
| Hartford | 6 | 4 | 6 | 6 |

San Diego wins two: when nobody else's teams count, and when Austin has to
share with San Antonio. Austin is the only city in the top two every way I cut
it. The call stands.

## The call on the field: Austin

If the NFL adds a team, put it in Austin. It has more money per big-league
team than any market in the league, it's growing faster than any big city in
the country, it isn't a college town, and nobody else is competing for its
fans yet.

What this leaves out could still change the answer. A stadium, and who pays
for it, decides more of these than any income figure. Austin's market overlaps
San Antonio's, eighty miles down the road. Television markets don't follow
metro lines. And in the end, the owners vote.

As for the model: with 32 rows, the most useful thing it did was tell me how
little it knew. That's a lesson I'll take into the next small-data question.
