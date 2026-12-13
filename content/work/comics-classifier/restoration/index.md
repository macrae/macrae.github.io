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
summary: "A character classifier that looked accurate turned out to be reading logos and barcodes rather than drawings. Building a network to strip them away."
disclosure: [summary, prose]
mark: ai-assisted
trail: The restoration
---

I trained a network to remove the barcode from a comic book cover and fill in the drawing underneath, and a second one to sharpen and recolor the result. It works as a proof of concept. Barcodes are the only thing it removes so far; logos and titles are next.

## Why the detour

In [the last chapter](/pieces/comics-classifier/classification/), I discovered that the classifier’s precision was spurious. It wasn’t using the drawing to classify characters, things like Superman’s “S” or Aquaman’s trident. It was keying off the series title, the publisher logo, and the price and on-sale-date inset.

![](media/Screen-Shot-2020-05-13-at-9.50.14-PM-2.webp)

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

![](media/Screen-Shot-2020-05-17-at-7.24.27-PM.webp)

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

![](media/Screen-Shot-2020-05-17-at-9.04.25-PM.webp)

Excellent! It’s definitely learning something! I then trained for five more epochs at a lower learning rate.

![](media/Screen-Shot-2020-05-17-at-9.04.43-PM.webp)

This looks about as good as it’s going to get. Here’s what the model learned, comparing the input to the predicted and actual images.

#### Input / Prediction / Actual

![](media/Screen-Shot-2020-05-17-at-9.02.39-PM.webp)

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

Here’s an example of the training data. We want to go from the image on the right, 200 x 300 and discolored, to the image on the left, 400 x 600 and accurately colored.

![](media/Screen-Shot-2020-05-17-at-9.05.50-PM.webp)

I trained it for 10 epochs initially, and it’s definitely learning something.

![](media/Screen-Shot-2020-05-17-at-9.06.09-PM.webp)

Comparing the input to the predicted and actual images shows promise! The color looks much better. The lines are not perfect, and some fine detail won’t be recovered, but it’s much better than what came out of the debarcoder.

### Input / Prediction / Actual

![](media/Screen-Shot-2020-05-17-at-9.07.08-PM.webp)

### Model Evaluation

This kind of research is challenging to evaluate. Loss metrics on pixel-level accuracy aren’t super helpful, mainly because there is no baseline. For the time being, there isn’t a great way to assess how well this learner removes barcodes other than by eyeballing it.

Because this model will feed other models, I may be able to measure it by the boost it gives to downstream models that are more straightforward to evaluate.

## Next Steps!

1. Develop a pattern to remove all entities from a cover.
2. Finetune the high-reser to be even better.
