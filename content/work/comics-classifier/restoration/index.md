---
title: Restoration of Original Drawings from Comic Book Covers
slug: restoration
date: 2020-05-24
status: published
order: 4
wp_id: 2171
wp_link: "https://seanmacrae.com/restoration-of-original-drawings-from-comic-book-covers/"
wp_excerpt: "In my last write-up on multi-label character classification, I discovered that the model precision was spurious. It wasn’t relying on drawing-related features to classify characters, things like Superman’s “S” or Aquaman’s Trident. Instead, the neural net was keying off non-drawing related entities; things like the series title, publisher logo, or price and on-sale-date inset. The highlighted […]"
wp_categories: [Data Science]
wp_tags: [ComicsNet, fast.ai, Image Restoration, UNET]
source: wordpress-rest-v2
updated: 2026-12-12
summary: "A character classifier that looked accurate turned out to be reading logos and barcodes rather than drawings. Building a network to strip them away."
disclosure: [summary, prose]
mark: ai-assisted
trail: The restoration
---

I trained a network to remove the barcode from a comic book cover and fill in the drawing underneath, and a second one to sharpen and recolor the result. It works as a proof of concept. Barcodes are the only thing it removes so far; logos and titles are next.

## Why the detour

In [the last chapter](/projects/comics-classifier/classification/), I discovered that the classifier’s precision was spurious. It wasn’t using the drawing to classify characters, things like Superman’s “S” or Aquaman’s trident. It was keying off the series title, the publisher logo, and the price and on-sale-date inset.

<figure class="sm-figure-narrow"><img alt="Grad-CAM heat map over Detective Comics #1000: the whole cover glows except the drawing of the Joker, Batman and Robin." src="media/gradcam-detective-1000.webp" width="536" height="790"/></figure>

The highlighted areas are the pixels that activated to correctly classify this image as containing Batman. The model is keying off almost everything except the art!

Given that the goal of this project is machine-generated comic book art, this is not great. In hindsight, it is not at all surprising either. Logos, titles and insets give the most information about who may appear on a cover. A lot of Detective Comics carry the same headshot of Batman’s cape and cowl as an inset, _and it’s always the same; pixel for pixel, cover to cover_. Superman is always on Action Comics, and the Action Comics font and size have been the same _for decades_. These non-drawn features are more correlated with a character’s appearance than the drawings of the character are.

Training a machine to reason about, and eventually create, comic book covers is entirely possible. It will take a detour first, and what may seem like some yak shaving.

## When you come to a fork in the road, take it!

There are three pivots I considered.

**Option 1: Train the learner on a different task**, something _not_ related to the character labels. The dataset, pre-processing and compute environment are already set up, so other than engineering new labels (like genre or era), it’s a couple of lines of code. But the long-term goal is machine-generated comic book art, and characters are central to comic books.

_Option 1 is a small lift with little value._

