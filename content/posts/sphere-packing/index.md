---
title: Sphere Packing
slug: sphere-packing
date: 2009-03-01
status: published
summary: "How do you stack oranges so they take up the least room? The grocer knew in 1611 and mathematics took until 1998 to agree. My 2009 attempt at the flat version, worked through, and where it falls short."
category: mathematics
tags: [proof]
disclosure: [summary, prose]
mark: ai-assisted
updated: 2026-12-15
---

Some questions are so obvious that it takes a while to see they are hard. How
do you stack oranges so they take up the least room?

Every grocer knows the answer. Lay one layer flat, each orange touching six
others, then set the next layer in the hollows of the first, and keep going.
It's the pyramid at the market. It's also how navies stacked cannonballs, and
that is where the mathematics starts.

<figure class="sm-diagram">
<!-- sphere:stack -->
<svg viewBox="0 0 520 300" role="img" aria-label="The cannonball stack seen from above. The first layer is a honeycomb of circles; a triangle of ten balls from the second layer, shaded, rests in the hollows between them.">
<clipPath id="sphere-stack"><rect x="20" y="20" width="480" height="260"/></clipPath>
<g clip-path="url(#sphere-stack)">
<circle class="sm-d-fill" cx="-10" cy="-32" r="30"/>
<circle class="sm-d-fill" cx="50" cy="-32" r="30"/>
<circle class="sm-d-fill" cx="110" cy="-32" r="30"/>
<circle class="sm-d-fill" cx="170" cy="-32" r="30"/>
<circle class="sm-d-fill" cx="230" cy="-32" r="30"/>
<circle class="sm-d-fill" cx="290" cy="-32" r="30"/>
<circle class="sm-d-fill" cx="350" cy="-32" r="30"/>
<circle class="sm-d-fill" cx="410" cy="-32" r="30"/>
<circle class="sm-d-fill" cx="470" cy="-32" r="30"/>
<circle class="sm-d-fill" cx="530" cy="-32" r="30"/>
<circle class="sm-d-fill" cx="-40" cy="20" r="30"/>
<circle class="sm-d-fill" cx="20" cy="20" r="30"/>
<circle class="sm-d-fill" cx="80" cy="20" r="30"/>
<circle class="sm-d-fill" cx="140" cy="20" r="30"/>
<circle class="sm-d-fill" cx="200" cy="20" r="30"/>
<circle class="sm-d-fill" cx="260" cy="20" r="30"/>
<circle class="sm-d-fill" cx="320" cy="20" r="30"/>
<circle class="sm-d-fill" cx="380" cy="20" r="30"/>
<circle class="sm-d-fill" cx="440" cy="20" r="30"/>
<circle class="sm-d-fill" cx="500" cy="20" r="30"/>
<circle class="sm-d-fill" cx="-10" cy="72" r="30"/>
<circle class="sm-d-fill" cx="50" cy="72" r="30"/>
<circle class="sm-d-fill" cx="110" cy="72" r="30"/>
<circle class="sm-d-fill" cx="170" cy="72" r="30"/>
<circle class="sm-d-fill" cx="230" cy="72" r="30"/>
<circle class="sm-d-fill" cx="290" cy="72" r="30"/>
<circle class="sm-d-fill" cx="350" cy="72" r="30"/>
<circle class="sm-d-fill" cx="410" cy="72" r="30"/>
<circle class="sm-d-fill" cx="470" cy="72" r="30"/>
<circle class="sm-d-fill" cx="530" cy="72" r="30"/>
<circle class="sm-d-fill" cx="-40" cy="123.9" r="30"/>
<circle class="sm-d-fill" cx="20" cy="123.9" r="30"/>
<circle class="sm-d-fill" cx="80" cy="123.9" r="30"/>
<circle class="sm-d-fill" cx="140" cy="123.9" r="30"/>
<circle class="sm-d-fill" cx="200" cy="123.9" r="30"/>
<circle class="sm-d-fill" cx="260" cy="123.9" r="30"/>
<circle class="sm-d-fill" cx="320" cy="123.9" r="30"/>
<circle class="sm-d-fill" cx="380" cy="123.9" r="30"/>
<circle class="sm-d-fill" cx="440" cy="123.9" r="30"/>
<circle class="sm-d-fill" cx="500" cy="123.9" r="30"/>
<circle class="sm-d-fill" cx="-10" cy="175.9" r="30"/>
<circle class="sm-d-fill" cx="50" cy="175.9" r="30"/>
<circle class="sm-d-fill" cx="110" cy="175.9" r="30"/>
<circle class="sm-d-fill" cx="170" cy="175.9" r="30"/>
<circle class="sm-d-fill" cx="230" cy="175.9" r="30"/>
<circle class="sm-d-fill" cx="290" cy="175.9" r="30"/>
<circle class="sm-d-fill" cx="350" cy="175.9" r="30"/>
<circle class="sm-d-fill" cx="410" cy="175.9" r="30"/>
<circle class="sm-d-fill" cx="470" cy="175.9" r="30"/>
<circle class="sm-d-fill" cx="530" cy="175.9" r="30"/>
<circle class="sm-d-fill" cx="-40" cy="227.8" r="30"/>
<circle class="sm-d-fill" cx="20" cy="227.8" r="30"/>
<circle class="sm-d-fill" cx="80" cy="227.8" r="30"/>
<circle class="sm-d-fill" cx="140" cy="227.8" r="30"/>
<circle class="sm-d-fill" cx="200" cy="227.8" r="30"/>
<circle class="sm-d-fill" cx="260" cy="227.8" r="30"/>
<circle class="sm-d-fill" cx="320" cy="227.8" r="30"/>
<circle class="sm-d-fill" cx="380" cy="227.8" r="30"/>
<circle class="sm-d-fill" cx="440" cy="227.8" r="30"/>
<circle class="sm-d-fill" cx="500" cy="227.8" r="30"/>
<circle class="sm-d-fill" cx="-10" cy="279.8" r="30"/>
<circle class="sm-d-fill" cx="50" cy="279.8" r="30"/>
<circle class="sm-d-fill" cx="110" cy="279.8" r="30"/>
<circle class="sm-d-fill" cx="170" cy="279.8" r="30"/>
<circle class="sm-d-fill" cx="230" cy="279.8" r="30"/>
<circle class="sm-d-fill" cx="290" cy="279.8" r="30"/>
<circle class="sm-d-fill" cx="350" cy="279.8" r="30"/>
<circle class="sm-d-fill" cx="410" cy="279.8" r="30"/>
<circle class="sm-d-fill" cx="470" cy="279.8" r="30"/>
<circle class="sm-d-fill" cx="530" cy="279.8" r="30"/>
<circle class="sm-d-new" cx="170" cy="210.5" r="28.5"/>
<circle class="sm-d-new" cx="230" cy="210.5" r="28.5"/>
<circle class="sm-d-new" cx="290" cy="210.5" r="28.5"/>
<circle class="sm-d-new" cx="350" cy="210.5" r="28.5"/>
<circle class="sm-d-new" cx="200" cy="158.6" r="28.5"/>
<circle class="sm-d-new" cx="260" cy="158.6" r="28.5"/>
<circle class="sm-d-new" cx="320" cy="158.6" r="28.5"/>
<circle class="sm-d-new" cx="230" cy="106.6" r="28.5"/>
<circle class="sm-d-new" cx="290" cy="106.6" r="28.5"/>
<circle class="sm-d-new" cx="260" cy="54.6" r="28.5"/>
</g>
<rect class="sm-d-panel" x="20" y="20" width="480" height="260"/>
</svg>
<figcaption>The stack from above: the first layer, and part of the second resting in its hollows.</figcaption>
</figure>

## The question

