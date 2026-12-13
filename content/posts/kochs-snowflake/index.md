---
title: Koch’s Snowflake
slug: kochs-snowflake
date: 2020-04-15
status: published
wp_id: 1640
wp_link: "https://seanmacrae.com/kochs-snowflake/"
wp_excerpt: "Intuition has often led me astray, but (luckily?) never more than when studying mathematics. Koch’s Snowflake is that reminder for me. Koch’s Snowflake is a fractal, a class of complex geometric shapes that display self-similarity on all scales. It is “grown” from a single equilateral triangle. At each stage in growth, equilateral triangles of diminishing […]"
wp_categories: [Mathematics]
wp_tags: [Proof, Real Analysis]
source: wordpress-rest-v2
updated: 2026-12-12
summary: "A shape grown from one triangle whose perimeter runs to infinity while its area stays finite. Worked through, because intuition gets this one badly wrong."
category: mathematics
tags: [fractals, proof]
disclosure: [summary, prose]
mark: ai-assisted
---

Intuition has often led me astray, but (luckily?) never more than when studying
mathematics. Koch’s Snowflake is that reminder for me.

Koch’s Snowflake is a [fractal](https://mathworld.wolfram.com/Fractal.html): a
shape that looks the same at every scale. It is grown from a single equilateral
triangle. At each step, every side is cut into thirds and a smaller equilateral
triangle grows out of the middle third. Keep going and it settles into a
six-pointed crystal, hence a *snowflake*.

Honestly, it’s easier to draw than describe.

<figure class="sm-figure-narrow">
<picture>
<source media="(prefers-color-scheme: dark)" srcset="media/koch-dark.gif">
<img alt="Koch's snowflake growing, step by step: a triangle, then a six-pointed star, then ever finer spikes on every edge, up to the sixth step, then starting again." height="520" src="media/koch-light.gif" width="520">
</picture>
<figcaption>The first seven steps, from the triangle at n = 0, on a loop.</figcaption>
</figure>

With sides of length 1, here is what happens to the area, $A_n$, and the
perimeter, $P_n$, as the number of steps, $n$, grows:

| $n$ | sides | area $A_n$ | perimeter $P_n$ |
|---:|---:|---:|---:|
| 0 | 3 | 0.433 | 3.000 |
| 1 | 12 | 0.577 | 4.000 |
| 2 | 48 | 0.642 | 5.333 |
| 3 | 192 | 0.670 | 7.111 |
| 4 | 768 | 0.683 | 9.481 |
| 5 | 3,072 | 0.688 | 12.642 |
| 6 | 12,288 | 0.691 | 16.856 |

Now get this. As $n$ goes to infinity, the area levels off but the perimeter
keeps growing without limit. The perimeter can be made as long as you like,
while the area it encloses never passes a fixed bound. If you’re
intuitively cool with that, congratulations, you have better intuition than me.

When I first met Koch’s Snowflake, I was certain that if the area was bounded,
the perimeter had to be bounded too. They *literally* define each other. My gut
was wrong. Even after working through the maths, which follows if you’re
feeling *mathy*, I still struggle to wrap my head around what. is. even. going.
on.

## The area

Let $A_n$ be the area after $n$ steps, starting from an equilateral triangle
with side $s$. A triangle’s area is half its base times its height, and the
height comes from Pythagoras:

<figure class="sm-diagram">
<!-- koch:height -->
<svg viewBox="0 0 520 270" role="img" aria-label="An equilateral triangle with side s. Its height h runs from the top corner straight down to the middle of the base, cutting the base into two halves of s/2.">
<polygon class="sm-d-shape" points="140,236 260,28.2 380,236"/>
<line class="sm-d-cut" x1="260" y1="28.2" x2="260" y2="236"/>
<text class="sm-d-math" x="274" y="138.1" font-size="17" text-anchor="start">h</text>
<text class="sm-d-math" x="336" y="132.1" font-size="17" text-anchor="start">s</text>
<text class="sm-d-math" x="320" y="262" font-size="17" text-anchor="middle">s/2</text>
</svg>
</figure>

$$h = \sqrt{s^2 - \left(\frac{s}{2}\right)^2} = \frac{\sqrt{3}}{2}s$$

$$A_0 = \frac{1}{2} \cdot s \cdot \frac{\sqrt{3}}{2}s = \frac{\sqrt{3}}{4}s^2$$

The first step adds three new triangles, one on each side, and each new
triangle has a side of $\frac{s}{3}$:

<figure class="sm-diagram">
<!-- koch:growth-1 -->
<svg viewBox="0 0 620 250" role="img" aria-label="Step 1: the shape after step 0, plus three small triangles, makes the shape after step 1.">
<text class="sm-d-label" x="100" y="26" font-size="15" text-anchor="middle">n = 0</text>
<text class="sm-d-label" x="520" y="26" font-size="15" text-anchor="middle">n = 1</text>
<polygon class="sm-d-fill" points="25,173.3 100,43.4 175,173.3"/>
<text class="sm-d-label" x="212" y="138" font-size="26" text-anchor="middle">+</text>
<polygon class="sm-d-new" points="285,108.3 310,65 335,108.3"/>
<polygon class="sm-d-new" points="285,163.7 310,120.3 335,163.7"/>
<polygon class="sm-d-new" points="285,219 310,175.7 335,219"/>
<text class="sm-d-label" x="408" y="138" font-size="26" text-anchor="middle">=</text>
<polygon class="sm-d-fill" points="445,173.3 520,43.4 595,173.3"/>
<polygon class="sm-d-new" points="470,130 445,86.7 495,86.7"/>
<polygon class="sm-d-new" points="545,86.7 595,86.7 570,130"/>
<polygon class="sm-d-new" points="545,173.3 520,216.6 495,173.3"/>
</svg>
</figure>

$$A_1 = A_0 + 3 \cdot \frac{\sqrt{3}}{4}\left(\frac{s}{3}\right)^2 = \frac{\sqrt{3}}{4}s^2\left(1 + \frac{3}{9}\right)$$

The next step adds a triangle on each of the star’s 12 sides, each a third as
wide again, and the pattern shows itself:

<figure class="sm-diagram">
<!-- koch:growth-2 -->
<svg viewBox="0 0 620 250" role="img" aria-label="Step 2: the shape after step 1, plus twelve small triangles, makes the shape after step 2.">
<text class="sm-d-label" x="100" y="26" font-size="15" text-anchor="middle">n = 1</text>
<text class="sm-d-label" x="520" y="26" font-size="15" text-anchor="middle">n = 2</text>
<polygon class="sm-d-fill" points="34,168.1 56,130 34,91.9 78,91.9 100,53.8 122,91.9 166,91.9 144,130 166,168.1 122,168.1 100,206.2 78,168.1"/>
<text class="sm-d-label" x="212" y="138" font-size="26" text-anchor="middle">+</text>
<polygon class="sm-d-new" points="279,115.8 286.3,103.1 293.7,115.8"/>
<polygon class="sm-d-new" points="302.7,115.8 310,103.1 317.3,115.8"/>
<polygon class="sm-d-new" points="326.3,115.8 333.7,103.1 341,115.8"/>
<polygon class="sm-d-new" points="279,137.5 286.3,124.8 293.7,137.5"/>
<polygon class="sm-d-new" points="302.7,137.5 310,124.8 317.3,137.5"/>
<polygon class="sm-d-new" points="326.3,137.5 333.7,124.8 341,137.5"/>
<polygon class="sm-d-new" points="279,159.2 286.3,146.5 293.7,159.2"/>
<polygon class="sm-d-new" points="302.7,159.2 310,146.5 317.3,159.2"/>
<polygon class="sm-d-new" points="326.3,159.2 333.7,146.5 341,159.2"/>
<polygon class="sm-d-new" points="279,180.9 286.3,168.2 293.7,180.9"/>
<polygon class="sm-d-new" points="302.7,180.9 310,168.2 317.3,180.9"/>
<polygon class="sm-d-new" points="326.3,180.9 333.7,168.2 341,180.9"/>
<text class="sm-d-label" x="408" y="138" font-size="26" text-anchor="middle">=</text>
<polygon class="sm-d-fill" points="454,168.1 476,130 454,91.9 498,91.9 520,53.8 542,91.9 586,91.9 564,130 586,168.1 542,168.1 520,206.2 498,168.1"/>
<polygon class="sm-d-new" points="461.3,155.4 454,142.7 468.7,142.7"/>
<polygon class="sm-d-new" points="468.7,117.3 454,117.3 461.3,104.6"/>
<polygon class="sm-d-new" points="468.7,91.9 476,79.2 483.3,91.9"/>
<polygon class="sm-d-new" points="505.3,79.2 498,66.5 512.7,66.5"/>
<polygon class="sm-d-new" points="527.3,66.5 542,66.5 534.7,79.2"/>
<polygon class="sm-d-new" points="556.7,91.9 564,79.2 571.3,91.9"/>
<polygon class="sm-d-new" points="578.7,104.6 586,117.3 571.3,117.3"/>
<polygon class="sm-d-new" points="571.3,142.7 586,142.7 578.7,155.4"/>
<polygon class="sm-d-new" points="571.3,168.1 564,180.8 556.7,168.1"/>
<polygon class="sm-d-new" points="534.7,180.8 542,193.5 527.3,193.5"/>
<polygon class="sm-d-new" points="512.7,193.5 498,193.5 505.3,180.8"/>
<polygon class="sm-d-new" points="483.3,168.1 476,180.8 468.7,168.1"/>
</svg>
</figure>

$$A_2 = \frac{\sqrt{3}}{4}s^2\left(1 + \frac{3}{9} + \frac{3 \cdot 4}{9^2}\right)$$

$$A_3 = \frac{\sqrt{3}}{4}s^2\left(1 + \frac{3}{9} + \frac{3 \cdot 4}{9^2} + \frac{3 \cdot 4^2}{9^3}\right)$$

Each term in the brackets is one step’s new triangles. Step $i$ adds one
triangle to each of the $3 \cdot 4^{i-1}$ sides left by the step before, and
each has a side of $\frac{s}{3^i}$. So step $i$ adds

$$3 \cdot 4^{i-1} \cdot \frac{\sqrt{3}}{4}\left(\frac{s}{3^i}\right)^2 = \frac{\sqrt{3}}{4}s^2 \cdot \frac{3 \cdot 4^{i-1}}{9^i}$$

and after $n$ steps the area is

$$A_n = \frac{\sqrt{3}}{4}s^2\left(1 + \sum_{i=1}^{n} \frac{3 \cdot 4^{i-1}}{9^i}\right)$$

What happens to $A_n$ as $n$ goes to infinity? For that we need geometric
series.

### Aside: geometric series

A geometric series adds up powers of one ratio, $r$. Take its first $N + 1$
terms:

$$S_N = a + ar + ar^2 + \cdots + ar^N$$

Multiply by $r$:

$$rS_N = ar + ar^2 + \cdots + ar^N + ar^{N+1}$$

Multiplying by $r$ may seem arbitrary, but subtract one line from the other and
everything cancels except the first term of one and the last term of the other.
A long sum collapses into something short. It’s clever, that’s for sure.

$$S_N - rS_N = a - ar^{N+1}$$

$$S_N = \frac{a\left(1 - r^{N+1}\right)}{1 - r}$$

That holds for any $r$ other than 1. Now let $N$ go to infinity. If
$-1 < r < 1$, then $r^{N+1}$ shrinks to 0, and the series converges:

$$\sum_{k=0}^{\infty} ar^k = \lim_{N \to \infty} S_N = \frac{a}{1 - r}$$

If $r$ is 1 or more, or $-1$ or less, the terms never shrink and the series
does not converge. Doing the subtraction on the first $N + 1$ terms, rather than
on the whole infinite series at once, is what makes this a proof: subtracting
one infinite sum from another only means something if both already converge.

**Proof that the area converges.** Everything outside the sum is a constant, so
only the sum matters. Each of its terms is

$$\frac{3 \cdot 4^{i-1}}{9^i} = \frac{3}{9}\left(\frac{4}{9}\right)^{i-1}$$

which is a geometric series with $a = \frac{1}{3}$ and $r = \frac{4}{9}$. Since
$r < 1$, it converges:

$$\sum_{i=1}^{\infty} \frac{1}{3}\left(\frac{4}{9}\right)^{i-1} = \frac{1/3}{1 - 4/9} = \frac{3}{5}$$

So

$$\lim_{n \to \infty} A_n = \frac{\sqrt{3}}{4}s^2\left(1 + \frac{3}{5}\right) = \frac{2\sqrt{3}}{5}s^2$$

The snowflake’s area converges to $\frac{8}{5}$ of the triangle it started
from: about 0.693 when $s = 1$. $\blacksquare$

## The perimeter

At every step all the sides are the same length, so the perimeter is the number
of sides times the length of one. Write $N_n$ for the number of sides after $n$
steps and $\ell_n$ for their length, with $s = 1$:

<div class="sm-gallery sm-diagrams">
<figure class="sm-diagram">
<!-- koch:sides-0 -->
<svg viewBox="0 0 220 230" role="img" aria-label="Step 0: an equilateral triangle.">
<polygon class="sm-d-shape" points="35,163.3 110,33.4 185,163.3"/>
</svg>
<figcaption>n = 0: 3 sides of length 1</figcaption>
</figure>
<figure class="sm-diagram">
<!-- koch:sides-1 -->
<svg viewBox="0 0 220 230" role="img" aria-label="Step 1: the six-pointed star, with the middle third of each original side dashed.">
<polygon class="sm-d-shape" points="35,163.3 60,120 35,76.7 85,76.7 110,33.4 135,76.7 185,76.7 160,120 185,163.3 135,163.3 110,206.6 85,163.3"/>
<line class="sm-d-cut" x1="60" y1="120" x2="85" y2="76.7"/>
<line class="sm-d-cut" x1="135" y1="76.7" x2="160" y2="120"/>
<line class="sm-d-cut" x1="135" y1="163.3" x2="85" y2="163.3"/>
</svg>
<figcaption>n = 1: 4 × 3 sides of length 1/3</figcaption>
</figure>
<figure class="sm-diagram">
<!-- koch:sides-2 -->
<svg viewBox="0 0 220 230" role="img" aria-label="Step 2: the star with a small triangle on each of its twelve sides, the replaced middle thirds dashed.">
<polygon class="sm-d-shape" points="35,163.3 43.3,148.9 35,134.4 51.7,134.4 60,120 51.7,105.6 35,105.6 43.3,91.1 35,76.7 51.7,76.7 60,62.3 68.3,76.7 85,76.7 93.3,62.3 85,47.8 101.7,47.8 110,33.4 118.3,47.8 135,47.8 126.7,62.3 135,76.7 151.7,76.7 160,62.3 168.3,76.7 185,76.7 176.7,91.1 185,105.6 168.3,105.6 160,120 168.3,134.4 185,134.4 176.7,148.9 185,163.3 168.3,163.3 160,177.7 151.7,163.3 135,163.3 126.7,177.7 135,192.2 118.3,192.2 110,206.6 101.7,192.2 85,192.2 93.3,177.7 85,163.3 68.3,163.3 60,177.7 51.7,163.3"/>
<line class="sm-d-cut" x1="43.3" y1="148.9" x2="51.7" y2="134.4"/>
<line class="sm-d-cut" x1="51.7" y1="105.6" x2="43.3" y2="91.1"/>
<line class="sm-d-cut" x1="51.7" y1="76.7" x2="68.3" y2="76.7"/>
<line class="sm-d-cut" x1="93.3" y1="62.3" x2="101.7" y2="47.8"/>
<line class="sm-d-cut" x1="118.3" y1="47.8" x2="126.7" y2="62.3"/>
<line class="sm-d-cut" x1="151.7" y1="76.7" x2="168.3" y2="76.7"/>
<line class="sm-d-cut" x1="176.7" y1="91.1" x2="168.3" y2="105.6"/>
<line class="sm-d-cut" x1="168.3" y1="134.4" x2="176.7" y2="148.9"/>
<line class="sm-d-cut" x1="168.3" y1="163.3" x2="151.7" y2="163.3"/>
<line class="sm-d-cut" x1="126.7" y1="177.7" x2="118.3" y2="192.2"/>
<line class="sm-d-cut" x1="101.7" y1="192.2" x2="93.3" y2="177.7"/>
<line class="sm-d-cut" x1="68.3" y1="163.3" x2="51.7" y2="163.3"/>
</svg>
<figcaption>n = 2: 4 × 4 × 3 sides of length 1/9</figcaption>
</figure>
</div>

Every step turns each side into four, each a third as long:

$$N_n = 3 \cdot 4^n \qquad \ell_n = \left(\frac{1}{3}\right)^n$$

$$P_n = N_n \ell_n = 3 \cdot 4^n \cdot \left(\frac{1}{3}\right)^n = 3\left(\frac{4}{3}\right)^n$$

So what happens to $P_n$ as $n$ goes to infinity? The 3 out front changes
nothing, so the question is what $\left(\frac{4}{3}\right)^n$ does. For that we
need Cauchy sequences.

### Aside: Cauchy sequences

A sequence is Cauchy if its terms eventually all stay as close to one another
as you like. Formally, a sequence $x_n$ is Cauchy if for every $\epsilon > 0$
there is an $N$ such that

$$\left|x_m - x_n\right| < \epsilon \quad \text{for all } m, n > N$$

It is another way of describing convergence: in the real numbers, a sequence is
Cauchy *if and only if* it converges to some $L \in \mathbb{R}$.

That gives us a way in. Assume the perimeter converges. Then it must be Cauchy.
Show that it isn’t, and the assumption was wrong.

**Proof that the perimeter does not converge.** Let $x_n = \left(\frac{4}{3}\right)^n$
and suppose it converges to some $L \in \mathbb{R}$. Then it is Cauchy, so for
$\epsilon = \frac{1}{3}$ there is an $N$ with $\left|x_m - x_n\right| < \frac{1}{3}$
for all $m, n > N$.

Take any $n > N$ and its neighbour, $m = n + 1$. The choice of $\epsilon$ is not
arbitrary here, and neither is the choice of $m$, as you will see:

$$\left|x_{n+1} - x_n\right| = \left(\frac{4}{3}\right)^n\left(\frac{4}{3} - 1\right) = \frac{1}{3}\left(\frac{4}{3}\right)^n$$

For every $n \geq 1$, $\left(\frac{4}{3}\right)^n > 1$, so this gap is more than
$\frac{1}{3}$. No $N$ can work, the sequence is not Cauchy, and so it does not
converge. $\blacksquare$

That shows the perimeter never settles. The same line shows where it goes: every
step adds more than $\frac{1}{3}$, so $x_n > 1 + \frac{n}{3}$, and the
perimeter grows past any number you care to name, larger than $10^{1,000}$, or
$10^{10,000}$, or $10^{100,000}$. All while the area stays under
$\frac{2\sqrt{3}}{5}s^2$.