**Option 2: Scrape together a new dataset.** I already spent months compiling 112K+ images and metadata. Going back down that road feels both premature and like punishment. The value could be high, though, if I had access to something like [ComiXology](https://www.comixology.com/) data and every page of an issue, not just the cover.

_Option 2 is a huge lift with a huge reward._

**Option 3: Remove the non-drawn entities** (like barcodes and insets) from the images. There are many unknowns, but it would make the 112K+ images I already have useful, and I’d get to learn a task I have never trained a model to perform: image restoration.

_Option 3 is a moderate lift with a huge reward._

I want the highest ROI, the option that best balances size against value. That is option 3.

## Photoshop Sans Humans

Whatever I do has to be 100% automated, given the number of images.

The simple version is cropping. If the barcode always falls in the lower left or right of the image, I could write a function that crops it out. The downside is lost pixels. If it were just the barcode, cropping might be the right approach. But the publisher logo, the series title and random snippets of text need to go too, and they appear all over the image, generally along the periphery. I think I would need to crop over half of the pixels (likely more) to remove everything, and that isn’t worth it.

Proven image restoration techniques could remove these entities without giving up pixels. That is what I tried.

## Attempt 1: The Debarcoder

I like to start with a simple task and slowly layer in complexity, instead of trying to solve the whole problem at once. So this research spike does one thing: remove a barcode from a comic book cover. Once the approach works for “debarcoding,” it can be repurposed for other non-drawn entities.

Here are results from an initial debarcoder. In each pair, the original is on the left and the debarcoded image is on the right.

<div class="sm-gallery"><figure><img alt="Action Comics #510, original cover (1980)" height="600" src="media/Action-Comics-Action-Comics-510-Original-1980-05-27-2-2.webp" width="400"/></figure><figure><img alt="Action Comics #510, original cover (1980)" height="600" src="media/Action-Comics-Action-Comics-510-Original-1980-05-27-1.webp" width="400"/></figure></div>

<div class="sm-gallery"><figure><img alt="Green Lantern #16, original cover (2007)" height="600" src="media/Green-Lantern-Green-Lantern-16-Original-2007-01-17-2-1.webp" width="400"/></figure><figure><img alt="Green Lantern #16, original cover (2007)" height="600" src="media/Green-Lantern-Green-Lantern-16-Original-2007-01-17.webp" width="400"/></figure></div>

<div class="sm-gallery"><figure><img alt="Detective Comics #33, original cover (2014)" height="600" src="media/Detective-Comics-Detective-Comics-33-Original-2014-07-09-2.webp" width="400"/></figure><figure><img alt="Detective Comics #33, original cover (2014)" height="600" src="media/Detective-Comics-Detective-Comics-33-Original-2014-07-09-2-1.webp" width="400"/></figure></div>

<div class="sm-gallery"><figure><img alt="Hawkman #30, original cover (2004)" height="600" src="media/Hawkman-Hawkman-30-Original-2004-07-21-2-1.webp" width="400"/></figure><figure><img alt="Hawkman #30, original cover (2004)" height="600" src="media/Hawkman-Hawkman-30-Original-2004-07-21.webp" width="400"/></figure></div>

The area where the barcode used to be is consistently out of focus. Still, the color and even the general shape of what may lie beneath seem reasonable, and on a monochromatic background it works particularly well. Compare the images carefully and you’ll see resolution is lost everywhere, not only where the barcode was. Everything takes on a softer edge.

I’d call this a successful proof of concept for restoring covers to something like their original drawn form.

### An Algorithmic Aside

All of these images went through _the same algorithm_. Nothing bespoke happens for any single image. It’s one model, with one set of learned weights, applied the same way to every image. That makes it 100% automated, as required, and it can be run on any image, barcode or not, comic book or not. I suspect it wouldn’t work well on a non-comic image, because it was trained on comic book data.

## The Nuts & Bolts

### Model Definition

Before any coding, I researched image restoration techniques and came across [UNETs](https://arxiv.org/abs/1505.04597). The UNET is a fully convolutional neural net (no fully connected layers) that maps an input image to an output image by first downsampling, then upsampling. Unlike many other neural nets, its output is not a class label or a number. It is a wholly new image.

<figure class="sm-diagram sm-chart">
<!-- comicsnet:unet -->
<svg viewBox="0 0 640 424" role="img" aria-label="The U-Net. On the left, the image shrinks from 572 to 28 pixels square through pairs of 3 by 3 convolutions and 2 by 2 max pools, while the channels grow from 64 to 1,024. On the right, up-convolutions grow it back to 388 pixels square and the channels fall to 64; at each level the left side's feature maps are copied across and joined to the right side's. Numbers over each bar are channels; the numbers beside each row are its width in pixels.">
<defs><marker id="cn-tip2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path class="sm-d-tip" d="M0,0 L10,5 L0,10 z"/></marker></defs>
<rect class="sm-d-box" x="70" y="40" width="4.6" height="50"/>
<text class="sm-d-label" x="72.3" y="101" font-size="9" text-anchor="middle">1</text>
<rect class="sm-d-box" x="87.6" y="40" width="9" height="50"/>
<text class="sm-d-label" x="92.1" y="101" font-size="9" text-anchor="middle">64</text>
<line class="sm-d-line" x1="75.6" y1="65.0" x2="86.6" y2="65.0" marker-end="url(#cn-tip2)"/>
<rect class="sm-d-box" x="109.6" y="40" width="9" height="50"/>
<text class="sm-d-label" x="114.1" y="101" font-size="9" text-anchor="middle">64</text>
<line class="sm-d-line" x1="97.6" y1="65.0" x2="108.6" y2="65.0" marker-end="url(#cn-tip2)"/>
<text class="sm-d-label" x="64" y="68" font-size="9" text-anchor="end">572²</text>
<rect class="sm-d-box" x="109.6" y="116" width="9" height="44"/>
<text class="sm-d-label" x="114.1" y="171" font-size="9" text-anchor="middle">64</text>
<rect class="sm-d-box" x="131.6" y="116" width="11.1" height="44"/>
<text class="sm-d-label" x="137.2" y="171" font-size="9" text-anchor="middle">128</text>
<line class="sm-d-line" x1="119.6" y1="138.0" x2="130.6" y2="138.0" marker-end="url(#cn-tip2)"/>
<rect class="sm-d-box" x="155.7" y="116" width="11.1" height="44"/>
<text class="sm-d-label" x="161.2" y="171" font-size="9" text-anchor="middle">128</text>
<line class="sm-d-line" x1="143.7" y1="138.0" x2="154.7" y2="138.0" marker-end="url(#cn-tip2)"/>
<text class="sm-d-label" x="103.6" y="141" font-size="9" text-anchor="end">284²</text>
<rect class="sm-d-box" x="155.7" y="192" width="11.1" height="38"/>
<text class="sm-d-label" x="161.2" y="241" font-size="9" text-anchor="middle">128</text>
<rect class="sm-d-box" x="179.8" y="192" width="14" height="38"/>
<text class="sm-d-label" x="186.8" y="241" font-size="9" text-anchor="middle">256</text>
<line class="sm-d-line" x1="167.8" y1="211.0" x2="178.8" y2="211.0" marker-end="url(#cn-tip2)"/>
<rect class="sm-d-box" x="206.8" y="192" width="14" height="38"/>
<text class="sm-d-label" x="213.8" y="241" font-size="9" text-anchor="middle">256</text>
<line class="sm-d-line" x1="194.8" y1="211.0" x2="205.8" y2="211.0" marker-end="url(#cn-tip2)"/>
<text class="sm-d-label" x="149.7" y="214" font-size="9" text-anchor="end">140²</text>
<rect class="sm-d-box" x="206.8" y="268" width="14" height="32"/>
<text class="sm-d-label" x="213.8" y="311" font-size="9" text-anchor="middle">256</text>
<rect class="sm-d-box" x="233.8" y="268" width="18.1" height="32"/>
<text class="sm-d-label" x="242.8" y="311" font-size="9" text-anchor="middle">512</text>
<line class="sm-d-line" x1="221.8" y1="284.0" x2="232.8" y2="284.0" marker-end="url(#cn-tip2)"/>
<rect class="sm-d-box" x="264.9" y="268" width="18.1" height="32"/>
<text class="sm-d-label" x="274" y="311" font-size="9" text-anchor="middle">512</text>
<line class="sm-d-line" x1="252.9" y1="284.0" x2="263.9" y2="284.0" marker-end="url(#cn-tip2)"/>
<text class="sm-d-label" x="200.8" y="287" font-size="9" text-anchor="end">68²</text>
<rect class="sm-d-box" x="264.9" y="344" width="18.1" height="26"/>
<text class="sm-d-label" x="274" y="381" font-size="9" text-anchor="middle">512</text>
<rect class="sm-d-box" x="296.1" y="344" width="24" height="26"/>
<text class="sm-d-label" x="308.1" y="381" font-size="9" text-anchor="middle">1,024</text>
<line class="sm-d-line" x1="284.1" y1="357.0" x2="295.1" y2="357.0" marker-end="url(#cn-tip2)"/>
<rect class="sm-d-box" x="333.1" y="344" width="24" height="26"/>
<text class="sm-d-label" x="345.1" y="381" font-size="9" text-anchor="middle">1,024</text>
<line class="sm-d-line" x1="321.1" y1="357.0" x2="332.1" y2="357.0" marker-end="url(#cn-tip2)"/>
<text class="sm-d-label" x="258.9" y="360" font-size="9" text-anchor="end">32²</text>
<line class="sm-d-down" x1="112.6" y1="105" x2="112.6" y2="114" marker-end="url(#cn-tip2)"/>
<line class="sm-d-down" x1="158.7" y1="175" x2="158.7" y2="190" marker-end="url(#cn-tip2)"/>
<line class="sm-d-down" x1="209.8" y1="245" x2="209.8" y2="266" marker-end="url(#cn-tip2)"/>
<line class="sm-d-down" x1="267.9" y1="315" x2="267.9" y2="342" marker-end="url(#cn-tip2)"/>
<rect class="sm-d-box" x="333.1" y="268" width="24" height="32"/>
<text class="sm-d-label" x="345.1" y="311" font-size="9" text-anchor="middle">1,024</text>
<rect class="sm-d-box" x="370.1" y="268" width="18.1" height="32"/>
<text class="sm-d-label" x="379.1" y="311" font-size="9" text-anchor="middle">512</text>
<line class="sm-d-line" x1="358.1" y1="284.0" x2="369.1" y2="284.0" marker-end="url(#cn-tip2)"/>
<rect class="sm-d-box" x="401.2" y="268" width="18.1" height="32"/>
<text class="sm-d-label" x="410.3" y="311" font-size="9" text-anchor="middle">512</text>
<line class="sm-d-line" x1="389.2" y1="284.0" x2="400.2" y2="284.0" marker-end="url(#cn-tip2)"/>
<line class="sm-d-up" x1="336.1" y1="342" x2="336.1" y2="315" marker-end="url(#cn-tip2)"/>
<text class="sm-d-label" x="425.3" y="287" font-size="9" text-anchor="start">52²</text>
<rect class="sm-d-box" x="401.2" y="192" width="18.1" height="38"/>
<text class="sm-d-label" x="410.3" y="241" font-size="9" text-anchor="middle">512</text>
<rect class="sm-d-box" x="432.3" y="192" width="14" height="38"/>
<text class="sm-d-label" x="439.3" y="241" font-size="9" text-anchor="middle">256</text>
<line class="sm-d-line" x1="420.3" y1="211.0" x2="431.3" y2="211.0" marker-end="url(#cn-tip2)"/>
<rect class="sm-d-box" x="459.3" y="192" width="14" height="38"/>
<text class="sm-d-label" x="466.3" y="241" font-size="9" text-anchor="middle">256</text>
<line class="sm-d-line" x1="447.3" y1="211.0" x2="458.3" y2="211.0" marker-end="url(#cn-tip2)"/>
<line class="sm-d-up" x1="404.2" y1="266" x2="404.2" y2="245" marker-end="url(#cn-tip2)"/>
<text class="sm-d-label" x="479.3" y="214" font-size="9" text-anchor="start">100²</text>
<rect class="sm-d-box" x="459.3" y="116" width="14" height="44"/>
<text class="sm-d-label" x="466.3" y="171" font-size="9" text-anchor="middle">256</text>
<rect class="sm-d-box" x="486.3" y="116" width="11.1" height="44"/>
<text class="sm-d-label" x="491.9" y="171" font-size="9" text-anchor="middle">128</text>
<line class="sm-d-line" x1="474.3" y1="138.0" x2="485.3" y2="138.0" marker-end="url(#cn-tip2)"/>
<rect class="sm-d-box" x="510.4" y="116" width="11.1" height="44"/>
<text class="sm-d-label" x="515.9" y="171" font-size="9" text-anchor="middle">128</text>
<line class="sm-d-line" x1="498.4" y1="138.0" x2="509.4" y2="138.0" marker-end="url(#cn-tip2)"/>
<line class="sm-d-up" x1="462.3" y1="190" x2="462.3" y2="175" marker-end="url(#cn-tip2)"/>
<text class="sm-d-label" x="527.5" y="141" font-size="9" text-anchor="start">196²</text>
<rect class="sm-d-box" x="510.4" y="40" width="11.1" height="50"/>
<text class="sm-d-label" x="515.9" y="101" font-size="9" text-anchor="middle">128</text>
<rect class="sm-d-box" x="534.5" y="40" width="9" height="50"/>
<text class="sm-d-label" x="539" y="101" font-size="9" text-anchor="middle">64</text>
<line class="sm-d-line" x1="522.5" y1="65.0" x2="533.5" y2="65.0" marker-end="url(#cn-tip2)"/>
<rect class="sm-d-box" x="556.5" y="40" width="9" height="50"/>
<text class="sm-d-label" x="561" y="101" font-size="9" text-anchor="middle">64</text>
<line class="sm-d-line" x1="544.5" y1="65.0" x2="555.5" y2="65.0" marker-end="url(#cn-tip2)"/>
<line class="sm-d-up" x1="513.4" y1="114" x2="513.4" y2="105" marker-end="url(#cn-tip2)"/>
<text class="sm-d-label" x="593.5" y="68" font-size="9" text-anchor="start">388²</text>
<line class="sm-d-line" x1="121.6" y1="65" x2="507.4" y2="65" stroke-dasharray="2 3" marker-end="url(#cn-tip2)"/>
<line class="sm-d-line" x1="169.8" y1="138" x2="456.3" y2="138" stroke-dasharray="2 3" marker-end="url(#cn-tip2)"/>
<line class="sm-d-line" x1="223.8" y1="211" x2="398.2" y2="211" stroke-dasharray="2 3" marker-end="url(#cn-tip2)"/>
<line class="sm-d-line" x1="286.1" y1="284" x2="330.1" y2="284" stroke-dasharray="2 3" marker-end="url(#cn-tip2)"/>
<line class="sm-d-line" x1="567.5" y1="65.0" x2="587.5" y2="65.0" marker-end="url(#cn-tip2)"/>
<text class="sm-d-label" x="577.5" y="32" font-size="10" text-anchor="middle">output</text>
<text class="sm-d-label" x="70" y="32" font-size="10" text-anchor="start">input</text>
<line class="sm-d-line" x1="40" y1="410" x2="62" y2="410"/>
<text class="sm-d-label" x="68" y="414" font-size="11" text-anchor="start">3×3 convolution</text>
<line class="sm-d-down" x1="190" y1="410" x2="212" y2="410"/>
<text class="sm-d-label" x="218" y="414" font-size="11" text-anchor="start">2×2 max pool</text>
<line class="sm-d-up" x1="340" y1="410" x2="362" y2="410"/>
<text class="sm-d-label" x="368" y="414" font-size="11" text-anchor="start">2×2 up-convolution</text>
<line class="sm-d-line" x1="490" y1="410" x2="512" y2="410" stroke-dasharray="2 3"/>
<text class="sm-d-label" x="518" y="414" font-size="11" text-anchor="start">copy across</text>
</svg>
<figcaption>The U-Net, redrawn from Ronneberger, Fischer and Brox (2015) with its sizes.</figcaption>
</figure>

Downsampling shrinks the image through consecutive convolution and max-pooling operations. As the image gets smaller, the number of convolution channels increases, a typical pattern in CNNs that helps the model understand _what_ is in an image. That understanding comes at the cost of locality, or _where_ something is.

Upsampling restores location. It uses a process known as [transposed convolution](https://medium.com/activating-robotic-minds/up-sampling-with-transposed-convolution-9ae4f2df52d0). In a convolution, you map many pixels to one, so to go backward you map one pixel to many. There are many possible solutions in that direction, and the learnable parameters work to find the most workable one.

### The Dataset

I trained a UNET to go from an image with barcodes to the same image without them. I didn’t have two datasets configured like that, so I made them:

1. Crop the barcode out of every image by removing the bottom part of the picture. Most barcodes sit in the lower left or right, so this was straightforward.
2. Screen-cap two dozen barcodes from random covers.
3. Paste arbitrary barcodes, with random rotation, over the cropped images.

<figure class="sm-gallery-fig"><div class="sm-gallery"><figure><img alt="Green Lantern #164, original cover (2003)" height="480" src="media/Green-Lantern-Green-Lantern-164-Original-2003-05-14-1.webp" width="400"/></figure><figure><img alt="Detective Comics #33, original cover (2014)" height="480" src="media/Detective-Comics-Detective-Comics-33-Original-2014-07-09-1.webp" width="400"/></figure><figure><img alt="Injustice vs. Masters of the Universe #2, original cover (2018)" height="480" src="media/Injustice-vs.-Masters-of-the-Universe-Injustice-vs.-Masters-of-the-Universe-2-Original-2018-08-15.webp" width="400"/></figure><figure><img alt="Green Lantern #49, neal adams variant cover (2016)" height="480" src="media/Green-Lantern-Green-Lantern-49-Neal-Adams-Variant-2016-02-03.webp" width="400"/></figure><figure><img alt="Detective Comics #35, cliff chiang variant cover cover (2014)" height="480" src="media/Detective-Comics-Detective-Comics-35-Cliff-Chiang-Variant-Cover-2014-10-01.webp" width="400"/></figure><figure><img alt="Action Comics #510, original cover (1980)" height="480" src="media/Action-Comics-Action-Comics-510-Original-1980-05-27-3.webp" width="400"/></figure></div><figcaption>Each of the above images is an input in the UNET. Each input has a corresponding target, which is the same image without barcodes. The model will attempt to map the input to the target image.</figcaption></figure>

### Model Training

I used [fastai](https://www.fast.ai/) to load a UNET quickly. There are times when fastai is so good at what it does, it feels like cheating. For a first pass, where the goal is to show the approach is feasible and build intuition for model choice and hyperparameters, that’s OK. Moving forward, I’d want to inspect and tweak the UNET in the fastai library and customize it for this task.

Due to memory constraints, I resized the images to 200 x 300 and used a batch size of 32. I set the learning rate with fastai’s handy learning rate finder and trained for ten epochs.

| Epoch | Train loss | Valid loss | Time |
|--:|--:|--:|--:|
| 0 | 0.456586 | 0.443290 | 04:10 |
| 1 | 0.418201 | 0.412821 | 04:07 |
| 2 | 0.408808 | 0.401137 | 04:07 |
| 3 | 0.395104 | 0.397912 | 04:07 |
| 4 | 0.393539 | 0.394097 | 04:08 |
| 5 | 0.390271 | 0.392835 | 04:07 |
| 6 | 0.389064 | 0.393468 | 04:08 |
| 7 | 0.387193 | 0.390400 | 04:08 |
| 8 | 0.375428 | 0.387582 | 04:08 |
| 9 | 0.376051 | 0.387029 | 04:08 |

Excellent! It’s definitely learning something! I then trained for five more epochs at a lower learning rate.

| Epoch | Train loss | Valid loss | Time |
|--:|--:|--:|--:|
| 0 | 0.378109 | 0.388310 | 04:20 |
| 1 | 0.372489 | 0.388344 | 04:20 |
| 2 | 0.372875 | 0.387135 | 04:20 |
| 3 | 0.370693 | 0.387328 | 04:20 |
| 4 | 0.368503 | 0.387504 | 04:20 |

This looks about as good as it’s going to get. Here’s what the model learned, comparing the input to the predicted and actual images.

<div class="sm-gallery sm-cols-3"><p class="sm-col-head">Input</p><p class="sm-col-head">Prediction</p><p class="sm-col-head">Actual</p><figure><img alt="JLA cover, input" src="media/debarcoder-1-input.webp" width="277" height="413"/></figure><figure><img alt="JLA cover, prediction" src="media/debarcoder-1-prediction.webp" width="277" height="413"/></figure><figure><img alt="JLA cover, actual" src="media/debarcoder-1-actual.webp" width="277" height="413"/></figure><figure><img alt="Justice League cover, input" src="media/debarcoder-2-input.webp" width="277" height="413"/></figure><figure><img alt="Justice League cover, prediction" src="media/debarcoder-2-prediction.webp" width="277" height="413"/></figure><figure><img alt="Justice League cover, actual" src="media/debarcoder-2-actual.webp" width="277" height="413"/></figure><figure><img alt="Wonder Woman cover, input" src="media/debarcoder-3-input.webp" width="277" height="413"/></figure><figure><img alt="Wonder Woman cover, prediction" src="media/debarcoder-3-prediction.webp" width="277" height="413"/></figure><figure><img alt="Wonder Woman cover, actual" src="media/debarcoder-3-actual.webp" width="277" height="413"/></figure></div>

Comparing prediction to actual, the model is doing OK. It looks like somebody spilled water on an ink drawing and blotted it up. But this task would be tricky even for a human. Artistic ability aside, if somebody handed you a cover with barcodes pasted over it, you would struggle to recreate what’s underneath, depending on where they fall.

The model reflects that pretty well:

- On a monochromatic background, it does just fine.
- Across a straight line, it does an OK job stitching the line back together.
- On a person’s face, like the Wonder Woman image above, the best it can do is return a skin-colored blob.

From an optimization standpoint, the blob is the right answer. Nobody could know what kind of face is under the barcode without peeking. It could be smiling, angry, or have any combination of eyes, nose, mouth and facial hair.

Now, notice that the prediction is discolored! It’s also been downsampled to 200 x 300 (a choice I made). So the barcode has been replaced with a smudge, and the image is blurry and discolored. Not ideal, but that’s OK, I can just train another model to fix it!

## The High-Reser

The debarcoder kind of works, but its output is lower resolution and discolored. The second model upsamples that image back to 400 x 600 and recolors it, using a similar UNET architecture.

At the larger image size, I could only train with a batch size of 1 on my hardware. That is Stochastic Gradient Descent (SGD): the weights are updated once for every image, and each image is selected at random, hence _stochastic_. SGD is _noisy_ for that reason. The noise can help move the loss out of local minimums, and it can also keep it from converging to a global minimum. Just something to keep in mind when training this way.

Here’s an example of the training data. We want to go from the image on the left, 200 x 300 and discolored, to the image on the right, 400 x 600 and accurately colored.

<div class="sm-gallery sm-cols-2"><p class="sm-col-head">Input</p><p class="sm-col-head">Target</p><figure><img alt="Action Comics, The Shrinking Superman, discolored input" src="media/highreser-pair-1-input.webp" width="403" height="600"/></figure><figure><img alt="Action Comics, The Shrinking Superman, target" src="media/highreser-pair-1-target.webp" width="402" height="600"/></figure><figure><img alt="Detective Comics, discolored input" src="media/highreser-pair-2-input.webp" width="403" height="600"/></figure><figure><img alt="Detective Comics, target" src="media/highreser-pair-2-target.webp" width="402" height="600"/></figure></div>

I trained it for 10 epochs initially, and it’s definitely learning something.

| Epoch | Train loss | Valid loss | Time |
|--:|--:|--:|--:|
| 0 | 0.166625 | 0.163988 | 22:39 |
| 1 | 0.163967 | 0.153139 | 22:56 |
| 2 | 0.152010 | 0.149810 | 22:57 |
| 3 | 0.145177 | 0.150252 | 23:00 |
| 4 | 0.141297 | 0.145592 | 23:01 |
| 5 | 0.136942 | 0.139332 | 23:02 |
| 6 | 0.145647 | 0.141893 | 23:02 |
| 7 | 0.131482 | 0.131824 | 23:04 |
| 8 | 0.129537 | 0.128567 | 23:04 |
| 9 | 0.120155 | 0.122526 | 23:05 |

Comparing the input to the predicted and actual images shows promise! The color looks much better. The lines are not perfect, and some fine detail won’t be recovered, but it’s much better than what came out of the debarcoder.

<div class="sm-gallery sm-cols-3"><p class="sm-col-head">Input</p><p class="sm-col-head">Prediction</p><p class="sm-col-head">Actual</p><figure><img alt="JLA cover, input" src="media/highreser-1-input.webp" width="292" height="437"/></figure><figure><img alt="JLA cover, prediction" src="media/highreser-1-prediction.webp" width="292" height="437"/></figure><figure><img alt="JLA cover, actual" src="media/highreser-1-actual.webp" width="292" height="437"/></figure><figure><img alt="Justice League cover, input" src="media/highreser-2-input.webp" width="292" height="437"/></figure><figure><img alt="Justice League cover, prediction" src="media/highreser-2-prediction.webp" width="292" height="437"/></figure><figure><img alt="Justice League cover, actual" src="media/highreser-2-actual.webp" width="292" height="437"/></figure></div>

### Model Evaluation

This kind of research is challenging to evaluate. Loss metrics on pixel-level accuracy aren’t super helpful, mainly because there is no baseline. For the time being, there isn’t a great way to assess how well this learner removes barcodes other than by eyeballing it.

Because this model will feed other models, I may be able to measure it by the boost it gives to downstream models that are more straightforward to evaluate.

## Next Steps!

1. Develop a pattern to remove all entities from a cover.
2. Finetune the high-reser to be even better.
