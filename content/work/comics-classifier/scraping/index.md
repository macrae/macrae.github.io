---
title: Web Scraping by a Data Scientist
slug: scraping
date: 2020-05-24
status: published
order: 2
wp_id: 44
wp_link: "https://seanmacrae.com/web-scraping-by-a-data-scientist/"
wp_excerpt: "Here I present the lessons I learned while creating a web-scraper module for my ComicsNet project. I don’t consider this module to be a proper Python package at all yet; maybe ever. It is the mildewing tech debt of Data Science. Tech debt, like financial debt, has many forms and, depending on conditions, can be either responsible […]"
wp_categories: [Data Science]
wp_tags: [ComicsNet, Web Scraping]
source: wordpress-rest-v2
updated: 2026-12-12
summary: "Lessons from a deliberately scrappy scraper: JSONL over JSON, an append-only log, and why the data-collection code does not deserve to be a proper package."
disclosure: [summary, prose]
mark: ai-assisted
trail: The scraper
---

ComicsNet needed labeled data, and a lot of it. I got it by scraping [https://www.comics.org](https://www.comics.org) with a module I don’t consider a _proper_ Python package at all yet; maybe ever. These are the lessons from building it:

- store the data as JSONL
- log every step to an append-only file
- learn the site’s URLs before writing code
- treat each kind of page as its own type
- parameterize your `main()`
- print what the job is doing
- don’t get blocked

The module is the first piece of the [ComicsNet](/projects/comics-classifier/motivation/) project.

## Tech debt, on purpose

This scraper is the mildewing tech debt of Data Science. Tech debt, like financial debt, has many forms and can be responsible or ill-advised depending on conditions. Taking out a small business loan to grow inventory and scale distribution is good debt. Financing a shopping spree at Manolo Blahnik on a 30% APR line of credit is terrible debt (well, if you don’t pay it off that month).

I’m never going to obsess over making this component robust. It’s kludgey at times and shows a great disregard for proper software development. My aim is not to support a scraping module for other people. My goal is to curate an extensive and exciting dataset that I can publish and refer to in my modeling work. Labeled data is the most essential piece of any data science project, so this is debt that may pay dividends. I’ll pay the interest, and if the payments get too high, I’ll pay it down.

My bias is to move quickly through the research and development cycle at least once. That way I can find the big unknown-unknowns and chart the general lay of the land. Over-optimizing any one part, especially the first time through, delays understanding the whole problem: the data, the downstream dependencies, the integration complexity, the customer requirements. The best way to expose all of that is to build the thing I want, end-to-end.

So this is for a person who wants to scrape for one purpose: hobbling together a semi-reproducible set of data and labels.

## Store it as JSONL

JavaScript Object Notation (JSON) is a standard data exchange format. A plain JSON file is one array, and the whole array has to be parsed to get at any entry. JSONL is new-line delimited: one record per line.

I picked JSONL because appending is cheap. I wanted to log the scraper’s events at runtime, with a high frequency of I/O. With plain JSON, I would have to read the entire dataset, add the new record, and write it all back.

It helps later, too. For machine learning, JSONL can be treated as an iterable, and one row can be selected without loading the complete dataset into memory. When batch training on large data, it’s useful to pick the next batch straight from the file.

## Keep an append-only log

This is a pro-tip I had to learn the hard way. If your script does a bunch of things repeatedly, don’t wait until you’ve collected everything in memory to write it to disk. Log each step to a file as you go.

You will invariably get snagged by some corner case that fails halfway through the job. With a log, you don’t lose what you’ve already collected. And if you build the application to reason about the log, you can kick the job off again and pick up where it failed.

Here’s a single record in the scraped dataset. Each row in the JSONL file contains an object like this.

```json
{
    "series_name": "Action Comics",
    "title": "Action Comics #1",
    "on_sale_date": "1938-04-18",
    "indicia_frequency": "monthly",
    "issue_indicia_publisher": "Detective Comics, Inc.",
    "issue_brand": "",
    "issue_price": "0.10 USD",
    "issue_pages": "68",
    "format_color": "color",
    "format_dimensions": "standard Golden Age US; then standard Silver Age US; then standard Modern Age US",
    "format_paper_stock": "",
    "format_binding": "saddle-stitched (squarebound #334, 347, 360, 373, 437, 443, 449, 544, 600)",
    "format_publishing_format": "was ongoing series",
    "rating": "",
    "indexer_notes": "Indicia: | In Alter Ego #56 (February 2006), in an interview with Adler, he reports that he painted the colors on the engraving plates for this story. Info added by Craig Delich. | This strip was originally prepared for newspaper publication, cut up and repaged. Black shading used. | Superman wears blue boots. Story continues in Action Comics #2. | Writer credit and synopsis added by Craig Delich. | Lettering credit and synopsis added by Craig Delich. | Synopsis added by Craig Delich. | Lettering credit and synopsis added by Craig Delich. | Marco's uncle is named in issue #4 and his father in issue #5. | Letterer credit, writer credit, and synopsis added by Craig Delich. | Synopsis added by Craig Delich. | Letterer credit added by Craig Delich. | Per Craig Delich, art MIGHT be by Sheldon Moldoff. Synopsis added by Delich. | Inside back cover.",
    "synopsis": "A space vehicle from a destroyed world lands on Earth, and its occupant becomes Superman. In addition, a scientific explanation for this being's powers is given. | Superman delivers a witness to the governor to stop an execution, then stops a wife-beater. Later Superman, as Clark Kent, goes out with Lois, but she earns the wrath of Butch Matson and Superman must save her. Finally, Clark is assigned a story on the South American republic of San Monte. He heads to Washington DC to find out who is behind Senator Barrows pushing legislation which will embroil the United States in a war in Europe by grabbing lobbyist Alex Greer and scaring the truth out of him. | Chuck begins a vendetta aginst the crooked ranch owners who have, by fraud, acquired the range lands he inherited after his father's death. | Zatara and Tong investigate the murders of several railroad detectives and the theft of over $200,000 in loot. | Bret and Cottonball seek to rescue one Samuel Newton, whose daughter was carried off into the jungle by a pack of savage natives. | Sticky swipes some apples and is pursued by the police.  He gets a lucky break to make good his escape. | Marco, his father and his uncle are given an audience with the new Pope. They are sent on a mission to satisfy a request from the Khan of Tartary for priests and men of learning. | When the Boxing Commission runs a dirty fight trainer out of town, he swears his revenge...against Pep. | An international jewel thief arrives in America as a prisoner, but Scoop and Rusty are on hand to witness his escape with the help of his gang lying in wait. | Ken is framed for the murder of a man, and, with the help of Betty and Bobby, sets out to prove his innocence. | Interesting facts about celebrities Fred Astaire, Constance Bennett, Charles Boyer and the comedy team of Wheeler and Woolsey are provided in this illustrated filler.",
    "covers": {
        "Original": {
            "cover_pencils": "Joe Shuster (see notes)",
            "cover_inks": "Joe Shuster (see notes)",
            "cover_colors": "Jack Adler (see notes)",
            "cover_letters": "typeset",
            "cover_genre": "superhero",
            "cover_characters": "Superman [Clark Kent]",
            "cover_keywords": "automobiles",
            "save_to": "./covers/Action Comics: Action Comics #1 Original (1938-04-18).jpg",
            "image_url": "https://files1.comics.org//img/gcd/covers_by_id/0/w400/526.jpg?1510145167273009375"
        }
    }
}
```

The value of the `save_to` key points to a path containing the cover image:

<figure class="sm-figure-narrow"><img alt="Action Comics #1, June 1938: Superman lifting a green car over his head." src="media/Screen-Shot-2020-02-09-at-2.36.16-PM.webp"/></figure>

## Start with Beautiful Soup

If you’re web-scraping in Python, start with BeautifulSoup. It parses HTML (a tree-like data structure) into Python objects. Navigating, searching and modifying parse trees is far more ergonomic than reasoning about strings.

The grappling hook of the `comics_net.webscraper` utility belt is this method. It takes a URL and returns a BS4 object, and it is the workhorse of the whole module.

```python
def get_soup(url: str) -> BeautifulSoup:
    """
    Given a url returns a tree-based interface for parsing HTML.
    """
    html = simple_get(url)
    return BeautifulSoup(html, "html.parser")
```

## Learn the site’s URLs

A URL has a scheme (http:// or https://), a domain (google, stackoverflow, etc.), a top-level domain (.com, .edu, .io) and a path. The path says which page or section of the site you’re on. On some sites the paths are highly interpretable, and then it’s straightforward to navigate programmatically by generating URLs on the fly.

After poking around comics.org, I used the publisher and page as the entry point. The scraper starts on a publisher page, then clicks into links and pulls down data.

```text
https://www.comics.org/publisher/54/?page=1
```

That is publisher 54 (Detective Comics, or DC), page 1. Each publisher page has a table of its published Series with some metadata.

<figure class="sm-screenshot"><img alt="The DC publisher page on comics.org: a table of series with year, issue count, cover gallery link and dates." src="media/Screen-Shot-2020-02-09-at-2.07.03-PM.webp"/></figure>

The “Covers” field links to a Series page. Click through and the path changes.

```text
https://www.comics.org/series/3370/covers/
```

<figure class="sm-screenshot"><img alt="The comics.org series page for ’Mazing Man Special, 1987, with three covers." src="media/Screen-Shot-2020-02-09-at-2.16.02-PM.webp"/></figure>

From the Series page, it was an exercise in mapping over each issue, collecting the links, and following each to its Issue page.

```text
https://www.comics.org/issue/42256/
```

<figure class="sm-screenshot"><img alt="The comics.org issue page for ’Mazing Man Special #1, with price, pages, on-sale date and the cover’s credits." src="media/Screen-Shot-2020-02-09-at-2.23.08-PM.webp"/></figure>

I scraped the cover metadata from the Issue page, then followed its link to the cover image:

```text
https://www.comics.org/issue/42256/cover/4/
```

<figure class="sm-screenshot"><img alt="The comics.org cover page for ’Mazing Man Special #1." src="media/Screen-Shot-2020-02-09-at-2.25.20-PM.webp"/></figure>

Last, download the attached jpeg and log the issue metadata and the image.

## Treat each page as a type

All that navigation meant parsing many different HTML trees. I found it easier to think about each page as a class object with defined attributes, and to write methods that take that type. An issue page is an `issue_soup` object. Knowing what an `issue_soup` has, I could do something particular with it, like parse it for the title. I wrote many methods that take a `BS4` object and return some feature of that page type. For example:

```python
def get_issue_title(issue_soup: BeautifulSoup) -> str:
    """
    Return the title of the issue page.
    """
    return (
        issue_soup.find("title")
        .contents[0]
        .replace("\n", "")
        .strip()
        .split(" :: ")[-1]
        .replace("/", "|")
    )
```

I repurposed this pattern over and over as I poked around and worked out which metadata I could extract, and how.

There’s some real nasty stuff in the webscraper methods that I look back on now and shudder. Making heads or tails of them now? No way! Once again, that’s OK. This isn’t designed to be reusable software. It’s a one-time effort to curate a dataset and do some deep learning.

## Parameterize your `main()`

If you thought `comics_net.webscraper` had some tech debt, you ain’t seen `comics_net.webscraper_main` yet. It takes the relatively well-named methods in the `webscraper` module and composes them into a teetering collection of nested if/else statements, each one handling some one-off, poorly documented detail of the site. It was developed by sheer process of elimination, after much debugging and many failed runs. Edison’s line about finding ways that don’t work is true.

Think about how your URLs are structured before you write it. I converged on a pattern around issue URLs early, and I regret it. A more generic interface would have let the same `main()` run on an artist page or a search results page.

```bash
python3 comics_net/webscraper_main.py\
 --publisher_id 78\
 --publisher_page 84\
 --issue_count 2
```

## Print what the job is doing

Hitting execute and waiting in the dark for your computer to return is no good, especially when the job takes more than a few minutes. Add a progress bar. Add an index count. Add logging messages that just say what you did, like: “Loaded 378 records from s3://comics-net/avengers”. You’ll be thankful once you start cranking your web scraper to run all night.

## And don’t get blocked!

Wait between requests. I added a random pause of 2 to 5 seconds before each one, which in Python is `time.sleep(random.uniform(2, 5))`.