In the 1590s Sir Walter Raleigh asked his mathematician, Thomas Harriot, how
many cannonballs were in a pile, given its shape. Harriot worked that out, and
then asked a better question: which way of stacking packs the balls most
tightly? He wrote to Johannes Kepler about it. In 1611 Kepler published a
small booklet, a New Year's gift for a friend, on why snowflakes have six
corners (the same six-fold shape as [Koch's Snowflake](/kochs-snowflake/)).
In it he claimed the grocer's stack is the tightest there is.

The stack fills about 74% of the space. No other arrangement does better.
That was Kepler's conjecture, and it stayed a conjecture for 387 years. Thomas
Hales announced a proof in 1998. It leaned so heavily on computer calculation
that the referees, after years, said they were "99% certain" of it. The
*Annals of Mathematics* published it in 2005, and Hales then spent a decade
having a computer check every step formally, finishing in 2014.

Four hundred years, for the grocer's pyramid.

## Drop a dimension

In 2009 I made a short presentation on this, and I tried the easier version: circles
on a flat surface. A slice through the middle of a sphere is a circle, so
packing circles in the plane is the flat cousin of packing spheres in space.

There are two obvious ways to do it. Rows and columns, or each row shifted
over into the gaps of the one before.

<figure class="sm-diagram">
<!-- sphere:planar -->
<svg viewBox="0 0 540 260" role="img" aria-label="Equal circles packed two ways. In rows and columns they cover 78.54% of the plane; with each row shifted into the gaps of the last, 90.69%.">
<clipPath id="sphere-planar-0"><rect x="20" y="20" width="240" height="200"/></clipPath>
<g clip-path="url(#sphere-planar-0)">
<circle class="sm-d-fill" cx="0" cy="0" r="20"/>
<circle class="sm-d-fill" cx="40" cy="0" r="20"/>
<circle class="sm-d-fill" cx="80" cy="0" r="20"/>
<circle class="sm-d-fill" cx="120" cy="0" r="20"/>
<circle class="sm-d-fill" cx="160" cy="0" r="20"/>
<circle class="sm-d-fill" cx="200" cy="0" r="20"/>
<circle class="sm-d-fill" cx="240" cy="0" r="20"/>
<circle class="sm-d-fill" cx="280" cy="0" r="20"/>
<circle class="sm-d-fill" cx="320" cy="0" r="20"/>
<circle class="sm-d-fill" cx="0" cy="40" r="20"/>
<circle class="sm-d-fill" cx="40" cy="40" r="20"/>
<circle class="sm-d-fill" cx="80" cy="40" r="20"/>
<circle class="sm-d-fill" cx="120" cy="40" r="20"/>
<circle class="sm-d-fill" cx="160" cy="40" r="20"/>
<circle class="sm-d-fill" cx="200" cy="40" r="20"/>
<circle class="sm-d-fill" cx="240" cy="40" r="20"/>
<circle class="sm-d-fill" cx="280" cy="40" r="20"/>
<circle class="sm-d-fill" cx="320" cy="40" r="20"/>
<circle class="sm-d-fill" cx="0" cy="80" r="20"/>
<circle class="sm-d-fill" cx="40" cy="80" r="20"/>
<circle class="sm-d-fill" cx="80" cy="80" r="20"/>
<circle class="sm-d-fill" cx="120" cy="80" r="20"/>
<circle class="sm-d-fill" cx="160" cy="80" r="20"/>
<circle class="sm-d-fill" cx="200" cy="80" r="20"/>
<circle class="sm-d-fill" cx="240" cy="80" r="20"/>
<circle class="sm-d-fill" cx="280" cy="80" r="20"/>
<circle class="sm-d-fill" cx="320" cy="80" r="20"/>
<circle class="sm-d-fill" cx="0" cy="120" r="20"/>
<circle class="sm-d-fill" cx="40" cy="120" r="20"/>
<circle class="sm-d-fill" cx="80" cy="120" r="20"/>
<circle class="sm-d-fill" cx="120" cy="120" r="20"/>
<circle class="sm-d-fill" cx="160" cy="120" r="20"/>
<circle class="sm-d-fill" cx="200" cy="120" r="20"/>
<circle class="sm-d-fill" cx="240" cy="120" r="20"/>
<circle class="sm-d-fill" cx="280" cy="120" r="20"/>
<circle class="sm-d-fill" cx="320" cy="120" r="20"/>
<circle class="sm-d-fill" cx="0" cy="160" r="20"/>
<circle class="sm-d-fill" cx="40" cy="160" r="20"/>
<circle class="sm-d-fill" cx="80" cy="160" r="20"/>
<circle class="sm-d-fill" cx="120" cy="160" r="20"/>
<circle class="sm-d-fill" cx="160" cy="160" r="20"/>
<circle class="sm-d-fill" cx="200" cy="160" r="20"/>
<circle class="sm-d-fill" cx="240" cy="160" r="20"/>
<circle class="sm-d-fill" cx="280" cy="160" r="20"/>
<circle class="sm-d-fill" cx="320" cy="160" r="20"/>
<circle class="sm-d-fill" cx="0" cy="200" r="20"/>
<circle class="sm-d-fill" cx="40" cy="200" r="20"/>
<circle class="sm-d-fill" cx="80" cy="200" r="20"/>
<circle class="sm-d-fill" cx="120" cy="200" r="20"/>
<circle class="sm-d-fill" cx="160" cy="200" r="20"/>
<circle class="sm-d-fill" cx="200" cy="200" r="20"/>
<circle class="sm-d-fill" cx="240" cy="200" r="20"/>
<circle class="sm-d-fill" cx="280" cy="200" r="20"/>
<circle class="sm-d-fill" cx="320" cy="200" r="20"/>
<circle class="sm-d-fill" cx="0" cy="240" r="20"/>
<circle class="sm-d-fill" cx="40" cy="240" r="20"/>
<circle class="sm-d-fill" cx="80" cy="240" r="20"/>
<circle class="sm-d-fill" cx="120" cy="240" r="20"/>
<circle class="sm-d-fill" cx="160" cy="240" r="20"/>
<circle class="sm-d-fill" cx="200" cy="240" r="20"/>
<circle class="sm-d-fill" cx="240" cy="240" r="20"/>
<circle class="sm-d-fill" cx="280" cy="240" r="20"/>
<circle class="sm-d-fill" cx="320" cy="240" r="20"/>
<circle class="sm-d-fill" cx="0" cy="280" r="20"/>
<circle class="sm-d-fill" cx="40" cy="280" r="20"/>
<circle class="sm-d-fill" cx="80" cy="280" r="20"/>
<circle class="sm-d-fill" cx="120" cy="280" r="20"/>
<circle class="sm-d-fill" cx="160" cy="280" r="20"/>
<circle class="sm-d-fill" cx="200" cy="280" r="20"/>
<circle class="sm-d-fill" cx="240" cy="280" r="20"/>
<circle class="sm-d-fill" cx="280" cy="280" r="20"/>
<circle class="sm-d-fill" cx="320" cy="280" r="20"/>
<circle class="sm-d-fill" cx="0" cy="320" r="20"/>
<circle class="sm-d-fill" cx="40" cy="320" r="20"/>
<circle class="sm-d-fill" cx="80" cy="320" r="20"/>
<circle class="sm-d-fill" cx="120" cy="320" r="20"/>
<circle class="sm-d-fill" cx="160" cy="320" r="20"/>
<circle class="sm-d-fill" cx="200" cy="320" r="20"/>
<circle class="sm-d-fill" cx="240" cy="320" r="20"/>
<circle class="sm-d-fill" cx="280" cy="320" r="20"/>
<circle class="sm-d-fill" cx="320" cy="320" r="20"/>
</g>
<rect class="sm-d-panel" x="20" y="20" width="240" height="200"/>
<text class="sm-d-label" x="140" y="248" font-size="16" text-anchor="middle">square: 78.54% covered</text>
<clipPath id="sphere-planar-1"><rect x="300" y="20" width="240" height="200"/></clipPath>
<g clip-path="url(#sphere-planar-1)">
<circle class="sm-d-fill" cx="300" cy="5.4" r="20"/>
<circle class="sm-d-fill" cx="340" cy="5.4" r="20"/>
<circle class="sm-d-fill" cx="380" cy="5.4" r="20"/>
<circle class="sm-d-fill" cx="420" cy="5.4" r="20"/>
<circle class="sm-d-fill" cx="460" cy="5.4" r="20"/>
<circle class="sm-d-fill" cx="500" cy="5.4" r="20"/>
<circle class="sm-d-fill" cx="540" cy="5.4" r="20"/>
<circle class="sm-d-fill" cx="580" cy="5.4" r="20"/>
<circle class="sm-d-fill" cx="620" cy="5.4" r="20"/>
<circle class="sm-d-fill" cx="280" cy="40" r="20"/>
<circle class="sm-d-fill" cx="320" cy="40" r="20"/>
<circle class="sm-d-fill" cx="360" cy="40" r="20"/>
<circle class="sm-d-fill" cx="400" cy="40" r="20"/>
<circle class="sm-d-fill" cx="440" cy="40" r="20"/>
<circle class="sm-d-fill" cx="480" cy="40" r="20"/>
<circle class="sm-d-fill" cx="520" cy="40" r="20"/>
<circle class="sm-d-fill" cx="560" cy="40" r="20"/>
<circle class="sm-d-fill" cx="600" cy="40" r="20"/>
<circle class="sm-d-fill" cx="300" cy="74.6" r="20"/>
<circle class="sm-d-fill" cx="340" cy="74.6" r="20"/>
<circle class="sm-d-fill" cx="380" cy="74.6" r="20"/>
<circle class="sm-d-fill" cx="420" cy="74.6" r="20"/>
<circle class="sm-d-fill" cx="460" cy="74.6" r="20"/>
<circle class="sm-d-fill" cx="500" cy="74.6" r="20"/>
<circle class="sm-d-fill" cx="540" cy="74.6" r="20"/>
<circle class="sm-d-fill" cx="580" cy="74.6" r="20"/>
<circle class="sm-d-fill" cx="620" cy="74.6" r="20"/>
<circle class="sm-d-fill" cx="280" cy="109.3" r="20"/>
<circle class="sm-d-fill" cx="320" cy="109.3" r="20"/>
<circle class="sm-d-fill" cx="360" cy="109.3" r="20"/>
<circle class="sm-d-fill" cx="400" cy="109.3" r="20"/>
<circle class="sm-d-fill" cx="440" cy="109.3" r="20"/>
<circle class="sm-d-fill" cx="480" cy="109.3" r="20"/>
<circle class="sm-d-fill" cx="520" cy="109.3" r="20"/>
<circle class="sm-d-fill" cx="560" cy="109.3" r="20"/>
<circle class="sm-d-fill" cx="600" cy="109.3" r="20"/>
<circle class="sm-d-fill" cx="300" cy="143.9" r="20"/>
<circle class="sm-d-fill" cx="340" cy="143.9" r="20"/>
<circle class="sm-d-fill" cx="380" cy="143.9" r="20"/>
<circle class="sm-d-fill" cx="420" cy="143.9" r="20"/>
<circle class="sm-d-fill" cx="460" cy="143.9" r="20"/>
<circle class="sm-d-fill" cx="500" cy="143.9" r="20"/>
<circle class="sm-d-fill" cx="540" cy="143.9" r="20"/>
<circle class="sm-d-fill" cx="580" cy="143.9" r="20"/>
<circle class="sm-d-fill" cx="620" cy="143.9" r="20"/>
<circle class="sm-d-fill" cx="280" cy="178.6" r="20"/>
<circle class="sm-d-fill" cx="320" cy="178.6" r="20"/>
<circle class="sm-d-fill" cx="360" cy="178.6" r="20"/>
<circle class="sm-d-fill" cx="400" cy="178.6" r="20"/>
<circle class="sm-d-fill" cx="440" cy="178.6" r="20"/>
<circle class="sm-d-fill" cx="480" cy="178.6" r="20"/>
<circle class="sm-d-fill" cx="520" cy="178.6" r="20"/>
<circle class="sm-d-fill" cx="560" cy="178.6" r="20"/>
<circle class="sm-d-fill" cx="600" cy="178.6" r="20"/>
<circle class="sm-d-fill" cx="300" cy="213.2" r="20"/>
<circle class="sm-d-fill" cx="340" cy="213.2" r="20"/>
<circle class="sm-d-fill" cx="380" cy="213.2" r="20"/>
<circle class="sm-d-fill" cx="420" cy="213.2" r="20"/>
<circle class="sm-d-fill" cx="460" cy="213.2" r="20"/>
<circle class="sm-d-fill" cx="500" cy="213.2" r="20"/>
<circle class="sm-d-fill" cx="540" cy="213.2" r="20"/>
<circle class="sm-d-fill" cx="580" cy="213.2" r="20"/>
<circle class="sm-d-fill" cx="620" cy="213.2" r="20"/>
<circle class="sm-d-fill" cx="280" cy="247.8" r="20"/>
<circle class="sm-d-fill" cx="320" cy="247.8" r="20"/>
<circle class="sm-d-fill" cx="360" cy="247.8" r="20"/>
<circle class="sm-d-fill" cx="400" cy="247.8" r="20"/>
<circle class="sm-d-fill" cx="440" cy="247.8" r="20"/>
<circle class="sm-d-fill" cx="480" cy="247.8" r="20"/>
<circle class="sm-d-fill" cx="520" cy="247.8" r="20"/>
<circle class="sm-d-fill" cx="560" cy="247.8" r="20"/>
<circle class="sm-d-fill" cx="600" cy="247.8" r="20"/>
<circle class="sm-d-fill" cx="300" cy="282.5" r="20"/>
<circle class="sm-d-fill" cx="340" cy="282.5" r="20"/>
<circle class="sm-d-fill" cx="380" cy="282.5" r="20"/>
<circle class="sm-d-fill" cx="420" cy="282.5" r="20"/>
<circle class="sm-d-fill" cx="460" cy="282.5" r="20"/>
<circle class="sm-d-fill" cx="500" cy="282.5" r="20"/>
<circle class="sm-d-fill" cx="540" cy="282.5" r="20"/>
<circle class="sm-d-fill" cx="580" cy="282.5" r="20"/>
<circle class="sm-d-fill" cx="620" cy="282.5" r="20"/>
</g>
<rect class="sm-d-panel" x="300" y="20" width="240" height="200"/>
<text class="sm-d-label" x="420" y="248" font-size="16" text-anchor="middle">hexagonal: 90.69% covered</text>
</svg>
<figcaption>The same circles, packed two ways.</figcaption>
</figure>

The shifted one, the hexagonal packing, wins: each circle touches six others
instead of four. How much of the plane does it cover? Take three circles of
radius $r$ that all touch, and join their centres. The triangle has sides of
$2r$, and inside it sit three slices of circle.

<figure class="sm-diagram">
<!-- sphere:cell -->
<svg viewBox="0 0 520 290" role="img" aria-label="Three touching circles of radius r. The triangle joining their centres has sides 2r; inside it are three slices of circle, each a sixth of a whole one, shaded.">
<polygon class="sm-d-shade" points="190,200 330,200 260,78.8"/>
<path class="sm-d-new" d="M190,200 L225,139.4 A70,70 0 0 1 260,200 Z"/>
<path class="sm-d-new" d="M330,200 L260,200 A70,70 0 0 1 295,139.4 Z"/>
<path class="sm-d-new" d="M260,78.8 L295,139.4 A70,70 0 0 1 225,139.4 Z"/>
<circle class="sm-d-shape" cx="190" cy="200" r="70"/>
<circle class="sm-d-shape" cx="330" cy="200" r="70"/>
<circle class="sm-d-shape" cx="260" cy="78.8" r="70"/>
<polygon class="sm-d-line" points="190,200 330,200 260,78.8"/>
<g class="sm-d-dot-hot"><circle cx="190" cy="200" r="3.5"/><circle cx="330" cy="200" r="3.5"/><circle cx="260" cy="78.8" r="3.5"/></g>
</svg>
<figcaption>Each corner of the triangle is 60°, so each slice is a sixth of a circle.</figcaption>
</figure>

The slices add up to half a circle. The triangle's area is
$\frac{\sqrt{3}}{4}(2r)^2 = \sqrt{3} r^2$. The whole plane is tiled by copies
of this triangle, so the fraction covered is

$$\frac{\frac{1}{2}\pi r^2}{\sqrt{3} r^2} = \frac{\pi}{2\sqrt{3}} \approx 0.9069$$

which is 90.69%, against $\frac{\pi}{4} \approx 0.7854$, or 78.54%, for rows and
columns.

So hexagons beat squares. That is not the question, though. The question is
whether *anything* beats hexagons: some clever arrangement, irregular, that no
one has drawn yet. To rule that out you have to reason about every possible
arrangement at once.

## My attempt

This is the argument from my 2009 slides, cleaned up. If you're feeling
*mathy*, follow along. Otherwise skip to where it goes wrong.

Forget the circles and keep only their centres. Take any set of points in a
region, finite or infinite, and let $D_x$ be the smallest distance between any
two of them. Circles of diameter $D_x$ around the points cannot overlap, so a
packing is just a set of points kept at least $D_x$ apart. Packing densely
means fitting as many points as possible into the region.

Three points that are each exactly $D_x$ from the others make an equilateral
triangle. The circle through all three has radius $r$, where

$$D_x = \sqrt{3} r$$

Now pick one point, $p_0$, and look at the circle of radius $2r$ around it.
How many points can sit on that circle, evenly spaced, without any two coming
closer than $D_x$? With $n$ points, neighbours on the circle are
$2 \cdot 2r \cdot \sin\frac{\pi}{n} = \frac{4 D_x}{\sqrt{3}}\sin\frac{\pi}{n}$
apart:

<figure class="sm-diagram">
<!-- sphere:ring -->
<svg viewBox="0 0 540 290" role="img" aria-label="Points spaced evenly on a circle of radius 2r around p0. Eight are 0.884 Dx apart, closer than allowed; seven are 1.002 Dx apart, which just fits.">
<circle class="sm-d-hidden" cx="135" cy="140" r="92"/>
<polygon class="sm-d-line" points="135,48 200.1,74.9 227,140 200.1,205.1 135,232 69.9,205.1 43,140 69.9,74.9"/>
<line class="sm-d-cut" x1="135" y1="140" x2="135" y2="48"/>
<g class="sm-d-dot-hot"><circle cx="135" cy="48" r="3.5"/><circle cx="200.1" cy="74.9" r="3.5"/><circle cx="227" cy="140" r="3.5"/><circle cx="200.1" cy="205.1" r="3.5"/><circle cx="135" cy="232" r="3.5"/><circle cx="69.9" cy="205.1" r="3.5"/><circle cx="43" cy="140" r="3.5"/><circle cx="69.9" cy="74.9" r="3.5"/><circle cx="135" cy="140" r="3.5"/></g>
<text class="sm-d-math" x="145" y="158" font-size="17" text-anchor="start">p<tspan baseline-shift="sub" font-size="12">0</tspan></text>
<text class="sm-d-math" x="143" y="94" font-size="15" text-anchor="start">2r</text>
<text class="sm-d-label" x="135" y="272" font-size="15" text-anchor="middle">8 points: 0.884 D<tspan baseline-shift="sub" font-size="11">x</tspan> apart, too close</text>
<circle class="sm-d-hidden" cx="405" cy="140" r="92"/>
<polygon class="sm-d-line" points="405,48 476.9,82.6 494.7,160.5 444.9,222.9 365.1,222.9 315.3,160.5 333.1,82.6"/>
<line class="sm-d-cut" x1="405" y1="140" x2="405" y2="48"/>
<g class="sm-d-dot-hot"><circle cx="405" cy="48" r="3.5"/><circle cx="476.9" cy="82.6" r="3.5"/><circle cx="494.7" cy="160.5" r="3.5"/><circle cx="444.9" cy="222.9" r="3.5"/><circle cx="365.1" cy="222.9" r="3.5"/><circle cx="315.3" cy="160.5" r="3.5"/><circle cx="333.1" cy="82.6" r="3.5"/><circle cx="405" cy="140" r="3.5"/></g>
<text class="sm-d-math" x="415" y="158" font-size="17" text-anchor="start">p<tspan baseline-shift="sub" font-size="12">0</tspan></text>
<text class="sm-d-math" x="413" y="94" font-size="15" text-anchor="start">2r</text>
<text class="sm-d-label" x="405" y="272" font-size="15" text-anchor="middle">7 points: 1.002 D<tspan baseline-shift="sub" font-size="11">x</tspan> apart, just fits</text>
</svg>
<figcaption>Eight points on the circle are too close together. Seven only just fit.</figcaption>
</figure>

$$\frac{4 D_x}{\sqrt{3}}\sin\frac{\pi}{8} \approx 0.884 D_x \qquad \frac{4 D_x}{\sqrt{3}}\sin\frac{\pi}{7} \approx 1.002 D_x$$

(The slide gave the second as $\sin\frac{\pi}{14}$. That is a typo: it only
comes to $1.002 D_x$ with $\sin\frac{\pi}{7}$.)

From there the slides go to the hexagon. In the hexagonal packing every point
has six neighbours at $D_x$, and owns the hexagon of plane that is closer to
it than to any of them. That hexagon has corner radius
$K = \frac{D_x}{\sqrt{3}}$, the same as $r$:

<figure class="sm-diagram">
<!-- sphere:hexcell -->
<svg viewBox="0 0 520 300" role="img" aria-label="A point with six neighbours, each Dx away. The hexagon around it, of corner radius K, is the part of the plane closer to it than to any neighbour.">
<polygon class="sm-d-shade" points="315,181.8 260,213.5 205,181.8 205,118.2 260,86.5 315,118.2"/>
<polygon class="sm-d-shape" points="315,181.8 260,213.5 205,181.8 205,118.2 260,86.5 315,118.2"/>
<line class="sm-d-line" x1="260" y1="150" x2="370" y2="150"/>
<line class="sm-d-line" x1="260" y1="150" x2="315" y2="245.3"/>
<line class="sm-d-line" x1="260" y1="150" x2="205" y2="245.3"/>
<line class="sm-d-line" x1="260" y1="150" x2="150" y2="150"/>
<line class="sm-d-line" x1="260" y1="150" x2="205" y2="54.7"/>
<line class="sm-d-line" x1="260" y1="150" x2="315" y2="54.7"/>
<line class="sm-d-cut" x1="260" y1="150" x2="315" y2="181.8"/>
<g class="sm-d-dot-hot"><circle cx="370" cy="150" r="3.5"/><circle cx="315" cy="245.3" r="3.5"/><circle cx="205" cy="245.3" r="3.5"/><circle cx="150" cy="150" r="3.5"/><circle cx="205" cy="54.7" r="3.5"/><circle cx="315" cy="54.7" r="3.5"/><circle cx="260" cy="150" r="3.5"/></g>
<text class="sm-d-math" x="318.9" y="224.3" font-size="17" text-anchor="middle">D<tspan baseline-shift="sub" font-size="12">x</tspan></text>
<text class="sm-d-math" x="289.5" y="157.9" font-size="17" text-anchor="middle">K</text>
</svg>
<figcaption>The shaded hexagon is the share of the plane that belongs to the centre point.</figcaption>
</figure>

A regular hexagon is six equilateral triangles of side $K$, so its area is

$$\frac{3\sqrt{3}}{2}K^2 = \frac{3\sqrt{3}}{2}\cdot\frac{D_x^2}{3} = \frac{\sqrt{3}}{2}D_x^2 \approx 0.866 D_x^2$$

The conclusion on my last slide: every point needs at least $0.866 D_x^2$ of
area, so fitting $n$ points into a region of area $T$ needs

$$T \geq n \cdot \frac{\sqrt{3}}{2}D_x^2$$

and the hexagonal packing, which uses exactly that much per point, is the
densest. As a check, a circle of diameter $D_x$ in each hexagon covers
$\pi \frac{D_x^2}{4} \big/ \frac{\sqrt{3}}{2}D_x^2 = \frac{\pi}{2\sqrt{3}}$ of
it, the same 90.69% as before.

## Where it goes wrong

I was pleased with this in 2009. Reading it now, it has two holes.

**It assumes the answer.** The ring shows that at most seven points fit evenly
on one circle around $p_0$. It says nothing about neighbours at other
distances, or unevenly spaced, and seven is not six anyway. Then the area step
gives every point a *regular* hexagon, which is only true in the hexagonal
packing, the arrangement we were trying to prove is best. What needs proving
is that in *any* arrangement, the region closer to a point than to any other
(a ragged polygon, in general) has area at least $\frac{\sqrt{3}}{2}D_x^2$.
That is true, and it is the real theorem.

**It is false for a handful of points.** Put two points $D_x$ apart in a long,
thin region. Its area can be as small as you like, far less than
$2 \cdot 0.866 D_x^2$. Points near the edge don't need their full share,
because part of it would lie outside. The bound holds per point as the number
of points grows, which is what density means, but not for any fixed $n$.

Both holes were closed long before my slides. Axel Thue argued that the
hexagonal packing is the densest in 1890 and again in 1910, though his proof is
generally thought incomplete. László Fejes Tóth gave the first proof that
holds up. There is now a [short one](https://arxiv.org/abs/1009.4322) that
does it with nothing more than the triangles between neighbouring points.

## Back to three dimensions

So in the plane the obvious answer is right and the proof is a page. In space
the obvious answer is still right. The grocer's stack fills

$$\frac{\pi}{\sqrt{18}} \approx 0.7405$$

of space, 74.05%, but the proof took four centuries. Why?

Because the local argument breaks. In the plane, the best you can do around a
single circle is the hexagon, and the hexagons tile the plane, so the best
local arrangement *is* the best global one. In space, twelve balls can touch
one ball, and there is more than one way to place them. One of them, with the
twelve at the corners of an icosahedron, fills the space nearest the centre
ball at about 75.5%, better than the stack. But those clusters cannot be
fitted together to fill space. Proving that the stack wins means showing that
every locally greedy arrangement pays for it somewhere else. That bookkeeping
is what Hales's computers did: thousands of cases, each checked.

## Honeycombs

The bees got to hexagons first.

Only three regular shapes tile a flat surface with no gaps: triangles,
squares and hexagons. Give each tile the same area, and the hexagon has the
shortest edge. For bees, edge is wax:

<figure class="sm-diagram">
<!-- sphere:tilings -->
<svg viewBox="0 0 560 210" role="img" aria-label="The three regular tilings, every tile of area 1. Each tile's perimeter: triangles 4.559, squares 4.000, hexagons 3.722.">
<clipPath id="sphere-tile-0"><rect x="20" y="20" width="160" height="150"/></clipPath>
<g clip-path="url(#sphere-tile-0)">
<polygon class="sm-d-fill" points="-31.7,-24.7 20,-24.7 -5.8,20"/>
<polygon class="sm-d-fill" points="-5.8,20 20,-24.7 45.8,20"/>
<polygon class="sm-d-fill" points="20,-24.7 71.7,-24.7 45.8,20"/>
<polygon class="sm-d-fill" points="45.8,20 71.7,-24.7 97.5,20"/>
<polygon class="sm-d-fill" points="71.7,-24.7 123.3,-24.7 97.5,20"/>
<polygon class="sm-d-fill" points="97.5,20 123.3,-24.7 149.2,20"/>
<polygon class="sm-d-fill" points="123.3,-24.7 175,-24.7 149.2,20"/>
<polygon class="sm-d-fill" points="149.2,20 175,-24.7 200.8,20"/>
<polygon class="sm-d-fill" points="175,-24.7 226.7,-24.7 200.8,20"/>
<polygon class="sm-d-fill" points="200.8,20 226.7,-24.7 252.5,20"/>
<polygon class="sm-d-fill" points="226.7,-24.7 278.3,-24.7 252.5,20"/>
<polygon class="sm-d-fill" points="252.5,20 278.3,-24.7 304.2,20"/>
<polygon class="sm-d-fill" points="-31.7,64.7 -5.8,20 20,64.7"/>
<polygon class="sm-d-fill" points="-5.8,20 45.8,20 20,64.7"/>
<polygon class="sm-d-fill" points="20,64.7 45.8,20 71.7,64.7"/>
<polygon class="sm-d-fill" points="45.8,20 97.5,20 71.7,64.7"/>
<polygon class="sm-d-fill" points="71.7,64.7 97.5,20 123.3,64.7"/>
<polygon class="sm-d-fill" points="97.5,20 149.2,20 123.3,64.7"/>
<polygon class="sm-d-fill" points="123.3,64.7 149.2,20 175,64.7"/>
<polygon class="sm-d-fill" points="149.2,20 200.8,20 175,64.7"/>
<polygon class="sm-d-fill" points="175,64.7 200.8,20 226.7,64.7"/>
<polygon class="sm-d-fill" points="200.8,20 252.5,20 226.7,64.7"/>
<polygon class="sm-d-fill" points="226.7,64.7 252.5,20 278.3,64.7"/>
<polygon class="sm-d-fill" points="252.5,20 304.2,20 278.3,64.7"/>
<polygon class="sm-d-fill" points="-31.7,64.7 20,64.7 -5.8,109.5"/>
<polygon class="sm-d-fill" points="-5.8,109.5 20,64.7 45.8,109.5"/>
<polygon class="sm-d-fill" points="20,64.7 71.7,64.7 45.8,109.5"/>
<polygon class="sm-d-fill" points="45.8,109.5 71.7,64.7 97.5,109.5"/>
<polygon class="sm-d-fill" points="71.7,64.7 123.3,64.7 97.5,109.5"/>
<polygon class="sm-d-fill" points="97.5,109.5 123.3,64.7 149.2,109.5"/>
<polygon class="sm-d-fill" points="123.3,64.7 175,64.7 149.2,109.5"/>
<polygon class="sm-d-fill" points="149.2,109.5 175,64.7 200.8,109.5"/>
<polygon class="sm-d-fill" points="175,64.7 226.7,64.7 200.8,109.5"/>
<polygon class="sm-d-fill" points="200.8,109.5 226.7,64.7 252.5,109.5"/>
<polygon class="sm-d-fill" points="226.7,64.7 278.3,64.7 252.5,109.5"/>
<polygon class="sm-d-fill" points="252.5,109.5 278.3,64.7 304.2,109.5"/>
<polygon class="sm-d-fill" points="-31.7,154.2 -5.8,109.5 20,154.2"/>
<polygon class="sm-d-fill" points="-5.8,109.5 45.8,109.5 20,154.2"/>
<polygon class="sm-d-fill" points="20,154.2 45.8,109.5 71.7,154.2"/>
<polygon class="sm-d-fill" points="45.8,109.5 97.5,109.5 71.7,154.2"/>
<polygon class="sm-d-fill" points="71.7,154.2 97.5,109.5 123.3,154.2"/>
<polygon class="sm-d-fill" points="97.5,109.5 149.2,109.5 123.3,154.2"/>
<polygon class="sm-d-fill" points="123.3,154.2 149.2,109.5 175,154.2"/>
<polygon class="sm-d-fill" points="149.2,109.5 200.8,109.5 175,154.2"/>
<polygon class="sm-d-fill" points="175,154.2 200.8,109.5 226.7,154.2"/>
<polygon class="sm-d-fill" points="200.8,109.5 252.5,109.5 226.7,154.2"/>
<polygon class="sm-d-fill" points="226.7,154.2 252.5,109.5 278.3,154.2"/>
<polygon class="sm-d-fill" points="252.5,109.5 304.2,109.5 278.3,154.2"/>
<polygon class="sm-d-fill" points="-31.7,154.2 20,154.2 -5.8,199"/>
<polygon class="sm-d-fill" points="-5.8,199 20,154.2 45.8,199"/>
<polygon class="sm-d-fill" points="20,154.2 71.7,154.2 45.8,199"/>
<polygon class="sm-d-fill" points="45.8,199 71.7,154.2 97.5,199"/>
<polygon class="sm-d-fill" points="71.7,154.2 123.3,154.2 97.5,199"/>
<polygon class="sm-d-fill" points="97.5,199 123.3,154.2 149.2,199"/>
<polygon class="sm-d-fill" points="123.3,154.2 175,154.2 149.2,199"/>
<polygon class="sm-d-fill" points="149.2,199 175,154.2 200.8,199"/>
<polygon class="sm-d-fill" points="175,154.2 226.7,154.2 200.8,199"/>
<polygon class="sm-d-fill" points="200.8,199 226.7,154.2 252.5,199"/>
<polygon class="sm-d-fill" points="226.7,154.2 278.3,154.2 252.5,199"/>
<polygon class="sm-d-fill" points="252.5,199 278.3,154.2 304.2,199"/>
<polygon class="sm-d-fill" points="-31.7,243.7 -5.8,199 20,243.7"/>
<polygon class="sm-d-fill" points="-5.8,199 45.8,199 20,243.7"/>
<polygon class="sm-d-fill" points="20,243.7 45.8,199 71.7,243.7"/>
<polygon class="sm-d-fill" points="45.8,199 97.5,199 71.7,243.7"/>
<polygon class="sm-d-fill" points="71.7,243.7 97.5,199 123.3,243.7"/>
<polygon class="sm-d-fill" points="97.5,199 149.2,199 123.3,243.7"/>
<polygon class="sm-d-fill" points="123.3,243.7 149.2,199 175,243.7"/>
<polygon class="sm-d-fill" points="149.2,199 200.8,199 175,243.7"/>
<polygon class="sm-d-fill" points="175,243.7 200.8,199 226.7,243.7"/>
<polygon class="sm-d-fill" points="200.8,199 252.5,199 226.7,243.7"/>
<polygon class="sm-d-fill" points="226.7,243.7 252.5,199 278.3,243.7"/>
<polygon class="sm-d-fill" points="252.5,199 304.2,199 278.3,243.7"/>
<polygon class="sm-d-fill" points="-31.7,243.7 20,243.7 -5.8,288.5"/>
<polygon class="sm-d-fill" points="-5.8,288.5 20,243.7 45.8,288.5"/>
<polygon class="sm-d-fill" points="20,243.7 71.7,243.7 45.8,288.5"/>
<polygon class="sm-d-fill" points="45.8,288.5 71.7,243.7 97.5,288.5"/>
<polygon class="sm-d-fill" points="71.7,243.7 123.3,243.7 97.5,288.5"/>
<polygon class="sm-d-fill" points="97.5,288.5 123.3,243.7 149.2,288.5"/>
<polygon class="sm-d-fill" points="123.3,243.7 175,243.7 149.2,288.5"/>
<polygon class="sm-d-fill" points="149.2,288.5 175,243.7 200.8,288.5"/>
<polygon class="sm-d-fill" points="175,243.7 226.7,243.7 200.8,288.5"/>
<polygon class="sm-d-fill" points="200.8,288.5 226.7,243.7 252.5,288.5"/>
<polygon class="sm-d-fill" points="226.7,243.7 278.3,243.7 252.5,288.5"/>
<polygon class="sm-d-fill" points="252.5,288.5 278.3,243.7 304.2,288.5"/>
<polygon class="sm-d-fill" points="-31.7,333.2 -5.8,288.5 20,333.2"/>
<polygon class="sm-d-fill" points="-5.8,288.5 45.8,288.5 20,333.2"/>
<polygon class="sm-d-fill" points="20,333.2 45.8,288.5 71.7,333.2"/>
<polygon class="sm-d-fill" points="45.8,288.5 97.5,288.5 71.7,333.2"/>
<polygon class="sm-d-fill" points="71.7,333.2 97.5,288.5 123.3,333.2"/>
<polygon class="sm-d-fill" points="97.5,288.5 149.2,288.5 123.3,333.2"/>
<polygon class="sm-d-fill" points="123.3,333.2 149.2,288.5 175,333.2"/>
<polygon class="sm-d-fill" points="149.2,288.5 200.8,288.5 175,333.2"/>
<polygon class="sm-d-fill" points="175,333.2 200.8,288.5 226.7,333.2"/>
<polygon class="sm-d-fill" points="200.8,288.5 252.5,288.5 226.7,333.2"/>
<polygon class="sm-d-fill" points="226.7,333.2 252.5,288.5 278.3,333.2"/>
<polygon class="sm-d-fill" points="252.5,288.5 304.2,288.5 278.3,333.2"/>
<polygon class="sm-d-fill" points="-31.7,333.2 20,333.2 -5.8,378"/>
<polygon class="sm-d-fill" points="-5.8,378 20,333.2 45.8,378"/>
<polygon class="sm-d-fill" points="20,333.2 71.7,333.2 45.8,378"/>
<polygon class="sm-d-fill" points="45.8,378 71.7,333.2 97.5,378"/>
<polygon class="sm-d-fill" points="71.7,333.2 123.3,333.2 97.5,378"/>
<polygon class="sm-d-fill" points="97.5,378 123.3,333.2 149.2,378"/>
<polygon class="sm-d-fill" points="123.3,333.2 175,333.2 149.2,378"/>
<polygon class="sm-d-fill" points="149.2,378 175,333.2 200.8,378"/>
<polygon class="sm-d-fill" points="175,333.2 226.7,333.2 200.8,378"/>
<polygon class="sm-d-fill" points="200.8,378 226.7,333.2 252.5,378"/>
<polygon class="sm-d-fill" points="226.7,333.2 278.3,333.2 252.5,378"/>
<polygon class="sm-d-fill" points="252.5,378 278.3,333.2 304.2,378"/>
</g>
<rect class="sm-d-panel" x="20" y="20" width="160" height="150"/>
<text class="sm-d-label" x="100" y="196" font-size="15" text-anchor="middle">triangles: 4.559</text>
<clipPath id="sphere-tile-1"><rect x="200" y="20" width="160" height="150"/></clipPath>
<g clip-path="url(#sphere-tile-1)">
<polygon class="sm-d-fill" points="166,-14 200,-14 200,20 166,20"/>
<polygon class="sm-d-fill" points="200,-14 234,-14 234,20 200,20"/>
<polygon class="sm-d-fill" points="234,-14 268,-14 268,20 234,20"/>
<polygon class="sm-d-fill" points="268,-14 302,-14 302,20 268,20"/>
<polygon class="sm-d-fill" points="302,-14 336,-14 336,20 302,20"/>
<polygon class="sm-d-fill" points="336,-14 370,-14 370,20 336,20"/>
<polygon class="sm-d-fill" points="370,-14 404,-14 404,20 370,20"/>
<polygon class="sm-d-fill" points="404,-14 438,-14 438,20 404,20"/>
<polygon class="sm-d-fill" points="438,-14 472,-14 472,20 438,20"/>
<polygon class="sm-d-fill" points="166,20 200,20 200,54 166,54"/>
<polygon class="sm-d-fill" points="200,20 234,20 234,54 200,54"/>
<polygon class="sm-d-fill" points="234,20 268,20 268,54 234,54"/>
<polygon class="sm-d-fill" points="268,20 302,20 302,54 268,54"/>
<polygon class="sm-d-fill" points="302,20 336,20 336,54 302,54"/>
<polygon class="sm-d-fill" points="336,20 370,20 370,54 336,54"/>
<polygon class="sm-d-fill" points="370,20 404,20 404,54 370,54"/>
<polygon class="sm-d-fill" points="404,20 438,20 438,54 404,54"/>
<polygon class="sm-d-fill" points="438,20 472,20 472,54 438,54"/>
<polygon class="sm-d-fill" points="166,54 200,54 200,88 166,88"/>
<polygon class="sm-d-fill" points="200,54 234,54 234,88 200,88"/>
<polygon class="sm-d-fill" points="234,54 268,54 268,88 234,88"/>
<polygon class="sm-d-fill" points="268,54 302,54 302,88 268,88"/>
<polygon class="sm-d-fill" points="302,54 336,54 336,88 302,88"/>
<polygon class="sm-d-fill" points="336,54 370,54 370,88 336,88"/>
<polygon class="sm-d-fill" points="370,54 404,54 404,88 370,88"/>
<polygon class="sm-d-fill" points="404,54 438,54 438,88 404,88"/>
<polygon class="sm-d-fill" points="438,54 472,54 472,88 438,88"/>
<polygon class="sm-d-fill" points="166,88 200,88 200,122 166,122"/>
<polygon class="sm-d-fill" points="200,88 234,88 234,122 200,122"/>
<polygon class="sm-d-fill" points="234,88 268,88 268,122 234,122"/>
<polygon class="sm-d-fill" points="268,88 302,88 302,122 268,122"/>
<polygon class="sm-d-fill" points="302,88 336,88 336,122 302,122"/>
<polygon class="sm-d-fill" points="336,88 370,88 370,122 336,122"/>
<polygon class="sm-d-fill" points="370,88 404,88 404,122 370,122"/>
<polygon class="sm-d-fill" points="404,88 438,88 438,122 404,122"/>
<polygon class="sm-d-fill" points="438,88 472,88 472,122 438,122"/>
<polygon class="sm-d-fill" points="166,122 200,122 200,156 166,156"/>
<polygon class="sm-d-fill" points="200,122 234,122 234,156 200,156"/>
<polygon class="sm-d-fill" points="234,122 268,122 268,156 234,156"/>
<polygon class="sm-d-fill" points="268,122 302,122 302,156 268,156"/>
<polygon class="sm-d-fill" points="302,122 336,122 336,156 302,156"/>
<polygon class="sm-d-fill" points="336,122 370,122 370,156 336,156"/>
<polygon class="sm-d-fill" points="370,122 404,122 404,156 370,156"/>
<polygon class="sm-d-fill" points="404,122 438,122 438,156 404,156"/>
<polygon class="sm-d-fill" points="438,122 472,122 472,156 438,156"/>
<polygon class="sm-d-fill" points="166,156 200,156 200,190 166,190"/>
<polygon class="sm-d-fill" points="200,156 234,156 234,190 200,190"/>
<polygon class="sm-d-fill" points="234,156 268,156 268,190 234,190"/>
<polygon class="sm-d-fill" points="268,156 302,156 302,190 268,190"/>
<polygon class="sm-d-fill" points="302,156 336,156 336,190 302,190"/>
<polygon class="sm-d-fill" points="336,156 370,156 370,190 336,190"/>
<polygon class="sm-d-fill" points="370,156 404,156 404,190 370,190"/>
<polygon class="sm-d-fill" points="404,156 438,156 438,190 404,190"/>
<polygon class="sm-d-fill" points="438,156 472,156 472,190 438,190"/>
<polygon class="sm-d-fill" points="166,190 200,190 200,224 166,224"/>
<polygon class="sm-d-fill" points="200,190 234,190 234,224 200,224"/>
<polygon class="sm-d-fill" points="234,190 268,190 268,224 234,224"/>
<polygon class="sm-d-fill" points="268,190 302,190 302,224 268,224"/>
<polygon class="sm-d-fill" points="302,190 336,190 336,224 302,224"/>
<polygon class="sm-d-fill" points="336,190 370,190 370,224 336,224"/>
<polygon class="sm-d-fill" points="370,190 404,190 404,224 370,224"/>
<polygon class="sm-d-fill" points="404,190 438,190 438,224 404,224"/>
<polygon class="sm-d-fill" points="438,190 472,190 472,224 438,224"/>
<polygon class="sm-d-fill" points="166,224 200,224 200,258 166,258"/>
<polygon class="sm-d-fill" points="200,224 234,224 234,258 200,258"/>
<polygon class="sm-d-fill" points="234,224 268,224 268,258 234,258"/>
<polygon class="sm-d-fill" points="268,224 302,224 302,258 268,258"/>
<polygon class="sm-d-fill" points="302,224 336,224 336,258 302,258"/>
<polygon class="sm-d-fill" points="336,224 370,224 370,258 336,258"/>
<polygon class="sm-d-fill" points="370,224 404,224 404,258 370,258"/>
<polygon class="sm-d-fill" points="404,224 438,224 438,258 404,258"/>
<polygon class="sm-d-fill" points="438,224 472,224 472,258 438,258"/>
<polygon class="sm-d-fill" points="166,258 200,258 200,292 166,292"/>
<polygon class="sm-d-fill" points="200,258 234,258 234,292 200,292"/>
<polygon class="sm-d-fill" points="234,258 268,258 268,292 234,292"/>
<polygon class="sm-d-fill" points="268,258 302,258 302,292 268,292"/>
<polygon class="sm-d-fill" points="302,258 336,258 336,292 302,292"/>
<polygon class="sm-d-fill" points="336,258 370,258 370,292 336,292"/>
<polygon class="sm-d-fill" points="370,258 404,258 404,292 370,292"/>
<polygon class="sm-d-fill" points="404,258 438,258 438,292 404,292"/>
<polygon class="sm-d-fill" points="438,258 472,258 472,292 438,292"/>
</g>
<rect class="sm-d-panel" x="200" y="20" width="160" height="150"/>
<text class="sm-d-label" x="280" y="196" font-size="15" text-anchor="middle">squares: 4.000</text>
<clipPath id="sphere-tile-2"><rect x="380" y="20" width="160" height="150"/></clipPath>
<g clip-path="url(#sphere-tile-2)">
<polygon class="sm-d-fill" points="369.5,1.7 358.9,20 337.8,20 327.3,1.7 337.8,-16.5 358.9,-16.5"/>
<polygon class="sm-d-fill" points="401.1,-16.5 390.5,1.7 369.5,1.7 358.9,-16.5 369.5,-34.8 390.5,-34.8"/>
<polygon class="sm-d-fill" points="432.7,1.7 422.2,20 401.1,20 390.5,1.7 401.1,-16.5 422.2,-16.5"/>
<polygon class="sm-d-fill" points="464.4,-16.5 453.8,1.7 432.7,1.7 422.2,-16.5 432.7,-34.8 453.8,-34.8"/>
<polygon class="sm-d-fill" points="496,1.7 485.5,20 464.4,20 453.8,1.7 464.4,-16.5 485.5,-16.5"/>
<polygon class="sm-d-fill" points="527.7,-16.5 517.1,1.7 496,1.7 485.5,-16.5 496,-34.8 517.1,-34.8"/>
<polygon class="sm-d-fill" points="559.3,1.7 548.7,20 527.7,20 517.1,1.7 527.7,-16.5 548.7,-16.5"/>
<polygon class="sm-d-fill" points="590.9,-16.5 580.4,1.7 559.3,1.7 548.7,-16.5 559.3,-34.8 580.4,-34.8"/>
<polygon class="sm-d-fill" points="622.6,1.7 612,20 590.9,20 580.4,1.7 590.9,-16.5 612,-16.5"/>
<polygon class="sm-d-fill" points="369.5,38.3 358.9,56.5 337.8,56.5 327.3,38.3 337.8,20 358.9,20"/>
<polygon class="sm-d-fill" points="401.1,20 390.5,38.3 369.5,38.3 358.9,20 369.5,1.7 390.5,1.7"/>
<polygon class="sm-d-fill" points="432.7,38.3 422.2,56.5 401.1,56.5 390.5,38.3 401.1,20 422.2,20"/>
<polygon class="sm-d-fill" points="464.4,20 453.8,38.3 432.7,38.3 422.2,20 432.7,1.7 453.8,1.7"/>
<polygon class="sm-d-fill" points="496,38.3 485.5,56.5 464.4,56.5 453.8,38.3 464.4,20 485.5,20"/>
<polygon class="sm-d-fill" points="527.7,20 517.1,38.3 496,38.3 485.5,20 496,1.7 517.1,1.7"/>
<polygon class="sm-d-fill" points="559.3,38.3 548.7,56.5 527.7,56.5 517.1,38.3 527.7,20 548.7,20"/>
<polygon class="sm-d-fill" points="590.9,20 580.4,38.3 559.3,38.3 548.7,20 559.3,1.7 580.4,1.7"/>
<polygon class="sm-d-fill" points="622.6,38.3 612,56.5 590.9,56.5 580.4,38.3 590.9,20 612,20"/>
<polygon class="sm-d-fill" points="369.5,74.8 358.9,93.1 337.8,93.1 327.3,74.8 337.8,56.5 358.9,56.5"/>
<polygon class="sm-d-fill" points="401.1,56.5 390.5,74.8 369.5,74.8 358.9,56.5 369.5,38.3 390.5,38.3"/>
<polygon class="sm-d-fill" points="432.7,74.8 422.2,93.1 401.1,93.1 390.5,74.8 401.1,56.5 422.2,56.5"/>
<polygon class="sm-d-fill" points="464.4,56.5 453.8,74.8 432.7,74.8 422.2,56.5 432.7,38.3 453.8,38.3"/>
<polygon class="sm-d-fill" points="496,74.8 485.5,93.1 464.4,93.1 453.8,74.8 464.4,56.5 485.5,56.5"/>
<polygon class="sm-d-fill" points="527.7,56.5 517.1,74.8 496,74.8 485.5,56.5 496,38.3 517.1,38.3"/>
<polygon class="sm-d-fill" points="559.3,74.8 548.7,93.1 527.7,93.1 517.1,74.8 527.7,56.5 548.7,56.5"/>
<polygon class="sm-d-fill" points="590.9,56.5 580.4,74.8 559.3,74.8 548.7,56.5 559.3,38.3 580.4,38.3"/>
<polygon class="sm-d-fill" points="622.6,74.8 612,93.1 590.9,93.1 580.4,74.8 590.9,56.5 612,56.5"/>
<polygon class="sm-d-fill" points="369.5,111.3 358.9,129.6 337.8,129.6 327.3,111.3 337.8,93.1 358.9,93.1"/>
<polygon class="sm-d-fill" points="401.1,93.1 390.5,111.3 369.5,111.3 358.9,93.1 369.5,74.8 390.5,74.8"/>
<polygon class="sm-d-fill" points="432.7,111.3 422.2,129.6 401.1,129.6 390.5,111.3 401.1,93.1 422.2,93.1"/>
<polygon class="sm-d-fill" points="464.4,93.1 453.8,111.3 432.7,111.3 422.2,93.1 432.7,74.8 453.8,74.8"/>
<polygon class="sm-d-fill" points="496,111.3 485.5,129.6 464.4,129.6 453.8,111.3 464.4,93.1 485.5,93.1"/>
<polygon class="sm-d-fill" points="527.7,93.1 517.1,111.3 496,111.3 485.5,93.1 496,74.8 517.1,74.8"/>
<polygon class="sm-d-fill" points="559.3,111.3 548.7,129.6 527.7,129.6 517.1,111.3 527.7,93.1 548.7,93.1"/>
<polygon class="sm-d-fill" points="590.9,93.1 580.4,111.3 559.3,111.3 548.7,93.1 559.3,74.8 580.4,74.8"/>
<polygon class="sm-d-fill" points="622.6,111.3 612,129.6 590.9,129.6 580.4,111.3 590.9,93.1 612,93.1"/>
<polygon class="sm-d-fill" points="369.5,147.9 358.9,166.1 337.8,166.1 327.3,147.9 337.8,129.6 358.9,129.6"/>
<polygon class="sm-d-fill" points="401.1,129.6 390.5,147.9 369.5,147.9 358.9,129.6 369.5,111.3 390.5,111.3"/>
<polygon class="sm-d-fill" points="432.7,147.9 422.2,166.1 401.1,166.1 390.5,147.9 401.1,129.6 422.2,129.6"/>
<polygon class="sm-d-fill" points="464.4,129.6 453.8,147.9 432.7,147.9 422.2,129.6 432.7,111.3 453.8,111.3"/>
<polygon class="sm-d-fill" points="496,147.9 485.5,166.1 464.4,166.1 453.8,147.9 464.4,129.6 485.5,129.6"/>
<polygon class="sm-d-fill" points="527.7,129.6 517.1,147.9 496,147.9 485.5,129.6 496,111.3 517.1,111.3"/>
<polygon class="sm-d-fill" points="559.3,147.9 548.7,166.1 527.7,166.1 517.1,147.9 527.7,129.6 548.7,129.6"/>
<polygon class="sm-d-fill" points="590.9,129.6 580.4,147.9 559.3,147.9 548.7,129.6 559.3,111.3 580.4,111.3"/>
<polygon class="sm-d-fill" points="622.6,147.9 612,166.1 590.9,166.1 580.4,147.9 590.9,129.6 612,129.6"/>
<polygon class="sm-d-fill" points="369.5,184.4 358.9,202.7 337.8,202.7 327.3,184.4 337.8,166.1 358.9,166.1"/>
<polygon class="sm-d-fill" points="401.1,166.1 390.5,184.4 369.5,184.4 358.9,166.1 369.5,147.9 390.5,147.9"/>
<polygon class="sm-d-fill" points="432.7,184.4 422.2,202.7 401.1,202.7 390.5,184.4 401.1,166.1 422.2,166.1"/>
<polygon class="sm-d-fill" points="464.4,166.1 453.8,184.4 432.7,184.4 422.2,166.1 432.7,147.9 453.8,147.9"/>
<polygon class="sm-d-fill" points="496,184.4 485.5,202.7 464.4,202.7 453.8,184.4 464.4,166.1 485.5,166.1"/>
<polygon class="sm-d-fill" points="527.7,166.1 517.1,184.4 496,184.4 485.5,166.1 496,147.9 517.1,147.9"/>
<polygon class="sm-d-fill" points="559.3,184.4 548.7,202.7 527.7,202.7 517.1,184.4 527.7,166.1 548.7,166.1"/>
<polygon class="sm-d-fill" points="590.9,166.1 580.4,184.4 559.3,184.4 548.7,166.1 559.3,147.9 580.4,147.9"/>
<polygon class="sm-d-fill" points="622.6,184.4 612,202.7 590.9,202.7 580.4,184.4 590.9,166.1 612,166.1"/>
<polygon class="sm-d-fill" points="369.5,220.9 358.9,239.2 337.8,239.2 327.3,220.9 337.8,202.7 358.9,202.7"/>
<polygon class="sm-d-fill" points="401.1,202.7 390.5,220.9 369.5,220.9 358.9,202.7 369.5,184.4 390.5,184.4"/>
<polygon class="sm-d-fill" points="432.7,220.9 422.2,239.2 401.1,239.2 390.5,220.9 401.1,202.7 422.2,202.7"/>
<polygon class="sm-d-fill" points="464.4,202.7 453.8,220.9 432.7,220.9 422.2,202.7 432.7,184.4 453.8,184.4"/>
<polygon class="sm-d-fill" points="496,220.9 485.5,239.2 464.4,239.2 453.8,220.9 464.4,202.7 485.5,202.7"/>
<polygon class="sm-d-fill" points="527.7,202.7 517.1,220.9 496,220.9 485.5,202.7 496,184.4 517.1,184.4"/>
<polygon class="sm-d-fill" points="559.3,220.9 548.7,239.2 527.7,239.2 517.1,220.9 527.7,202.7 548.7,202.7"/>
<polygon class="sm-d-fill" points="590.9,202.7 580.4,220.9 559.3,220.9 548.7,202.7 559.3,184.4 580.4,184.4"/>
<polygon class="sm-d-fill" points="622.6,220.9 612,239.2 590.9,239.2 580.4,220.9 590.9,202.7 612,202.7"/>
<polygon class="sm-d-fill" points="369.5,257.5 358.9,275.7 337.8,275.7 327.3,257.5 337.8,239.2 358.9,239.2"/>
<polygon class="sm-d-fill" points="401.1,239.2 390.5,257.5 369.5,257.5 358.9,239.2 369.5,220.9 390.5,220.9"/>
<polygon class="sm-d-fill" points="432.7,257.5 422.2,275.7 401.1,275.7 390.5,257.5 401.1,239.2 422.2,239.2"/>
<polygon class="sm-d-fill" points="464.4,239.2 453.8,257.5 432.7,257.5 422.2,239.2 432.7,220.9 453.8,220.9"/>
<polygon class="sm-d-fill" points="496,257.5 485.5,275.7 464.4,275.7 453.8,257.5 464.4,239.2 485.5,239.2"/>
<polygon class="sm-d-fill" points="527.7,239.2 517.1,257.5 496,257.5 485.5,239.2 496,220.9 517.1,220.9"/>
<polygon class="sm-d-fill" points="559.3,257.5 548.7,275.7 527.7,275.7 517.1,257.5 527.7,239.2 548.7,239.2"/>
<polygon class="sm-d-fill" points="590.9,239.2 580.4,257.5 559.3,257.5 548.7,239.2 559.3,220.9 580.4,220.9"/>
<polygon class="sm-d-fill" points="622.6,257.5 612,275.7 590.9,275.7 580.4,257.5 590.9,239.2 612,239.2"/>
<polygon class="sm-d-fill" points="369.5,294 358.9,312.3 337.8,312.3 327.3,294 337.8,275.7 358.9,275.7"/>
<polygon class="sm-d-fill" points="401.1,275.7 390.5,294 369.5,294 358.9,275.7 369.5,257.5 390.5,257.5"/>
<polygon class="sm-d-fill" points="432.7,294 422.2,312.3 401.1,312.3 390.5,294 401.1,275.7 422.2,275.7"/>
<polygon class="sm-d-fill" points="464.4,275.7 453.8,294 432.7,294 422.2,275.7 432.7,257.5 453.8,257.5"/>
<polygon class="sm-d-fill" points="496,294 485.5,312.3 464.4,312.3 453.8,294 464.4,275.7 485.5,275.7"/>
<polygon class="sm-d-fill" points="527.7,275.7 517.1,294 496,294 485.5,275.7 496,257.5 517.1,257.5"/>
<polygon class="sm-d-fill" points="559.3,294 548.7,312.3 527.7,312.3 517.1,294 527.7,275.7 548.7,275.7"/>
<polygon class="sm-d-fill" points="590.9,275.7 580.4,294 559.3,294 548.7,275.7 559.3,257.5 580.4,257.5"/>
<polygon class="sm-d-fill" points="622.6,294 612,312.3 590.9,312.3 580.4,294 590.9,275.7 612,275.7"/>
</g>
<rect class="sm-d-panel" x="380" y="20" width="160" height="150"/>
<text class="sm-d-label" x="460" y="196" font-size="15" text-anchor="middle">hexagons: 3.722</text>
</svg>
<figcaption>Each tiling at a tile area of 1, with the perimeter of one tile.</figcaption>
</figure>

That is only among the three regular tilings. Whether *any* way of dividing a
plane into equal areas uses less boundary than hexagons, curved edges and all,
was another old conjecture. Hales proved that one too, in 1999.

Kepler, writing about a snowflake, was right about oranges. My slides, writing
about oranges, were right about the answer and wrong about why. Intuition
again, finding the right place and the wrong road.
