---
title: Comic Book Character Classification
slug: classification
date: 2020-05-01
status: published
order: 3
wp_id: 2056
wp_link: "https://seanmacrae.com/classification-of-characters-on-comic-book-covers/"
wp_excerpt: "To hone my understanding of deep learning, and because I think it would be awesome, I’ve had a goal to use neural nets to reason about comic books. Things like classifying characters in a drawing, describing the action sequence of panels, or reading and writing a comic book, are not impossible tasks for a machine […]"
wp_categories: [Data Science]
wp_tags: [ComicsNet, fast.ai, Multilabel Classification, ResNet]
source: wordpress-rest-v2
updated: 2020-05-24
summary: "112,000 comic covers scraped from the Grand Comics Database, and a multi-label classifier for the characters drawn on them."
disclosure: [summary, prose]
mark: ai-assisted
trail: The classifier
---

I trained a network to name the Justice League characters on a comic book cover. It reported 95% accuracy, and it got there by reading the barcode, the publisher logo and the series title instead of the drawing. This chapter covers the dataset, the model, and how I found that out.

To hone my understanding of deep learning, and because I think it would be awesome, I’ve had a goal to use neural nets to reason about comic books. Classifying characters in a drawing, describing the action across panels, even reading and writing a comic book: none of these are impossible for a machine nowadays. Sure, I could have chosen a more manageable project. But I learn best when invested in the material, and there is no better project for a person who rarely misses the Wednesday drop at the comic shop.

## Eighty-percent of Data Science Is

As always, before I get to do any fun data science, I have to procure a dataset that can support the task. For a new task, like reasoning about comic books, that can be a real grind.

