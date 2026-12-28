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
updated: 2026-12-12
summary: "112,000 comic covers scraped from the Grand Comics Database, and a multi-label classifier for the characters drawn on them."
disclosure: [summary, prose]
mark: ai-assisted
trail: The classifier
---

I trained a network to name the Justice League characters on a comic book cover. It reported 95% accuracy, and it got there by reading the barcode, the publisher logo and the series title instead of the drawing. This chapter covers the dataset, the model, and how I found that out.

To hone my understanding of deep learning, and because I think it would be awesome, I’ve had a goal to use neural nets to reason about comic books. Classifying characters in a drawing, describing the action across panels, even reading and writing a comic book: none of these are impossible for a machine nowadays. Sure, I could have chosen a more manageable project. But I learn best when invested in the material, and there is no better project for a person who rarely misses the Wednesday drop at the comic shop.

## Eighty-percent of Data Science Is

As always, before I get to do any fun data science, I have to procure a dataset that can support the task. For a new task, like reasoning about comic books, that can be a real grind.

I spent a couple of months developing (but mostly debugging) a web-scraper to pull covers and metadata from [The Grand Comics Database](https://www.comics.org/). Eventually I had a battle-hardened Python script that could traverse the site and pull down thousands of issues with the push of a button. The scraper has [its own chapter](/projects/comics-classifier/scraping/).

## Meanwhile, back at the Hall of Justice…

Several months later, after running the scraper across the majority of publishers in the industry, I had 112K+ issues with cover images and metadata.

The metadata is rich. Everything from the paper stock to the binding, the number of pages and the on-sale date is there. What interests me most are the fields about the cover image, the ones prefixed with `cover_`. Each could be a highly informative label for a supervised task on the cover.

| Field | Filled | Distinct | Most common | Times |
|---|--:|--:|---|--:|
| `format_binding` | 112,469 | 185 | Saddle-stitched | 45,209 |
| `format_color` | 112,469 | 117 | Color | 58,760 |
| `format_dimensions` | 112,469 | 395 | Standard Modern Age US | 22,635 |
| `format_paper_stock` | 112,469 | 329 | <span class="sm-absent">empty</span> | 28,074 |
| `format_publishing_format` | 112,469 | 149 | was ongoing series | 37,220 |
| `indexer_notes` | 112,469 | 53,594 | <span class="sm-absent">empty</span> | 23,530 |
| `indicia_frequency` | 112,469 | 2,031 | monthly | 40,435 |
| `issue_brand` | 112,469 | 387 | Marvel [white on red] | 15,774 |
| `issue_indicia_publisher` | 112,469 | 206 | DC Comics | 21,643 |
| `issue_pages` | 112,469 | 326 | 36 | 68,876 |
| `issue_price` | 112,469 | 1,252 | 3.99 USD | 16,034 |
| `on_sale_date` | 112,469 | 7,692 | <span class="sm-absent">empty</span> | 46,563 |
| `rating` | 112,469 | 156 | <span class="sm-absent">empty</span> | 50,442 |
| `series_name` | 112,469 | 5,260 | Boys' and Girls' March of Comics | 1,528 |
| `synopsis` | 52,622 | 44,397 | When Reggie hits Hot Dog with his car on an Oc… | 116 |
| `title` | 112,469 | 89,636 | Dark Knight III: The Master Race #1 [Newbury C… | 86 |
| `cover_characters` | 79,374 | 42,285 | Conan | 663 |
| `cover_colors` | 103,150 | 6,166 | ? | 49,234 |
| `cover_editing` | 543 | 71 | Curtis King | 220 |
| `cover_first line of dialogue or text` | 9,701 | 8,741 | The magazine of weird humor! | 10 |
| `cover_genre` | 97,971 | 441 | superhero | 53,461 |
| `cover_inks` | 103,596 | 9,670 | ? | 7,672 |
| `cover_job number` | 4,939 | 3,748 | ? | 21 |
| `cover_keywords` | 8,631 | 4,222 | monsters | 416 |
| `cover_letters` | 67,932 | 963 | ? | 37,274 |
| `cover_pencils` | 104,118 | 9,206 | ? | 5,391 |
| `cover_script` | 11,970 | 280 | ? | 10,337 |
| `cover_synopsis` | 2,071 | 1,953 | Woody uses both the extension of his long beak… | 12 |
| `image_url` | 112,469 | 109,354 | https://files1.comics.org//img/gcd/covers_by_i… | 5 |
| `save_to` | 112,469 | 111,764 | ./covers/Birds of Prey: Birds of Prey #2 Origi… | 2 |

There are 79K issues with a non-empty `cover_characters` field, which says who is drawn on the cover. There is also the artist (`cover_pencils`, `cover_inks` and `cover_colors`), `cover_genre` and `cover_synopsis`. Here’s one record with some of its metadata.

![Cover of Doctor Strange, Sorcerer Supreme #64: a giant serpent closes its jaws around a glowing green orb, above a caped figure.](media/Screen-Shot-2020-05-15-at-6.29.52-PM.webp)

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

<figure class="sm-diagram sm-chart">
<!-- comicsnet:metadata -->
<svg viewBox="0 0 640 320" role="img" aria-label="Two density curves of how many covers each label has. Pencils (artists) peak sharply near 240 covers, with a small bump near 1,000 and nothing past about 1,400. Characters peak lower and wider near 750 covers, with a long tail past 5,000.">
<line class="sm-d-grid" x1="70" y1="270" x2="570" y2="270"/>
<text class="sm-d-label" x="63" y="274" font-size="12" text-anchor="end">0.0000</text>
<line class="sm-d-grid" x1="70" y1="220" x2="570" y2="220"/>
<text class="sm-d-label" x="63" y="224" font-size="12" text-anchor="end">0.0005</text>
<line class="sm-d-grid" x1="70" y1="170" x2="570" y2="170"/>
<text class="sm-d-label" x="63" y="174" font-size="12" text-anchor="end">0.0010</text>
<line class="sm-d-grid" x1="70" y1="120" x2="570" y2="120"/>
<text class="sm-d-label" x="63" y="124" font-size="12" text-anchor="end">0.0015</text>
<line class="sm-d-grid" x1="70" y1="70" x2="570" y2="70"/>
<text class="sm-d-label" x="63" y="74" font-size="12" text-anchor="end">0.0020</text>
<line class="sm-d-grid" x1="70" y1="20" x2="570" y2="20"/>
<text class="sm-d-label" x="63" y="24" font-size="12" text-anchor="end">0.0025</text>
<line class="sm-d-grid" x1="70" y1="20" x2="70" y2="270"/>
<text class="sm-d-label" x="70" y="287" font-size="12" text-anchor="middle">−2,000</text>
<line class="sm-d-grid" x1="170" y1="20" x2="170" y2="270"/>
<text class="sm-d-label" x="170" y="287" font-size="12" text-anchor="middle">0</text>
<line class="sm-d-grid" x1="270" y1="20" x2="270" y2="270"/>
<text class="sm-d-label" x="270" y="287" font-size="12" text-anchor="middle">2,000</text>
<line class="sm-d-grid" x1="370" y1="20" x2="370" y2="270"/>
<text class="sm-d-label" x="370" y="287" font-size="12" text-anchor="middle">4,000</text>
<line class="sm-d-grid" x1="470" y1="20" x2="470" y2="270"/>
<text class="sm-d-label" x="470" y="287" font-size="12" text-anchor="middle">6,000</text>
<line class="sm-d-grid" x1="570" y1="20" x2="570" y2="270"/>
<text class="sm-d-label" x="570" y="287" font-size="12" text-anchor="middle">8,000</text>
<path class="sm-d-series sm-d-c1" d="M86.9,270 L87.4,270 L88,270 L89.1,270 L89.7,270 L90.2,270 L90.8,270 L91.4,270 L91.9,270 L92.5,270 L93.1,270 L93.6,270 L94.2,270 L94.7,270 L95.3,270 L95.9,270 L96.4,270 L97,270 L97.6,270 L98.1,269.8 L98.7,269.8 L99.2,269.8 L99.8,269.8 L100.4,269.8 L100.9,269.8 L101.5,269.8 L102.1,269.8 L102.6,269.8 L103.2,269.8 L103.7,269.8 L104.3,269.8 L104.9,269.8 L105.4,269.8 L106,269.8 L106.6,269.8 L107.1,269.8 L107.7,269.8 L108.2,269.8 L108.8,269.8 L109.4,269.8 L109.9,269.8 L110.5,269.8 L111.1,269.8 L111.6,269.8 L112.2,269.8 L112.7,269.8 L113.3,269.8 L113.9,269.8 L114.4,269.8 L115,269.8 L115.6,269.8 L116.1,269.6 L116.7,269.6 L117.2,269.6 L117.8,269.6 L118.4,269.6 L118.9,269.6 L119.5,269.6 L120.1,269.6 L120.6,269.6 L121.2,269.6 L121.7,269.6 L122.3,269.6 L122.9,269.6 L123.4,269.6 L124,269.6 L124.6,269.6 L125.1,269.6 L125.7,269.6 L126.2,269.4 L126.8,269.3 L127.4,269.3 L127.9,269.3 L128.5,269.3 L129.1,269.3 L129.6,269.1 L130.2,269.1 L130.7,269.1 L131.3,269.1 L131.9,269.1 L132.4,268.9 L133,268.7 L133.6,268.7 L134.1,268.6 L134.7,268.6 L135.2,268.6 L135.8,268.6 L136.4,268.4 L136.9,268.2 L137.5,268.2 L138.1,268.2 L138.6,267.8 L139.2,267.8 L139.7,267.6 L140.3,267.3 L140.9,267.3 L141.4,267.1 L142,266.9 L142.6,266.7 L143.1,266.6 L143.7,266.6 L144.2,265.6 L144.8,266.2 L145.4,266.2 L145.9,265.8 L146.5,264.9 L147.1,265.5 L147.6,265.1 L148.2,264.7 L148.7,264.7 L149.3,264.6 L149.9,264.2 L150.4,264 L151,263.6 L151.6,263.3 L152.1,263.1 L152.7,262.7 L153.2,262.6 L153.8,262.2 L154.4,261.8 L154.9,260.9 L155.5,260.2 L156.1,259.8 L156.6,260.4 L157.2,260 L157.7,259.6 L158.3,259.3 L158.9,258.9 L159.4,258.6 L160,257.3 L160.6,256.9 L161.1,256.6 L161.7,256.2 L162.2,255.8 L162.8,255.5 L163.4,255.7 L163.9,255.3 L164.5,253.7 L165.1,253.3 L165.6,252.9 L166.2,253.1 L169,250.7 L169.6,249.7 L170.1,248.6 L170.7,248.2 L171.2,247.5 L171.8,247.1 L172.4,246.4 L172.9,246 L173.5,245.3 L174.1,245.3 L174.6,243.8 L175.2,243.5 L175.7,243.1 L176.3,242.4 L176.9,242 L177.4,241.7 L178,242.2 L178.6,240.9 L179.1,239.8 L179.7,239.5 L180.2,239.1 L180.8,238.4 L181.4,238 L181.9,237.3 L182.5,236.9 L183.1,236.6 L183.6,235.8 L184.2,235.5 L184.7,234.8 L185.3,234.4 L185.9,233.7 L186.4,232.9 L187,233.5 L187.6,232.6 L188.1,231.1 L188.7,230.8 L189.2,230 L189.8,229.7 L190.4,229.3 L190.9,228.9 L191.5,228.2 L192,227.8 L192.6,227.1 L193.2,226.8 L193.7,226.4 L194.3,225.7 L194.9,224.6 L195.4,224.6 L196,224.9 L198.2,222.8 L198.8,222.4 L199.4,222.2 L199.9,221.8 L200.5,221.7 L201,221.5 L201.6,220.9 L202.2,220.8 L202.7,220.6 L203.3,220.4 L203.9,220.2 L204.4,220 L205,219.8 L205.5,219.8 L206.1,219.7 L206.7,219.7 L207.2,219.5 L207.8,219.5 L208.4,219.5 L208.9,219.5 L209.5,219.5 L210,219.5 L210.6,219.5 L211.2,219.5 L211.7,219.7 L212.3,219.7 L212.9,219.7 L213.4,219.7 L214,219.8 L214.5,219.8 L215.1,220.4 L215.7,220.4 L216.2,220.6 L216.8,220.9 L217.4,221.1 L217.9,220.6 L218.5,221.5 L219,221.8 L219.6,221.3 L220.2,221.7 L220.7,222 L221.3,222.4 L221.9,223.3 L222.4,222.8 L223,223.7 L223.5,224 L224.1,224.8 L224.7,224.8 L225.2,225.1 L225.8,225.5 L226.4,225.8 L226.9,226.2 L227.5,226.6 L228,226.9 L228.6,227.5 L229.2,227.7 L229.7,227.5 L230.3,227.5 L230.9,228.2 L231.4,229.3 L232,229.8 L232.5,230.2 L233.1,230.6 L233.7,230.8 L234.2,231.3 L234.8,231.5 L235.4,232 L235.9,231.5 L236.5,232.6 L237,233.1 L237.6,233.5 L238.2,232.9 L238.7,233.3 L239.3,234 L239.9,234.9 L240.4,235.3 L241,235.7 L241.5,235.7 L242.1,236.6 L242.7,236.9 L243.2,237.7 L243.8,238 L244.4,238.2 L244.9,238.4 L245.5,238.8 L246,239.3 L246.6,239.7 L247.2,240 L247.7,239.5 L248.3,239.8 L248.9,240.2 L249.4,240.6 L250,240.9 L250.5,241.3 L251.1,241.7 L251.7,242 L252.2,242.8 L252.8,243.7 L253.4,243.5 L253.9,243.8 L254.5,244.2 L255,245.1 L255.6,244.9 L256.2,245.3 L256.7,245.7 L257.3,246.9 L257.9,247.3 L258.4,246.7 L259,248 L259.5,248 L260.1,248.4 L260.7,247.8 L261.2,248.7 L261.8,249.1 L262.4,249.5 L262.9,249.5 L263.5,249.7 L264,250 L264.6,250.4 L265.2,250.7 L265.7,250.9 L266.3,251.1 L266.9,251.5 L267.4,251.7 L268,252 L268.5,252.2 L269.1,252.4 L269.7,252.7 L270.2,252.9 L270.8,253.1 L271.4,253.3 L271.9,253.5 L272.5,253.8 L273,254 L273.6,254.4 L274.2,254.6 L274.7,254.6 L275.3,254.7 L275.9,255.1 L276.4,255.3 L277,255.5 L277.5,255.5 L278.1,255.8 L278.7,256.2 L279.2,256.2 L279.8,256.4 L280.4,256.7 L280.9,256.9 L281.5,257.1 L282,257.5 L282.6,257.5 L283.2,257.6 L283.7,257.8 L284.3,258 L284.9,258.4 L285.4,258.4 L286,258.4 L286.5,258.7 L287.1,259.1 L287.7,259.5 L288.2,259.5 L288.8,259.6 L289.4,260 L289.9,260 L290.5,260.4 L291,260.4 L291.6,260.6 L292.2,260.7 L292.7,260.9 L293.3,261.1 L293.8,261.1 L294.4,261.3 L295,261.3 L295.5,261.5 L296.1,261.8 L296.7,262 L297.2,262.2 L297.8,262.2 L298.3,262.6 L298.9,262.6 L299.5,262.7 L300,262.7 L300.6,263.1 L301.2,263.1 L301.7,263.3 L302.3,263.5 L302.8,263.5 L303.4,263.8 L304,263.8 L304.5,263.8 L305.1,264.2 L305.7,264.2 L306.2,264.2 L306.8,264.4 L307.3,264.2 L307.9,264.4 L308.5,264.6 L309,264.6 L309.6,264.6 L310.2,264.6 L310.7,264.6 L311.3,264.6 L311.8,264.9 L312.4,264.7 L313,264.9 L313.5,265.1 L314.1,265.5 L314.7,265.5 L315.2,265.5 L315.8,265.5 L316.3,265.5 L316.9,265.5 L317.5,265.5 L318,265.5 L318.6,265.5 L319.2,265.6 L319.7,265.6 L320.3,265.6 L320.8,265.6 L321.4,265.6 L322,265.6 L322.5,265.6 L323.1,265.6 L323.7,265.6 L324.2,265.6 L324.8,265.6 L325.3,265.6 L325.9,265.6 L326.5,265.6 L327,265.6 L327.6,265.6 L328.2,265.6 L328.7,265.6 L329.3,265.6 L329.8,265.6 L330.4,265.6 L331,265.6 L331.5,265.6 L332.1,265.5 L332.7,265.5 L333.2,265.5 L333.8,265.5 L334.3,265.5 L334.9,265.5 L335.5,265.5 L336,265.5 L336.6,265.5 L337.2,265.5 L337.7,265.5 L338.3,265.5 L338.8,265.3 L339.4,265.3 L340,265.3 L340.5,265.3 L341.1,265.3 L341.7,264.9 L342.2,264.9 L342.8,264.9 L343.3,264.9 L343.9,264.9 L344.5,264.9 L345,264.9 L345.6,264.9 L346.2,264.9 L346.7,264.9 L347.3,264.9 L347.8,264.9 L348.4,264.7 L349,264.7 L349.5,264.7 L350.1,264.7 L350.7,264.7 L351.2,264.7 L351.8,264.7 L352.3,264.6 L352.9,264.6 L353.5,264.6 L354,264.6 L354.6,264.6 L355.2,264.6 L355.7,264.6 L356.3,264.6 L356.8,264.6 L357.4,264.6 L358,264.6 L358.5,264.6 L359.1,264.6 L359.7,264.6 L360.2,264.6 L360.8,264.6 L361.3,264.6 L361.9,264.6 L362.5,264.6 L363,264.6 L363.6,264.6 L364.2,264.4 L364.7,264.4 L365.3,264.4 L365.8,264.4 L366.4,264.4 L367,264.4 L367.5,264.4 L368.1,264.4 L368.7,264.4 L369.2,264.4 L369.8,264.4 L370.3,264.4 L370.9,264.6 L371.5,264.6 L372,264.6 L372.6,264.6 L373.1,264.6 L373.7,264.6 L374.3,264.6 L374.8,264.6 L375.4,264.6 L376,264.6 L376.5,264.6 L377.1,264.7 L377.6,264.7 L378.2,264.7 L378.8,264.7 L379.3,264.7 L379.9,264.7 L380.5,264.7 L381,264.7 L381.6,264.7 L382.1,264.7 L382.7,264.7 L383.3,264.9 L383.8,264.9 L384.4,264.9 L385,264.9 L385.5,264.9 L386.1,264.9 L386.6,265.3 L387.2,265.3 L387.8,265.3 L388.3,265.3 L388.9,265.3 L389.5,265.3 L390,265.3 L390.6,265.3 L391.1,265.3 L391.7,265.5 L392.3,265.5 L392.8,265.5 L393.4,265.5 L394,265.5 L394.5,265.5 L395.1,265.5 L395.6,265.6 L396.2,265.6 L396.8,265.6 L397.3,265.6 L397.9,265.6 L398.5,265.6 L399,265.6 L399.6,266 L400.1,266 L400.7,266 L401.3,266 L401.8,266 L402.4,266 L403,266 L403.5,266 L404.1,266.2 L404.6,266.2 L405.2,266.2 L405.8,266.2 L406.3,266.2 L406.9,266.4 L407.5,266.4 L408,266.4 L408.6,266.4 L409.1,266.4 L409.7,266.4 L410.3,266.4 L410.8,266.4 L411.4,266.6 L412,266.6 L412.5,266.7 L413.1,266.9 L413.6,266.9 L414.2,266.9 L414.8,266.9 L415.3,266.9 L415.9,266.9 L416.5,266.9 L417,266.9 L417.6,267.1 L418.1,267.1 L418.7,267.1 L419.3,267.1 L419.8,267.1 L420.4,267.1 L421,267.1 L421.5,267.1 L422.1,267.3 L422.6,267.3 L423.2,267.3 L423.8,267.3 L424.3,267.3 L424.9,267.3 L425.5,267.3 L426,267.5 L426.6,267.6 L427.1,267.6 L427.7,267.6 L428.3,267.6 L428.8,267.6 L429.4,267.6 L430,267.6 L430.5,267.8 L431.1,268 L431.6,268 L432.2,268 L432.8,268 L433.3,268 L433.9,268 L434.5,268 L435,268.2 L435.6,268.2 L436.1,268.2 L436.7,268.2 L437.3,268.2 L437.8,268.2 L438.4,268.4 L439,268.4 L439.5,268.4 L440.1,268.4 L440.6,268.6 L441.2,268.6 L441.8,268.6 L442.3,268.6 L442.9,268.6 L443.5,268.6 L444,268.6 L444.6,268.6 L445.1,268.6 L445.7,268.6 L446.3,268.6 L446.8,268.7 L447.4,268.7 L448,268.7 L448.5,268.7 L449.1,268.9 L449.6,268.9 L450.2,268.9 L450.8,268.9 L451.3,268.9 L451.9,268.9 L452.4,268.9 L453,268.9 L453.6,269.1 L454.1,269.1 L454.7,269.1 L455.3,268.9 L455.8,268.9 L456.4,268.9 L456.9,268.9 L457.5,269.1 L458.1,269.1 L458.6,269.1 L459.2,269.3 L459.8,269.3 L460.3,269.3 L460.9,269.3 L461.5,269.3 L462,269.3 L462.6,269.3 L463.1,269.4 L463.7,269.3 L464.3,269.3 L464.8,269.3 L465.4,269.3 L466,269.4 L466.5,269.4 L467.1,269.6 L467.6,269.4 L468.2,269.4 L468.8,269.4 L469.3,269.6 L469.9,269.6 L470.4,269.6 L471,269.6 L471.6,269.6 L472.1,269.6 L472.7,269.6 L473.3,269.6 L473.8,269.6 L474.4,269.6 L474.9,269.6 L475.5,269.6 L476.1,269.6 L476.6,269.6 L477.2,269.6 L477.8,269.6 L478.3,269.6 L478.9,269.6 L479.4,269.6 L480,269.6 L480.6,269.8 L481.1,269.8 L481.7,269.8 L482.3,269.8 L482.8,269.8 L483.4,269.8 L483.9,269.8 L484.5,269.8 L485.1,269.8 L485.6,269.8 L486.2,269.8 L486.8,270 L487.3,270 L487.9,270 L488.4,270 L489,270 L489.6,270"/>
<path class="sm-d-series sm-d-c2" d="M157.2,270 L157.7,270 L158.3,270 L158.9,270 L159.4,270 L160,269.8 L160.6,269.8 L161.1,269.3 L161.7,267.8 L162.2,267.5 L162.8,266.4 L163.4,265.3 L163.9,264.6 L164.5,262 L165.1,261.6 L165.6,256.2 L166.2,255.8 L166.7,254.7 L167.3,249.3 L167.9,240.2 L168.4,238 L169,226.4 L169.6,223.5 L170.1,214 L170.7,203.9 L171.2,191.9 L171.8,181.3 L172.4,169.7 L172.9,167.5 L173.5,151.5 L174.1,147.2 L174.6,134.5 L175.2,133.7 L175.7,117.4 L176.3,110.8 L176.9,97.8 L177.4,86.9 L178,76.7 L178.6,72.3 L179.1,57.1 L179.7,52.7 L180.2,36.3 L180.8,25.8 L181.4,25.1 L181.9,24.7 L182.5,24.7 L183.1,24.7 L183.6,25.8 L184.2,28.7 L184.7,36 L185.3,42.5 L185.9,45.8 L186.4,52.7 L187,65.8 L187.6,73.4 L188.1,87.6 L188.7,90.5 L189.2,104.7 L189.8,112.3 L190.4,125.7 L190.9,133.7 L191.5,146.4 L192,153.4 L192.6,163.2 L193.2,166.1 L193.7,180.2 L194.3,187.1 L194.9,193.3 L195.4,203.9 L196,209.7 L196.5,212.9 L197.1,219.5 L197.7,221.3 L198.2,227.8 L198.8,228.6 L199.4,232.2 L199.9,234.8 L200.5,235.8 L201,236.2 L201.6,240.9 L202.2,241.3 L202.7,242 L203.3,242.8 L203.9,243.5 L204.4,244.2 L205,246 L205.5,246.4 L206.1,248.6 L206.7,248.9 L207.2,248.9 L207.8,249.3 L208.4,250 L208.9,250 L209.5,250.4 L210,250.7 L210.6,250.4 L211.2,250.9 L211.7,250.9 L212.3,249.7 L212.9,249.3 L213.4,247.8 L214,247.5 L214.5,248 L215.1,246.6 L215.7,246.2 L216.2,244.2 L216.8,243.8 L217.4,243.1 L217.9,242.4 L218.5,241.7 L219,241.3 L219.6,239.8 L220.2,239.5 L220.7,239.1 L221.3,240 L221.9,240.4 L222.4,239.8 L223,240.2 L223.5,241.7 L224.1,242.4 L224.7,244.2 L225.2,246 L225.8,246.4 L226.4,247.8 L226.9,248.6 L227.5,249.7 L228,251.5 L228.6,253.3 L229.2,253.7 L229.7,256.2 L230.3,256.2 L230.9,256.6 L231.4,258.7 L232,260.6 L232.5,261.6 L233.1,263.8 L233.7,264.9 L234.2,265.3 L234.8,266.4 L235.4,267.5 L235.9,267.8 L236.5,268.2 L237,268.6 L237.6,269.6 L238.2,269.8 L238.7,269.8 L239.3,269.8 L239.9,270 L240.4,270 L241,270"/>
<text class="sm-d-key sm-d-c2" x="191.9" y="34.7" font-size="13" text-anchor="start">Pencils (artists)</text>
<text class="sm-d-key sm-d-c1" x="237.2" y="211.5" font-size="13" text-anchor="start">Characters</text>
<text class="sm-d-label" x="320" y="310" font-size="12" text-anchor="middle">Covers per label</text>
<text class="sm-d-label" x="16" y="145" font-size="12" text-anchor="middle" transform="rotate(-90 16 145)">Density</text>
</svg>
<figcaption>Character labels have far more covers each than artist labels. Redrawn from the 2020 plot.</figcaption>
</figure>

## The Multiverse

Which characters, then? There are 31K unique characters in the dataset and the distribution is _very_ long-tail. Training a learner to classify all of them is not feasible.

It helps to know that in comics, many characters coexist in the same universe. Archie Andrews, Jughead Jones, Betty Cooper and Veronica Lodge all appear in “Archie.” Betty and Veronica also have their own series, aptly named “Betty and Veronica,” which Archie, Jughead and a slew of tertiary characters inhabit. This goes double for Marvel and DC. Both publishers have grown their worlds into all-encompassing universes where Wonder Woman teams up with Detective Chimp, Man-Bat, Swamp Thing and Zatanna to wage war with the mystic arts. Marvel’s Civil War arc is one of the best-known slugfests, with some covers packing dozens of characters into a single frame to let buyers know which book to pick up that week.

<div class="sm-gallery"><figure><img alt="Cover of Justice League Dark #1: Wonder Woman, Swamp Thing, Zatanna, Detective Chimp and Man-Bat." height="524" src="media/jl_dark_3.webp" width="349"/></figure><figure><img alt="Cover of Civil War Files: dozens of Marvel characters packed edge to edge, Spider-Man, Iron Man and the Hulk among them." height="1280" src="media/2945058-www.webp" width="846"/></figure></div>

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

The Justice League dataset contains 12,445 images at 400 x 600 resolution. There are 16 character labels, and an image can have more than one. This is a multi-label task: classify $n$ of $m$ possible labels, where $1 \le n \le m$. A cover may contain only Superman, only Batman, or both.

<figure class="sm-gallery-fig"><div class="sm-gallery sm-cols-3"><figure><img alt="Batgirl #50, Superman and Batman on the cover" src="media/jl-batch-1.webp" width="329" height="491"/><figcaption>Batman; Superman</figcaption></figure><figure><img alt="Batman #550" src="media/jl-batch-2.webp" width="329" height="491"/><figcaption>Batman</figcaption></figure><figure><img alt="Batman ’66 #25" src="media/jl-batch-3.webp" width="329" height="491"/><figcaption>Batman</figcaption></figure><figure><img alt="Action Comics, ‘Will the real Superman please stand up!’" src="media/jl-batch-4.webp" width="329" height="491"/><figcaption>Superman</figcaption></figure><figure><img alt="Showcase Presents World’s Finest" src="media/jl-batch-5.webp" width="329" height="491"/><figcaption>Batman; Superman</figcaption></figure><figure><img alt="The Brave and the Bold, Batman and the Metal Men" src="media/jl-batch-6.webp" width="329" height="491"/><figcaption>Batman</figcaption></figure><figure><img alt="Batman, ‘Contagion’ part 6" src="media/jl-batch-7.webp" width="329" height="491"/><figcaption>Batman</figcaption></figure><figure><img alt="All-Star Batman #4" src="media/jl-batch-8.webp" width="329" height="491"/><figcaption>Batman</figcaption></figure><figure><img alt="Showcase #9, Superman’s Girl Friend Lois Lane" src="media/jl-batch-9.webp" width="329" height="491"/><figcaption>Lois Lane; Superman</figcaption></figure></div><figcaption>Nine training covers and their labels.</figcaption></figure>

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

<figure class="sm-diagram sm-chart">
<!-- comicsnet:resnet -->
<svg viewBox="0 0 660 260" role="img" aria-label="Top: a residual block. The input x passes through two 3 by 3 convolutions, and a skip connection adds x back to their output before the last ReLU. Bottom: ResNet-34 as a row of 34 layers, a 7 by 7 convolution, then 3, 4, 6 and 3 residual blocks at 64, 128, 256 and 512 channels, each block's two layers joined by a dashed skip, then a fully connected layer.">
<defs><marker id="cn-tip" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path class="sm-d-tip" d="M0,0 L10,5 L0,10 z"/></marker></defs>
<text class="sm-d-math" x="50" y="95" font-size="18" text-anchor="middle">x</text>
<rect class="sm-d-box" x="110" y="70" width="110" height="40" rx="5"/>
<text x="165" y="95" font-size="14" text-anchor="middle">3×3 conv</text>
<rect class="sm-d-box" x="270" y="70" width="110" height="40" rx="5"/>
<text x="325" y="95" font-size="14" text-anchor="middle">3×3 conv</text>
<rect class="sm-d-hot" x="432" y="70" width="36" height="40" rx="18"/>
<text class="sm-d-on-hot" x="450" y="95" font-size="18" text-anchor="middle">+</text>
<text class="sm-d-math" x="540" y="95" font-size="14" text-anchor="middle">out</text>
<line class="sm-d-line" x1="74" y1="90.0" x2="106" y2="90.0" marker-end="url(#cn-tip)"/>
<line class="sm-d-line" x1="224" y1="90.0" x2="266" y2="90.0" marker-end="url(#cn-tip)"/>
<line class="sm-d-line" x1="384" y1="90.0" x2="428" y2="90.0" marker-end="url(#cn-tip)"/>
<line class="sm-d-line" x1="472" y1="90.0" x2="516" y2="90.0" marker-end="url(#cn-tip)"/>
<text class="sm-d-label" x="250" y="82" font-size="11" text-anchor="middle">ReLU</text>
<text class="sm-d-label" x="486" y="82" font-size="11" text-anchor="middle">ReLU</text>
<path class="sm-d-cut" d="M50,66 C50,18 450,18 450,66" marker-end="url(#cn-tip)"/>
<text class="sm-d-key sm-d-c1" x="250" y="28" font-size="12" text-anchor="middle">skip connection: the input is added back</text>
<rect class="sm-d-box" x="22" y="172" width="12" height="44"/>
<text class="sm-d-label" x="28" y="232" font-size="10" text-anchor="middle">7×7</text>
<rect class="sm-d-box" x="43" y="172" width="12" height="44"/>
<rect class="sm-d-box" x="60" y="172" width="12" height="44"/>
<path class="sm-d-hidden" d="M45,170 C45,156 70,156 70,170"/>
<rect class="sm-d-box" x="77" y="172" width="12" height="44"/>
<rect class="sm-d-box" x="94" y="172" width="12" height="44"/>
<path class="sm-d-hidden" d="M79,170 C79,156 104,156 104,170"/>
<rect class="sm-d-box" x="111" y="172" width="12" height="44"/>
<rect class="sm-d-box" x="128" y="172" width="12" height="44"/>
<path class="sm-d-hidden" d="M113,170 C113,156 138,156 138,170"/>
<text class="sm-d-label" x="91.5" y="232" font-size="11" text-anchor="middle">3 blocks · 64</text>
<rect class="sm-d-box" x="151" y="172" width="12" height="44"/>
<rect class="sm-d-box" x="168" y="172" width="12" height="44"/>
<path class="sm-d-hidden" d="M153,170 C153,156 178,156 178,170"/>
<rect class="sm-d-box" x="185" y="172" width="12" height="44"/>
<rect class="sm-d-box" x="202" y="172" width="12" height="44"/>
<path class="sm-d-hidden" d="M187,170 C187,156 212,156 212,170"/>
<rect class="sm-d-box" x="219" y="172" width="12" height="44"/>
<rect class="sm-d-box" x="236" y="172" width="12" height="44"/>
<path class="sm-d-hidden" d="M221,170 C221,156 246,156 246,170"/>
<rect class="sm-d-box" x="253" y="172" width="12" height="44"/>
<rect class="sm-d-box" x="270" y="172" width="12" height="44"/>
<path class="sm-d-hidden" d="M255,170 C255,156 280,156 280,170"/>
<text class="sm-d-label" x="216.5" y="232" font-size="11" text-anchor="middle">4 blocks · 128</text>
<rect class="sm-d-box" x="293" y="172" width="12" height="44"/>
<rect class="sm-d-box" x="310" y="172" width="12" height="44"/>
<path class="sm-d-hidden" d="M295,170 C295,156 320,156 320,170"/>
<rect class="sm-d-box" x="327" y="172" width="12" height="44"/>
<rect class="sm-d-box" x="344" y="172" width="12" height="44"/>
<path class="sm-d-hidden" d="M329,170 C329,156 354,156 354,170"/>
<rect class="sm-d-box" x="361" y="172" width="12" height="44"/>
<rect class="sm-d-box" x="378" y="172" width="12" height="44"/>
<path class="sm-d-hidden" d="M363,170 C363,156 388,156 388,170"/>
<rect class="sm-d-box" x="395" y="172" width="12" height="44"/>
<rect class="sm-d-box" x="412" y="172" width="12" height="44"/>
<path class="sm-d-hidden" d="M397,170 C397,156 422,156 422,170"/>
<rect class="sm-d-box" x="429" y="172" width="12" height="44"/>
<rect class="sm-d-box" x="446" y="172" width="12" height="44"/>
<path class="sm-d-hidden" d="M431,170 C431,156 456,156 456,170"/>
<rect class="sm-d-box" x="463" y="172" width="12" height="44"/>
<rect class="sm-d-box" x="480" y="172" width="12" height="44"/>
<path class="sm-d-hidden" d="M465,170 C465,156 490,156 490,170"/>
<text class="sm-d-label" x="392.5" y="232" font-size="11" text-anchor="middle">6 blocks · 256</text>
<rect class="sm-d-box" x="503" y="172" width="12" height="44"/>
<rect class="sm-d-box" x="520" y="172" width="12" height="44"/>
<path class="sm-d-hidden" d="M505,170 C505,156 530,156 530,170"/>
<rect class="sm-d-box" x="537" y="172" width="12" height="44"/>
<rect class="sm-d-box" x="554" y="172" width="12" height="44"/>
<path class="sm-d-hidden" d="M539,170 C539,156 564,156 564,170"/>
<rect class="sm-d-box" x="571" y="172" width="12" height="44"/>
<rect class="sm-d-box" x="588" y="172" width="12" height="44"/>
<path class="sm-d-hidden" d="M573,170 C573,156 598,156 598,170"/>
<text class="sm-d-label" x="551.5" y="232" font-size="11" text-anchor="middle">3 blocks · 512</text>
<rect class="sm-d-box" x="611" y="172" width="12" height="44"/>
<text class="sm-d-label" x="617" y="232" font-size="10" text-anchor="middle">fc</text>
<text class="sm-d-label" x="330" y="256" font-size="11" text-anchor="middle">34 layers: one 7×7 convolution, 16 blocks of two 3×3 convolutions, one fully connected layer</text>
</svg>
<figcaption>ResNet-34, the network I trained: every block adds its input back to its output.</figcaption>
</figure>

The novel design element of a ResNet is the skip connection. It lets the gradient flow backward more readily, acting as a kind of gate that lets information through the entire network. It’s a simple idea, and it is what makes very deep networks trainable.

### Model Training

Due to memory constraints, I resized the images to 200 x 300 with a batch size of 32. To keep the original resolution I could reduce the batch size to 16 or 8, but for now this is fine. I used the fastai learning rate finder and trained for eight epochs at what seemed like a reasonable learning rate.

| Epoch | Train loss | Valid loss | Accuracy | F-beta | Time |
|--:|--:|--:|--:|--:|--:|
| 0 | 0.263187 | 0.176243 | 0.922202 | 0.687949 | 00:59 |
| 1 | 0.253285 | 0.240757 | 0.878341 | 0.535779 | 00:59 |
| 2 | 0.204526 | 0.326379 | 0.887736 | 0.434186 | 01:00 |
| 3 | 0.178141 | 0.177712 | 0.923357 | 0.691827 | 01:00 |
| 4 | 0.158253 | 0.152945 | 0.930014 | 0.739456 | 00:59 |
| 5 | 0.130053 | 0.139421 | 0.925241 | 0.782402 | 01:00 |
| 6 | 0.100582 | 0.125198 | 0.950889 | 0.809830 | 01:00 |
| 7 | 0.079564 | 0.132930 | 0.947573 | 0.812667 | 01:00 |

After 8 epochs, the validation loss and accuracy start to flatten out. Against the 2,488 covers in the validation set, I have 95% accuracy and an fbeta score of 0.81. The fbeta is like an f1 score: a weighted average of precision and recall.

I ran 3 more epochs at a lower learning rate to see if I could fine-tune it any further.

| Epoch | Train loss | Valid loss | Accuracy | F-beta | Time |
|--:|--:|--:|--:|--:|--:|
| 0 | 0.071583 | 0.128030 | 0.948026 | 0.814366 | 00:59 |
| 1 | 0.067664 | 0.129970 | 0.950387 | 0.816464 | 00:59 |
| 2 | 0.067131 | 0.130084 | 0.948855 | 0.815911 | 00:59 |

<figure class="sm-diagram sm-chart">
<!-- comicsnet:training -->
<svg viewBox="0 0 660 300" role="img" aria-label="Training and validation loss by epoch. Training loss falls steadily from 0.263 to 0.080 over eight epochs; validation loss jumps to 0.326 at epoch 3, then falls to 0.125 at epoch 7. Three more epochs at a lower learning rate take training loss to 0.067 while validation loss stays at 0.128 to 0.130.">
<line class="sm-d-grid" x1="60" y1="252" x2="560" y2="252"/>
<text class="sm-d-label" x="53" y="256" font-size="12" text-anchor="end">0</text>
<line class="sm-d-grid" x1="60" y1="186.3" x2="560" y2="186.3"/>
<text class="sm-d-label" x="53" y="190.3" font-size="12" text-anchor="end">0.1</text>
<line class="sm-d-grid" x1="60" y1="120.6" x2="560" y2="120.6"/>
<text class="sm-d-label" x="53" y="124.6" font-size="12" text-anchor="end">0.2</text>
<line class="sm-d-grid" x1="60" y1="54.9" x2="560" y2="54.9"/>
<text class="sm-d-label" x="53" y="58.9" font-size="12" text-anchor="end">0.3</text>
<line class="sm-d-grid" x1="78.5" y1="22" x2="78.5" y2="252"/>
<text class="sm-d-label" x="78.5" y="269" font-size="12" text-anchor="middle">1</text>
<line class="sm-d-grid" x1="124.8" y1="22" x2="124.8" y2="252"/>
<text class="sm-d-label" x="124.8" y="269" font-size="12" text-anchor="middle">2</text>
<line class="sm-d-grid" x1="171.1" y1="22" x2="171.1" y2="252"/>
<text class="sm-d-label" x="171.1" y="269" font-size="12" text-anchor="middle">3</text>
<line class="sm-d-grid" x1="217.4" y1="22" x2="217.4" y2="252"/>
<text class="sm-d-label" x="217.4" y="269" font-size="12" text-anchor="middle">4</text>
<line class="sm-d-grid" x1="263.7" y1="22" x2="263.7" y2="252"/>
<text class="sm-d-label" x="263.7" y="269" font-size="12" text-anchor="middle">5</text>
<line class="sm-d-grid" x1="310" y1="22" x2="310" y2="252"/>
<text class="sm-d-label" x="310" y="269" font-size="12" text-anchor="middle">6</text>
<line class="sm-d-grid" x1="356.3" y1="22" x2="356.3" y2="252"/>
<text class="sm-d-label" x="356.3" y="269" font-size="12" text-anchor="middle">7</text>
<line class="sm-d-grid" x1="402.6" y1="22" x2="402.6" y2="252"/>
<text class="sm-d-label" x="402.6" y="269" font-size="12" text-anchor="middle">8</text>
<line class="sm-d-grid" x1="448.9" y1="22" x2="448.9" y2="252"/>
<text class="sm-d-label" x="448.9" y="269" font-size="12" text-anchor="middle">9</text>
<line class="sm-d-grid" x1="495.2" y1="22" x2="495.2" y2="252"/>
<text class="sm-d-label" x="495.2" y="269" font-size="12" text-anchor="middle">10</text>
<line class="sm-d-grid" x1="541.5" y1="22" x2="541.5" y2="252"/>
<text class="sm-d-label" x="541.5" y="269" font-size="12" text-anchor="middle">11</text>
<rect class="sm-d-shade" x="425.7" y="22" width="134.3" height="230"/>
<text class="sm-d-label" x="495.2" y="38" font-size="12" text-anchor="middle">lower rate</text>
<path class="sm-d-series sm-d-c3" d="M78.5,79 L124.8,85.6 L171.1,117.6 L217.4,134.9 L263.7,148 L310,166.5 L356.3,185.9 L402.6,199.7 L448.9,205 L495.2,207.5 L541.5,207.9"/>
<path class="sm-d-series sm-d-c1" d="M78.5,136.2 L124.8,93.8 L171.1,37.5 L217.4,135.2 L263.7,151.5 L310,160.4 L356.3,169.7 L402.6,164.6 L448.9,167.9 L495.2,166.6 L541.5,166.5"/>
<g class="sm-d-dot-soft"><circle cx="78.5" cy="79" r="2.6"/><circle cx="124.8" cy="85.6" r="2.6"/><circle cx="171.1" cy="117.6" r="2.6"/><circle cx="217.4" cy="134.9" r="2.6"/><circle cx="263.7" cy="148" r="2.6"/><circle cx="310" cy="166.5" r="2.6"/><circle cx="356.3" cy="185.9" r="2.6"/><circle cx="402.6" cy="199.7" r="2.6"/><circle cx="448.9" cy="205" r="2.6"/><circle cx="495.2" cy="207.5" r="2.6"/><circle cx="541.5" cy="207.9" r="2.6"/></g>
<g class="sm-d-dot-hot"><circle cx="78.5" cy="136.2" r="2.6"/><circle cx="124.8" cy="93.8" r="2.6"/><circle cx="171.1" cy="37.5" r="2.6"/><circle cx="217.4" cy="135.2" r="2.6"/><circle cx="263.7" cy="151.5" r="2.6"/><circle cx="310" cy="160.4" r="2.6"/><circle cx="356.3" cy="169.7" r="2.6"/><circle cx="402.6" cy="164.6" r="2.6"/><circle cx="448.9" cy="167.9" r="2.6"/><circle cx="495.2" cy="166.6" r="2.6"/><circle cx="541.5" cy="166.5" r="2.6"/></g>
<text class="sm-d-key sm-d-c3" x="551.5" y="211.9" font-size="13" text-anchor="start">Training</text>
<text class="sm-d-key sm-d-c1" x="551.5" y="170.5" font-size="13" text-anchor="start">Validation</text>
<text class="sm-d-key sm-d-c1" x="179.1" y="41.5" font-size="12" text-anchor="start">0.326</text>
<text class="sm-d-label" x="310" y="290" font-size="12" text-anchor="middle">Epoch</text>
<text class="sm-d-label" x="16" y="137" font-size="12" text-anchor="middle" transform="rotate(-90 16 137)">Loss</text>
</svg>
<figcaption>Loss by epoch, both rounds of training.</figcaption>
</figure>

The training loss keeps falling while the validation loss creeps up, from 0.128 to 0.130. That is a sign of overfitting to the training set, so I’ll call it a day.

### Model Evaluation

The training metrics could lead me to feel good about this model, but the classes are severely imbalanced, so I need to assess performance for each character label.

<figure class="sm-diagram sm-chart">
<!-- comicsnet:confusion -->
<svg viewBox="0 0 660 398" role="img" aria-label="Confusion matrices for six characters over the 2,488 validation covers. Lois Lane: on 94 covers, found 16, named wrongly 29 times; Green Lantern: on 206 covers, found 13, named wrongly 2 times; Wonder Woman: on 370 covers, found 63, named wrongly 7 times; Flash: on 292 covers, found 93, named wrongly 10 times; Batman: on 991 covers, found 18, named wrongly 2 times; Superman: on 833 covers, found 643, named wrongly 71 times.">
<text x="20" y="24" font-size="14" text-anchor="start" font-weight="600">Lois Lane</text>
<text class="sm-d-key sm-d-c1" x="20" y="42" font-size="13" text-anchor="start">found 16 of 94</text>
<text class="sm-d-label" x="113" y="62" font-size="11" text-anchor="middle">says no</text>
<text class="sm-d-label" x="183" y="62" font-size="11" text-anchor="middle">says yes</text>
<text class="sm-d-label" x="72" y="92" font-size="11" text-anchor="end">not on it</text>
<rect class="sm-d-box" x="78" y="68" width="70" height="40"/>
<text x="113" y="93" font-size="14" text-anchor="middle">2,365</text>
<rect class="sm-d-box" x="148" y="68" width="70" height="40"/>
<text x="183" y="93" font-size="14" text-anchor="middle">29</text>
<text class="sm-d-label" x="72" y="132" font-size="11" text-anchor="end">on cover</text>
<rect class="sm-d-box" x="78" y="108" width="70" height="40"/>
<text x="113" y="133" font-size="14" text-anchor="middle">78</text>
<rect class="sm-d-hot" x="148" y="108" width="70" height="40"/>
<text class="sm-d-on-hot" x="183" y="133" font-size="14" text-anchor="middle">16</text>
<text class="sm-d-label" x="148" y="166" font-size="11" text-anchor="middle">average precision 0.09</text>
<text x="240" y="24" font-size="14" text-anchor="start" font-weight="600">Green Lantern</text>
<text class="sm-d-key sm-d-c1" x="240" y="42" font-size="13" text-anchor="start">found 13 of 206</text>
<text class="sm-d-label" x="333" y="62" font-size="11" text-anchor="middle">says no</text>
<text class="sm-d-label" x="403" y="62" font-size="11" text-anchor="middle">says yes</text>
<text class="sm-d-label" x="292" y="92" font-size="11" text-anchor="end">not on it</text>
<rect class="sm-d-box" x="298" y="68" width="70" height="40"/>
<text x="333" y="93" font-size="14" text-anchor="middle">2,280</text>
<rect class="sm-d-box" x="368" y="68" width="70" height="40"/>
<text x="403" y="93" font-size="14" text-anchor="middle">2</text>
<text class="sm-d-label" x="292" y="132" font-size="11" text-anchor="end">on cover</text>
<rect class="sm-d-box" x="298" y="108" width="70" height="40"/>
<text x="333" y="133" font-size="14" text-anchor="middle">193</text>
<rect class="sm-d-hot" x="368" y="108" width="70" height="40"/>
<text class="sm-d-on-hot" x="403" y="133" font-size="14" text-anchor="middle">13</text>
<text class="sm-d-label" x="368" y="166" font-size="11" text-anchor="middle">average precision 0.13</text>
<text x="460" y="24" font-size="14" text-anchor="start" font-weight="600">Wonder Woman</text>
<text class="sm-d-key sm-d-c1" x="460" y="42" font-size="13" text-anchor="start">found 63 of 370</text>
<text class="sm-d-label" x="553" y="62" font-size="11" text-anchor="middle">says no</text>
<text class="sm-d-label" x="623" y="62" font-size="11" text-anchor="middle">says yes</text>
<text class="sm-d-label" x="512" y="92" font-size="11" text-anchor="end">not on it</text>
<rect class="sm-d-box" x="518" y="68" width="70" height="40"/>
<text x="553" y="93" font-size="14" text-anchor="middle">2,111</text>
<rect class="sm-d-box" x="588" y="68" width="70" height="40"/>
<text x="623" y="93" font-size="14" text-anchor="middle">7</text>
<text class="sm-d-label" x="512" y="132" font-size="11" text-anchor="end">on cover</text>
<rect class="sm-d-box" x="518" y="108" width="70" height="40"/>
<text x="553" y="133" font-size="14" text-anchor="middle">307</text>
<rect class="sm-d-hot" x="588" y="108" width="70" height="40"/>
<text class="sm-d-on-hot" x="623" y="133" font-size="14" text-anchor="middle">63</text>
<text class="sm-d-label" x="588" y="166" font-size="11" text-anchor="middle">average precision 0.28</text>
<text x="20" y="218" font-size="14" text-anchor="start" font-weight="600">Flash</text>
<text class="sm-d-key sm-d-c1" x="20" y="236" font-size="13" text-anchor="start">found 93 of 292</text>
<text class="sm-d-label" x="113" y="256" font-size="11" text-anchor="middle">says no</text>
<text class="sm-d-label" x="183" y="256" font-size="11" text-anchor="middle">says yes</text>
<text class="sm-d-label" x="72" y="286" font-size="11" text-anchor="end">not on it</text>
<rect class="sm-d-box" x="78" y="262" width="70" height="40"/>
<text x="113" y="287" font-size="14" text-anchor="middle">2,186</text>
<rect class="sm-d-box" x="148" y="262" width="70" height="40"/>
<text x="183" y="287" font-size="14" text-anchor="middle">10</text>
<text class="sm-d-label" x="72" y="326" font-size="11" text-anchor="end">on cover</text>
<rect class="sm-d-box" x="78" y="302" width="70" height="40"/>
<text x="113" y="327" font-size="14" text-anchor="middle">199</text>
<rect class="sm-d-hot" x="148" y="302" width="70" height="40"/>
<text class="sm-d-on-hot" x="183" y="327" font-size="14" text-anchor="middle">93</text>
<text class="sm-d-label" x="148" y="360" font-size="11" text-anchor="middle">average precision 0.37</text>
<text x="240" y="218" font-size="14" text-anchor="start" font-weight="600">Batman</text>
<text class="sm-d-key sm-d-c1" x="240" y="236" font-size="13" text-anchor="start">found 18 of 991</text>
<text class="sm-d-label" x="333" y="256" font-size="11" text-anchor="middle">says no</text>
<text class="sm-d-label" x="403" y="256" font-size="11" text-anchor="middle">says yes</text>
<text class="sm-d-label" x="292" y="286" font-size="11" text-anchor="end">not on it</text>
<rect class="sm-d-box" x="298" y="262" width="70" height="40"/>
<text x="333" y="287" font-size="14" text-anchor="middle">1,495</text>
<rect class="sm-d-box" x="368" y="262" width="70" height="40"/>
<text x="403" y="287" font-size="14" text-anchor="middle">2</text>
<text class="sm-d-label" x="292" y="326" font-size="11" text-anchor="end">on cover</text>
<rect class="sm-d-box" x="298" y="302" width="70" height="40"/>
<text x="333" y="327" font-size="14" text-anchor="middle">973</text>
<rect class="sm-d-hot" x="368" y="302" width="70" height="40"/>
<text class="sm-d-on-hot" x="403" y="327" font-size="14" text-anchor="middle">18</text>
<text class="sm-d-label" x="368" y="360" font-size="11" text-anchor="middle">average precision 0.41</text>
<text x="460" y="218" font-size="14" text-anchor="start" font-weight="600">Superman</text>
<text class="sm-d-key sm-d-c1" x="460" y="236" font-size="13" text-anchor="start">found 643 of 833</text>
<text class="sm-d-label" x="553" y="256" font-size="11" text-anchor="middle">says no</text>
<text class="sm-d-label" x="623" y="256" font-size="11" text-anchor="middle">says yes</text>
<text class="sm-d-label" x="512" y="286" font-size="11" text-anchor="end">not on it</text>
<rect class="sm-d-box" x="518" y="262" width="70" height="40"/>
<text x="553" y="287" font-size="14" text-anchor="middle">1,584</text>
<rect class="sm-d-box" x="588" y="262" width="70" height="40"/>
<text x="623" y="287" font-size="14" text-anchor="middle">71</text>
<text class="sm-d-label" x="512" y="326" font-size="11" text-anchor="end">on cover</text>
<rect class="sm-d-box" x="518" y="302" width="70" height="40"/>
<text x="553" y="327" font-size="14" text-anchor="middle">190</text>
<rect class="sm-d-hot" x="588" y="302" width="70" height="40"/>
<text class="sm-d-on-hot" x="623" y="327" font-size="14" text-anchor="middle">643</text>
<text class="sm-d-label" x="588" y="360" font-size="11" text-anchor="middle">average precision 0.77</text>
</svg>
<figcaption>Six characters over the 2,488 validation covers, ordered by average precision. The accent cell is the covers the model got right.</figcaption>
</figure>

Overall, _the recall is garbage_: Batman is on 991 of these covers and the model names him on 18. When it does name a character it is usually right (18 of 20 for Batman), but it rarely does. What’s boosting the accuracy and fbeta score is the true negatives, the upper left cell of each matrix. The model is much better at determining that a character is _not_ in an image than that they _are_. Because so many characters appear so infrequently, even a naive model that always guessed _does not appear_ would post a favorable-looking accuracy and fbeta score.

## What is the Model Looking at?

Using the Gradient-weighted Class Activation Mapping (Grad-CAM) implementation in fastai, I visualized what the trained model is “seeing.”

<figure class="sm-gallery-fig"><div class="sm-gallery sm-cols-3"><figure><img alt="Grad-CAM heat map over a Batman cover: the hot areas are the title and the corner box." src="media/gradcam-batman.webp" width="640" height="957"/></figure><figure><img alt="Grad-CAM heat map over The Brave and the Bold, Batman and Swamp Thing: the hot areas are the logo strip and title." src="media/gradcam-brave-and-bold.webp" width="640" height="957"/></figure><figure><img alt="Grad-CAM heat map over a 1950s Superman cover: the hot areas are the title and the price box." src="media/gradcam-superman.webp" width="640" height="957"/></figure></div><figcaption>The highlighted areas are what the network is looking at when it names the characters on each cover.</figcaption></figure>

The model is keying off non-drawn features: the barcode, the publisher logo and the series title. That’s a bummer. I intended to train a network to see the many hand-drawn elements that make up a cover, and it honed in on, in my opinion, the least interesting things on it. It’s at least a lesson to take into the next experiment.

## What I’d change

Multi-label character classification on comic book covers with a ResNet34 did not work well, for two reasons. Non-drawn elements carry a lot of information about which characters appear on which cover. And the class imbalance and low hit rate of some labels make accuracy and fbeta look much better in aggregate than they are.

Next steps:

1. Investigate approaches to control for non-drawn entities on comic book covers. That is [the next chapter](/projects/comics-classifier/restoration/).
2. Reconfigure the training dataset to be more balanced.
