---
title: ComicsNet
slug: motivation
date: 2020-05-23
status: published
order: 1
wp_id: 6
wp_link: "https://seanmacrae.com/comicsnet/"
wp_excerpt: "Motivation Achievements in machine learning over the last decade, especially for vision and natural language, are pretty amazing when you stop to think about it. I hadn’t given it much thought until I watched the first video in Jeremy Howard’s tremendous Practical Deep Learning for Coders, v3 lecture series. The first video covers an image […]"
wp_categories: [Uncategorized]
wp_tags: []
source: wordpress-rest-v2
updated: 2026-12-12
summary: "Why teach a neural network to reason about comic books at all. The fast.ai course, the Oxford pets benchmark, and machine creativity as a reason to build something."
disclosure: [summary, prose]
mark: ai-assisted
trail: Why
---

ComicsNet is my attempt to teach a neural network to read comic books. This chapter is the why, and where I decided to start: the cover.

## How I got here

Machine learning for vision and language has come a long way in a decade. I hadn’t given it much thought until I watched the first video in Jeremy Howard’s tremendous [Practical Deep Learning for Coders, v3](https://course.fast.ai/) lecture series.

That video covers image classification on the [Oxford-IIIT Pets Dataset](http://www.robots.ox.ac.uk/~vgg/data/pets/): about 7,400 photos of thirty-seven dog and cat breeds, and the task is to name the breed.

<figure>
<table>
<thead><tr><th rowspan="2"></th><th rowspan="2">Shape</th><th colspan="2">Appearance</th><th>Family</th><th colspan="2">Breed</th><th colspan="2">Both</th></tr><tr><th>layout</th><th>ground truth</th><th>cat or dog</th><th>cat</th><th>dog</th><th>hierarchical</th><th>flat</th></tr></thead>
<tbody><tr><td>1</td><td>✓</td><td>–</td><td>–</td><td>94.21</td><td class="sm-absent">NA</td><td class="sm-absent">NA</td><td class="sm-absent">NA</td><td class="sm-absent">NA</td></tr><tr><td>2</td><td>–</td><td>Image</td><td>–</td><td>82.56</td><td>52.01</td><td>40.59</td><td class="sm-absent">NA</td><td>39.64</td></tr><tr><td>3</td><td>–</td><td>Image+Head</td><td>–</td><td>85.06</td><td>60.37</td><td>52.10</td><td class="sm-absent">NA</td><td>51.23</td></tr><tr><td>4</td><td>–</td><td>Image+Head+Body</td><td>–</td><td>87.78</td><td>64.27</td><td>54.31</td><td class="sm-absent">NA</td><td>54.05</td></tr><tr><td>5</td><td>–</td><td>Image+Head+Body</td><td>✓</td><td>88.68</td><td>66.12</td><td>57.29</td><td class="sm-absent">NA</td><td>56.60</td></tr><tr><td>6</td><td>✓</td><td>Image</td><td>–</td><td>94.88</td><td>50.27</td><td>42.94</td><td>42.29</td><td>43.30</td></tr><tr><td>7</td><td>✓</td><td>Image+Head</td><td>–</td><td>95.07</td><td>59.11</td><td>54.56</td><td>52.78</td><td>54.03</td></tr><tr><td>8</td><td>✓</td><td>Image+Head+Body</td><td>–</td><td>94.89</td><td>63.48</td><td>55.68</td><td>55.26</td><td>56.68</td></tr><tr><td>9</td><td>✓</td><td>Image+Head+Body</td><td>✓</td><td>95.37</td><td>66.07</td><td>59.18</td><td>57.77</td><td>59.21</td></tr></tbody>
</table>
<figcaption>Classification accuracy (%) on the Oxford-IIIT Pets dataset, from Parkhi, Vedaldi, Zisserman and Jawahar, <em>Cats and Dogs</em> (CVPR 2012), Table 4. “Both” is the full task: the breed, out of 37.</figcaption>
</figure>

The table shows what researchers could do in 2012. On the full task, naming the breed out of 37, the approaches land between 40% and 59% accuracy, which is not bad at all when guessing would get you under 3%.

## ML for fun

Modern machine learning is as much about delighting people and augmenting human creativity as it is about automating the menial and improving public safety. Plenty of AI projects exist to delight rather than to serve some civic or business purpose:

- [InfinitePatterns](https://experiments.withgoogle.com/infinitepatterns)
- [Spiral by DeepMind](https://github.com/deepmind/spiral)
- [Botnik](https://botnik.org/)

Here is what Botnik did with [Harry Potter](https://botnik.org/content/harry-potter.html).

> _The castle grounds snarled with a wave of magically magnified wind. The sky outside was a great black ceiling, which was full of blood. The only sounds drifting from Hagrid’s hut were the disdainful shrieks of his own furniture. Magic: it was something that Harry Potter thought was very good._
>
> ~Botnik

That’s not even close to bad by human standards. A short quote flatters it, though. Read across a few paragraphs and it becomes clear the writer is producing pretty much gibberish. That is where language models fall short today, and even that has improved with GPT-2.

## Dispatches from the computer-verse

Reading machine prose feels like getting mail from an alternate universe. At first glance it looks like my own reality’s version. On inspection everything is a bit off, like an artifact that passed through the membrane between universes.

It’s like Bizarro’s world, Earth-29, compared to Earth-0. For those not familiar with the DC Multiverse, the Earth-29 trope is subversion. If Superman on Earth-0 saves puppies from trees, Bizarro puts puppies in trees. He also burns down houses, lives on the planet Htrae, and is a member of the Unjustice League… _because of course, he is_.

![Comic panel headed “Tales of the Bizarro World”: Bizarro Supermen play baseball, and one calls a home run an out.](media/Screen-Shot-2020-02-07-at-2.01.41-PM.webp)

> _“Us do opposite of all Earthly things! Us hate beauty! Us love ugliness! Is big crime to make anything perfect on Bizarro World!”_
>
> ~_Bizarro_

What’s always interested me about Bizarro is that he’s a commentary on Superman more than anything else. Bizarro can only be the way he is because Superman is the way he is. It’s all relative, I guess: people on Earth-29 would think Superman is a commentary on Bizarro, which is fine.

<figure><img alt="The Bizarro Justice League of Earth-29: a zombie-green Green Lantern, Wonder Woman, Bizarro, Flash, Batman and Martian Manhunter." src="media/earth-29.webp" width="1348" height="1114"/><figcaption>Earth-29’s un-superheroes</figcaption></figure>

These artifacts are interesting for what they say about us, more than for what they say about themselves. Computer creativity is the same. It says more about us as humans than about the machines that made it.

Not every alternate universe is as stark as Earth-29. Some draw subtler parallels. On Earth-10, the Nazi-themed world, everybody’s favorite caped crusaders formed under the Third Reich. A world where the Justice League fights alongside Adolf Hitler has something to say about our own beliefs and morals.

<figure class="sm-figure-narrow"><img alt="The heroes of Earth-10, in grey and red uniforms: Batman, Wonder Woman, Superman and others, with Uncle Sam." src="media/earth-10.webp" width="921" height="1119"/><figcaption>Earth-10’s superheroes</figcaption></figure>

On Earth-23, every superhero is black. Superman is also the President of the United States, and Wonder Woman, who is called Nubia, brought anti-war technology to the world. A world without the bonds of slavery has something to say about our own social construct. So does Earth-11, the matriarchal world of Superwoman, Batwoman and Wonder Man, about our own sex and gender biases.

<figure class="sm-figure-narrow"><img alt="The heroes of Earth-23: Superman, Nubia, Green Lantern, Batman, Vixen and a robot." src="media/earth-23.webp" width="1297" height="1581"/><figcaption>Earth-23’s superheroes</figcaption></figure>

As machines get better at appearing human, their artifacts feel less like something from the Bizarro-verse and more like something from a universe indistinguishable from our own. We are moving from a world where computer-generated media is interesting for what it tells us about us, to one where it is interchangeable with our own. How simultaneously wondrous and horrifying. Any technology can be bent to the will of its practitioner, so it’s worth reflecting on how this one has been, or could be, weaponized.

## Where to start: the cover

_When breaking down any machine learning task, I like to ask myself: as a human, how would I do this thing, step-by-step?_

So, how do I read a comic book? It’s not one of those existential questions that keep me up at night, but I know I start with the cover. I start reading most comic books long before I buy them, while perusing the weekly drop of issues at my local comic shop.

Here is what I know about covers.

**Publishers print variants to boost sales.** A smattering of covers for the same issue works well on collectors who need the full set. These are variants for Batman ’66 #1.

<div class="sm-gallery"><figure><img alt="Batman 66 #1, original cover (2013)" height="621" src="media/Batman-66-Batman-66-1-Original-2013-07-17.webp" width="400"/></figure><figure><img alt="Batman 66 #1, sdcc 2013 mattel variant cover (2013)" height="628" src="media/Batman-66-Batman-66-1-SDCC-2013-Mattel-Variant-2013-07-17.webp" width="400"/></figure><figure><img alt="Batman 66 #1, variant cover cover (2013)" height="619" src="media/Batman-66-Batman-66-1-Variant-Cover-2013-07-17.webp" width="400"/></figure></div>

**A launch gets even more.** When Marvel launched All-New Wolverine, starring Laura Kinney as everybody’s favorite adamantium-clawed-regenerating-mangler, they published eleven cover variants, from artists including J. Scott Campbell, Arthur Adams and Todd Nauck.

<div class="sm-gallery"><figure><img alt="All New Wolverine #1, blank cover variant cover (2015)" height="610" src="media/All-New-Wolverine-All-New-Wolverine-1-Blank-Cover-Variant-2015-11-11.webp" width="400"/></figure><figure><img alt="All New Wolverine #1, cargo hold exclusive j. scott campbell black and white variant cover (2015)" height="610" src="media/All-New-Wolverine-All-New-Wolverine-1-Cargo-Hold-Exclusive-J.-Scott-Campbell-Black-and-White-Variant-2015-11-11.webp" width="400"/></figure><figure><img alt="All New Wolverine #1, cargo hold exclusive j. scott campbell color variant cover (2015)" height="605" src="media/All-New-Wolverine-All-New-Wolverine-1-Cargo-Hold-Exclusive-J.-Scott-Campbell-Color-Variant-2015-11-11.webp" width="400"/></figure><figure><img alt="All New Wolverine #1, fried pie exclusive todd nauck variant cover (2015)" height="612" src="media/All-New-Wolverine-All-New-Wolverine-1-Fried-Pie-Exclusive-Todd-Nauck-Variant-2015-11-11.webp" width="400"/></figure><figure><img alt="All New Wolverine #1, incentive arthur adams variant cover (2015)" height="611" src="media/All-New-Wolverine-All-New-Wolverine-1-Incentive-Arthur-Adams-Variant-2015-11-11.webp" width="400"/></figure><figure><img alt="All New Wolverine #1, incentive david lopez design variant cover (2015)" height="610" src="media/All-New-Wolverine-All-New-Wolverine-1-Incentive-David-Lopez-Design-Variant-2015-11-11.webp" width="400"/></figure><figure><img alt="All New Wolverine #1, incentive david lopez variant cover (2015)" height="612" src="media/All-New-Wolverine-All-New-Wolverine-1-Incentive-David-Lopez-Variant-2015-11-11.webp" width="400"/></figure><figure><img alt="All New Wolverine #1, incentive david marquez variant cover cover (2015)" height="615" src="media/All-New-Wolverine-All-New-Wolverine-1-Incentive-David-Marquez-Variant-Cover-2015-11-11.webp" width="400"/></figure><figure><img alt="All New Wolverine #1, john tyler christopher action figure variant cover (2015)" height="615" src="media/All-New-Wolverine-All-New-Wolverine-1-John-Tyler-Christopher-Action-Figure-Variant-2015-11-11.webp" width="400"/></figure><figure><img alt="All New Wolverine #1, keron grant hip hop variant cover (2015)" height="614" src="media/All-New-Wolverine-All-New-Wolverine-1-Keron-Grant-Hip-Hop-Variant-2015-11-11.webp" width="400"/></figure><figure><img alt="All New Wolverine #1, local comic shop day exclusive bengal black and white variant cover (2015)" height="617" src="media/All-New-Wolverine-All-New-Wolverine-1-Local-Comic-Shop-Day-Exclusive-Bengal-Black-and-White-Variant-2015-11-11.webp" width="400"/></figure></div>

**Publishers have rules about what sells.** I have yet to see an issue of Batman without the Dark Knight crouched on the eaves of a roof or swinging effortlessly through the air.

<div class="sm-gallery"><figure><img alt="Batman #697, original cover (2010)" height="628" src="media/Batman-Batman-697-Original-2010-03-17.webp" width="400"/></figure><figure><img alt="Batman #699, original cover (2010)" height="615" src="media/Batman-Batman-699-Original-2010-05-12.webp" width="400"/></figure><figure><img alt="Batman #700, 2nd print cover (2010)" height="619" src="media/Batman-Batman-700-2nd-Print-2010-09-09.webp" width="400"/></figure></div>

Given a cover, as a human, I can:

- identify most of the characters on it
- describe the scene, like who is fighting who, or whether it takes place in space
- get the series name from the title, and infer part of the story from subtitles and text
- place the era it was published, based on the art
- sometimes name the artist

That list is the project. The rest of these chapters take the first item, who is on the cover, and before that, the unglamorous job of collecting the covers.