I spent a couple of months developing (but mostly debugging) a web-scraper to pull covers and metadata from [The Grand Comics Database](https://www.comics.org/). Eventually I had a battle-hardened Python script that could traverse the site and pull down thousands of issues with the push of a button. The scraper has [its own chapter](/pieces/comics-classifier/scraping/).

## Meanwhile, back at the Hall of Justice…

Several months later, after running the scraper across the majority of publishers in the industry, I had 112K+ issues with cover images and metadata.

The metadata is rich. Everything from the paper stock to the binding, the number of pages and the on-sale date is there. What interests me most are the fields about the cover image, the ones prefixed with `cover_`. Each could be a highly informative label for a supervised task on the cover.

![](media/Screen-Shot-2020-05-12-at-10.20.04-PM.webp)

There are 79K issues with a non-empty `cover_characters` field, which says who is drawn on the cover. There is also the artist (`cover_pencils`, `cover_inks` and `cover_colors`), `cover_genre` and `cover_synopsis`. Here’s one record with some of its metadata.

![](media/Screen-Shot-2020-05-15-at-6.29.52-PM.webp)

```text
Pencils: Mark Buckingham
Colors: Mark Buckingham
Colors: ?

Characters: ['Strange', 'The Brilliant One']

Synopsis: Strange searches for the next piece of Earth Magic, the Corel Crab, in the cave of The Brilliant One a Leviathan near Namor's Aquaria. On land, Salomé gives us a brief glimpse of her new servant, Wong!
```

## Designing an ML Task

Next, I need to design a task and train a learner. My intuition is that `cover_characters` carries one of the strongest signals in the metadata. I started there, and not with `cover_pencils`, `genre` or `synopsis`, for two reasons.

**Characters look different; artists often don’t.** It seems more feasible to tell Superman from Batman in a drawing than to tell whether Dan DeCarlo or Curt Swan drew it. Many artists, especially of the same era, share qualities in their work. Superman is distinct from Batman in very consistent ways.

**Characters have more examples.** The most frequent artist is Gil Kane, with 1,095 covers, followed by Jack Kirby with 1,074. The most frequent character is Batman, on 5,263 covers, followed by Archie with 4,427.

<figure><img alt="The distribution of Character labels is more robust than other metadata labels." height="395" src="media/Screen-Shot-2020-05-17-at-10.01.55-AM.webp" width="512"/><figcaption>The distribution of Character labels is more robust than other metadata labels.</figcaption></figure>

## The Multiverse

Which characters, then? There are 31K unique characters in the dataset and the distribution is _very_ long-tail. Training a learner to classify all of them is not feasible.

It helps to know that in comics, many characters coexist in the same universe. Archie Andrews, Jughead Jones, Betty Cooper and Veronica Lodge all appear in “Archie.” Betty and Veronica also have their own series, aptly named “Betty and Veronica,” which Archie, Jughead and a slew of tertiary characters inhabit. This goes double for Marvel and DC. Both publishers have grown their worlds into all-encompassing universes where Wonder Woman teams up with Detective Chimp, Man-Bat, Swamp Thing and Zatanna to wage war with the mystic arts. Marvel’s Civil War arc is one of the best-known slugfests, with some covers packing dozens of characters into a single frame to let buyers know which book to pick up that week.

<div class="sm-gallery"><figure><img alt="" height="524" src="media/jl_dark_3.webp" width="349"/></figure><figure><img alt="" height="1280" src="media/2945058-www.webp" width="846"/></figure></div>

Characters co-occur because of one-shots, team-ups and cross-over events. None of that is explicit in the metadata I scraped, so once again it was back to the data grind. Fortunately, the good folks who update The Grand Comics Database often include team information in the `cover_characters` label. It took more regex than I typically enjoy (which is none), but I was able to parse out team names.

Teams matter because a training set of characters who frequently appear together forces the learner to discern the physical traits of each one.

This is the number of cover images and character labels for each team.

| Group | # Images | # Labels |
|---|---|---|
| Justice League | 12,445 | 16 |
| Avengers | 7,186 | 16 |
| Spider-Man | 6,231 | 25 |
| X-Men | 5,589 | 30 |
| Archies | 5,550 | 23 |
| Teen Titans | 3,557 | 14 |
| Fantastic Four | 2,897 | 6 |
| Defenders | 2,023 | 10 |
| Legion of Super-Heroes | 1,298 | 23 |
| Justice Society of America | 1,291 | 12 |
| Suicide Squad | 971 | 8 |
| Inhumans | 548 | 6 |
| Guardians of the Galaxy | 378 | 5 |
| New Gods | 338 | 7 |
| Lantern Corps | 805 | 20 |
| Doom Patrol | 188 | 10 |

I included characters who aren’t on a team but frequently appear alongside its members: Lois Lane, Namor, The Joker, Black Canary and so on. Also, Spider-Man isn’t a “team.” I just threw all of the Spider-People (Spider-Man \[Peter Parker\], Spider-Man \[Miles Morales\], Spider-Woman, Spider-Gwen, etc.) into one group, because, why not?

The [Justice League](https://en.wikipedia.org/wiki/Justice_League) characters have the most cover images, so I started there.

## Multi-label Character Classification

### The Dataset

The Justice League dataset contains 12,445 images at 400 x 600 resolution. There are 16 character labels, and an image can have more than one. This is a multi-label task: classify $n$ of $m$ possible labels, where $1 <= n <= m$. A cover may contain only Superman, only Batman, or both.

![](media/Screen-Shot-2020-05-16-at-10.46.00-AM-2.webp)

```text
Train: LabelList (9956 items)
x: ImageList
Image (3, 300, 200),Image (3, 300, 200),Image (3, 300, 200),Image (3, 300, 200),Image (3, 300, 200)
y: MultiCategoryList
Green Arrow Oliver Queen,Wonder Woman Diana Prince,Batman Bruce Wayne,Batman Bruce Wayne,Flash Barry Allen
Path: /content/justice_league;

Valid: LabelList (2488 items)
x: ImageList
Image (3, 300, 200),Image (3, 300, 200),Image (3, 300, 200),Image (3, 300, 200),Image (3, 300, 200)
y: MultiCategoryList
Flash Barry Allen;Cyborg Victor Stone,Wonder Woman Diana Prince,Batman Bruce Wayne,Batman Bruce Wayne,Batman Bruce Wayne
Path: /content/justice_league;
```

There are a lot of Batman and Superman images in that preview. Given the distribution of labels, this is not surprising, and I need to be sensitive to the imbalance when evaluating the model.

| Character | # Images |
|---|---|
| Batman \[Bruce Wayne\] | 4,939 |
| Superman \[Clark Kent/ Kal-El\] | 4,062 |
| Wonder Woman \[Diana Prince\] | 1,806 |
| Flash \[Barry Allen\] | 1,472 |
| Green Lantern \[Hal Jordan\] | 1,024 |
| Green Arrow \[Oliver Queen\] | 727 |
| Aquaman \[Arthur Curry\] | 677 |
| Hawkman \[Katar Hol/ Carter Hall\] | 649 |
| Catwoman \[Selina Kyle\] | 579 |
| Lois Lane | 533 |
| Martian Manhunter \[J’onn J’onzz\] | 489 |
| Joker | 452 |
| Black Canary \[Dinah Laurel Lance\] | 442 |
| Cyborg \[Victor Stone\] | 417 |
| Jimmy Olsen | 284 |
| Hawkgirl \[Shayera Thal\] | 209 |

In hindsight, this dataset is flawed for a first attempt. The classes are way too imbalanced. If I could go back and reconfigure it (which I will in a future research spike), I’d limit the labels to the top 3, maybe 5.

### Model Definition

A lot of the success in deep learning on images is attributed to deeper networks. The first CNN to outperform standard machine learning with hand-tuned features was AlexNet, in 2012, with 8 layers. Today’s CNNs have 3 to 12 times as many. The intuition is that early layers learn the building blocks of later ones. The first layers learn to see vertical and horizontal edges. The following layers learn geometric shapes like squares and diamonds. Eventually, layers can see features like people’s eyes and cat ears.

Depth brings a problem with how weights get updated. All those chain-rule updates cause the gradient to vanish over the distance between the loss function and the input layer, and when the gradient shrinks to zero, no learning occurs.

<figure><img alt="Resnet34 Arcitecture" height="240" src="media/The-architecture-of-Residual-Attention-U-Net-ResNet34-pre-trained-on-the-ImageNet-is.webp" width="850"/><figcaption>Resnet34 Arcitecture</figcaption></figure>

The novel design element of a ResNet is the skip connection. It lets the gradient flow backward more readily, acting as a kind of gate that lets information through the entire network. It’s a simple idea, and it is what makes very deep networks trainable.

### Model Training

Due to memory constraints, I resized the images to 200 x 300 with a batch size of 32. To keep the original resolution I could reduce the batch size to 16 or 8, but for now this is fine. I used the fastai learning rate finder and trained for eight epochs at what seemed like a reasonable learning rate.

![](media/Screen-Shot-2020-05-16-at-10.50.04-AM.webp)

![](media/Screen-Shot-2020-05-16-at-10.49.50-AM.webp)

After 8 epochs, the validation loss and accuracy start to flatten out. Against the 2,488 covers in the validation set, I have 95% accuracy and an fbeta score of 0.81. The fbeta is like an f1 score: a weighted average of precision and recall.

I ran 3 more epochs at a lower learning rate to see if I could fine-tune it any further.

![](media/Screen-Shot-2020-05-16-at-10.50.41-AM.webp)

![](media/Screen-Shot-2020-05-16-at-10.50.30-AM.webp)

The validation loss and accuracy get worse as the training loss improves. That is a sign of overfitting to the training set, so I’ll call it a day.

### Model Evaluation

The training metrics could lead me to feel good about this model, but the classes are severely imbalanced, so I need to assess performance for each character label.

<div class="sm-gallery"><figure><img alt="" height="300" src="media/Screen-Shot-2020-05-13-at-12.58.50-PM.webp" width="300"/></figure><figure><img alt="" height="300" src="media/Screen-Shot-2020-05-13-at-1.00.43-PM.webp" width="300"/></figure><figure><img alt="" height="300" src="media/Screen-Shot-2020-05-13-at-12.57.03-PM.webp" width="300"/></figure><figure><img alt="" height="300" src="media/Screen-Shot-2020-05-13-at-12.58.05-PM.webp" width="300"/></figure><figure><img alt="" height="300" src="media/Screen-Shot-2020-05-13-at-12.57.30-PM.webp" width="300"/></figure><figure><img alt="" height="300" src="media/Screen-Shot-2020-05-13-at-12.56.50-PM.webp" width="300"/></figure></div>

Overall, _the precision is garbage_. What’s boosting the accuracy and fbeta score is the true-negative rate, the upper left quadrant of each confusion matrix. The model is much better at determining that a character is _not_ in an image than that they _are_. Because so many characters appear so infrequently, even a naive model that always guessed _does not appear_ would post a favorable-looking accuracy and fbeta score.

## What is the Model Looking at?

Using the Gradient-weighted Class Activation Mapping (Grad-CAM) implementation in fastai, I visualized what the trained model is “seeing.”

<figure class="sm-gallery-fig"><div class="sm-gallery"><figure><img alt="" height="974" src="media/Screen-Shot-2020-05-13-at-9.49.35-PM-2.webp" width="662"/></figure><figure><img alt="" height="974" src="media/Screen-Shot-2020-05-13-at-9.47.56-PM-2.webp" width="662"/></figure><figure><img alt="" height="970" src="media/Screen-Shot-2020-05-13-at-9.50.57-PM-2.webp" width="666"/></figure></div><figcaption>The highlighted areas of the above images show what the Neural Net is looking at when classifying characters on comic book covers.</figcaption></figure>

The model is keying off non-drawn features: the barcode, the publisher logo and the series title. That’s a bummer. I intended to train a network to see the many hand-drawn elements that make up a cover, and it honed in on, in my opinion, the least interesting things on it. It’s at least a lesson to take into the next experiment.

## What I’d change

Multi-label character classification on comic book covers with a ResNet34 did not work well, for two reasons. Non-drawn elements carry a lot of information about which characters appear on which cover. And the class imbalance and low hit rate of some labels make accuracy and fbeta look much better in aggregate than they are.

Next steps:

1. Investigate approaches to control for non-drawn entities on comic book covers. That is [the next chapter](/pieces/comics-classifier/restoration/).
2. Reconfigure the training dataset to be more balanced.
