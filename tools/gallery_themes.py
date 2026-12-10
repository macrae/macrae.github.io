"""Cluster the prompt embeddings into themes, and order the gallery by meaning.

    python tools/gallery_themes.py --sweep      # the k table, nothing written
    python tools/gallery_themes.py --report     # purity, against what is committed
    python tools/gallery_themes.py --dry-run
    python tools/gallery_themes.py              # writes `theme` + `order`

STDLIB ONLY. It reads the float32 cache `gallery_embed.py` leaves behind, so
every line of the algorithm below runs under `make test` with no torch and no
numpy anywhere near it. That is the whole reason the embedding lives in a
separate file.

WHAT THIS REPLACES, AND WHY -- keep this, so nobody re-litigates it.

The previous tool built TF-IDF vectors over the prompt text and ran the same
spherical k-means below on them. Measured by asking whether a theme's members
actually mention the thing the theme is named after:

    x-men 93%  star-wars 87%  cottages 79%  frazetta 78%  ducks 62%
    piggies 52%  impressionist 47%  GAME-BOY 28%  picasso 18%  nintendo 17%

`game-boy` held "mitochondria ocean by salvador dali". The cause is structural,
not a tuning problem: the median prompt is 29 words and 828 of them have fewer
than ten usable terms, so a TF-IDF row is near-empty, near-orthogonal to
everything, and its nearest centroid is close to arbitrary. Raising k split the
big bags and did nothing for the small ones.

LDA was implemented and measured WORSE on the same corpus, for the same reason
-- it infers a per-document topic mixture, and sixteen median tokens is not
enough evidence for a mixture. A first explanation, that shared style
boilerplate dominated its topics, was WRONG: tightening max_df from 0.6 to 0.10
changed the vocabulary by fourteen terms and improved nothing.

HDBSCAN on the embeddings was measured too, and rejected on its noise rate:
min_cluster_size=4 gave a 99%-pure gameboy cluster and left 144 of 336 prompts
unlabelled, and at 6 or 8 it collapsed to one cluster of ~790 at 6% purity. A
43% "unsorted" pill is not a gallery. mana-map reached the same verdict at the
same scale and wrote it down in pilot/deck_map.py: at 71 points HDBSCAN labels
most of the deck noise, which on a printed page is a map with a hole in it.

k-means on the embeddings measured 100% on that same gameboy probe at k=24 and
k=30, and 87% at k=40.

A THEME IS A PROPERTY OF THE PROMPT, NOT OF THE IMAGE. Clustering runs over the
~394 distinct prompts, not the 2,431 images, which is a far better-conditioned
problem and means every take of one prompt carries the same theme by
construction. It is also the unit the series pages already group on.
"""

import argparse
import json
import math
import random
import re
import sys
from collections import Counter
from operator import mul
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import gallery_index  # noqa: E402
import gallery_vectors as gv  # noqa: E402
from sitegen.gallery import series_of  # noqa: E402
from sitegen import facets  # noqa: E402

INDEX = ROOT / "content" / "gallery" / "index.json"
THEMES = ROOT / "content" / "gallery" / "themes.json"
# GENERATED beside the authored one. It holds what each theme was named FROM --
# the terms, the medoid prompt, its nearest neighbours -- which is both the
# author's brief when they rename and the report's definition of what it means
# for an image to be on-topic. A slug cannot serve as that definition: it
# flattens `x-men` and `hyper-realistic` into four parts, none of which match
# the hyphenated tokens the prompts actually contain, and the theme scored 0%.
THEMES_AUTO = ROOT / "content" / "gallery" / "themes-auto.json"

SEED = 20260924
ITERATIONS = 40

# The search window for k, read off the --sweep table rather than guessed.
# Nameable coverage climbs to 77.9% at k=36 and then stops improving while the
# count of themes too small to show a pill keeps growing -- 1 at k=32, 3 at 36,
# 5 at 44, 6 at 50. Past 40 there is nothing left to buy.
K_MIN, K_MAX = 12, 48

# THE BALANCE BOUND, from mana-map's pilot/deck_map.py: grow k until the
# largest cluster is small enough. Measured in IMAGES rather than prompts,
# because a prompt run nineteen times is nineteen tiles and the image is what
# the reader sees. Set from the --sweep table, not guessed: x-men is currently
# 405 of 1,497 = 27.1%, which is the thing this is meant to break up.
MAX_THEME_SHARE = 0.18

# A name is only emitted if this share of the theme's prompts actually contain
# it. THIS IS THE WHOLE FIX: purity stops being something a report checks after
# the fact and becomes the rule that CONSTRUCTS the name, so a `game-boy` that
# only 28% of its members mention can never be emitted again.
#
# 0.60, and lowering it to 0.40 to let `gameboy` through was MEASURED AND
# REVERTED. It did let the word through -- onto the wrong cluster. At 0.40 a
# theme called `gameboy` was 48% on-topic and held beer cans, grenades and a
# thug pig (it is really a consumer-objects-by-brand cluster), while the
# actual Game Boy cluster sat at 79% under a fallback name. That is the
# original complaint reappearing one rung down, and it is worse than having no
# name: a reader trusts a confident label.
#
# So the rule is: name it confidently or label it honestly. A cluster that
# clears the gate gets a name; one that does not gets its medoid prompt, which
# is readable, obviously provisional, and tells the author exactly what to
# rename it to.
MIN_NAME_PRESENCE = 0.60

# HOW MANY UNCLICKABLE THEMES A CHOICE OF k MAY PRODUCE. A theme below
# facets.MIN_MEMBERS renders no pill, so its images are unreachable by topic.
# This has to be a CONSTRAINT rather than part of the objective: tiny themes
# are by definition small, so they cannot move an image-weighted score --
# folding them into it changed the winning k by nothing at all. The balance
# bound is next door for the same reason.
MAX_TINY_THEMES = 2

# HOW BOILERPLATE IS TOLD FROM A SUBJECT, and it is not by frequency. Both
# are common. The difference is SPREAD: "a medium shot of" and "hyper realistic
# pop" are characteristic of a dozen different clusters, because they are this
# archive's house style; "gameboy" and "cottage" are characteristic of one or
# two. A term that clears the presence gate in more than this many clusters
# cannot name any of them, and each gets its own distinguishing term instead --
# which is how six X-Men clusters become storm / dazzler / betsy rather than
# x-men-2 through x-men-7. A flat corpus-frequency ceiling was tried first and
# is wrong: it also excludes `x-men`, which really is the archive's subject.
MAX_TERM_SPREAD = 1

# A term must also be this many times more concentrated here than across the
# corpus. Presence alone let through `medium`, `hair`, `black` and `autumn` --
# terms genuinely in most of a cluster's prompts and useless as names, because
# they are in most of everything else too. A confident wrong name is worse
# than a visibly provisional one: the medoid fallback below at least tells the
# author what the cluster IS.
MIN_NAME_LIFT = 5.0

# A second term joins the name only if it is nearly as characteristic.
SECOND_TERM_RATIO = 0.50
# A bigram beats a unigram at this fraction of its score: "star wars" and
# "game boy" are two tokens and the unigram names are worse.
BIGRAM_PREFERENCE = 0.80

# A PROPER NOUN BEATS A COMMON WORD BY THIS MUCH. The evidence is the output:
# every name in the list a person would actually have chosen was a proper noun
# -- albert-bierstadt, rube-goldberg, betsy-braddock, keanu-reeves, jean-grey,
# alphonse-mucha -- and several of those came from the MEDOID FALLBACK rather
# than from this scorer, which had picked `painting`, `sword`, `grenade` and
# `wars` for the same clusters. A term that a writer capitalised is a term they
# meant as a name.
PROPER_PREFERENCE = 0.50

STOP = set("""the and of in on at to for with from by as is are was were be been
being this that these those it its their his her our your my a an one two very
really quite just more most some any all both each few other such only own same
so than too can will would should could into over under again not no yes but
like has have had who what when where which while there here them they he she
you we us him style styled image picture photo shot render rendering detailed
ultra hyper resolution quality highly realistic looking look made make creating
create scene view background foreground featuring feature shows show single
full half close wide long short small large big new old up down out off
""".split())

WORD = re.compile(r"[a-z][a-z0-9'-]*")


# ---------------------------------------------------------------- clustering


def kmeans(rows, k, seed=SEED, iterations=ITERATIONS):
    """Spherical k-means: cosine similarity on unit rows.

    Deterministic by construction -- k-means++ seeded from a fixed constant and
    a fixed iteration count -- because this writes into a committed file and a
    clustering that drifted between runs would churn the diff every time
    anyone touched it. Rows are unit-length (gallery_vectors asserts it on
    load), so a dot product IS the cosine and the centroid update is a mean
    renormalised back onto the sphere.
    """
    n = len(rows)
    if k > n:
        raise ValueError(f"k={k} exceeds {n} points")
    rng = random.Random(seed)

    # k-means++: first centre at random, each next one chosen with probability
    # proportional to its squared cosine distance from the nearest centre.
    centres = [rows[rng.randrange(n)]]
    while len(centres) < k:
        best = [1.0 - max(sum(map(mul, r, c)) for c in centres) for r in rows]
        total = sum(d * d for d in best)
        if total <= 0:
            centres.append(rows[rng.randrange(n)])
            continue
        target = rng.random() * total
        acc = 0.0
        for i, d in enumerate(best):
            acc += d * d
            if acc >= target:
                centres.append(rows[i])
                break
        else:
            centres.append(rows[-1])

    assign = [0] * n
    for _ in range(iterations):
        moved = False
        for i, r in enumerate(rows):
            best_c, best_s = 0, -2.0
            for c, centre in enumerate(centres):
                s = sum(map(mul, r, centre))
                if s > best_s:
                    best_c, best_s = c, s
            if assign[i] != best_c:
                assign[i], moved = best_c, True
        groups = {}
        for i, c in enumerate(assign):
            groups.setdefault(c, []).append(rows[i])
        for c in range(k):
            if groups.get(c):
                centres[c] = gv.centroid(groups[c])
            # An EMPTY cluster keeps its centre rather than being reseeded.
            # Reseeding would make the result depend on iteration count in a
            # way that is invisible from the outside.
        if not moved:
            break
    return assign, centres


# ------------------------------------------------------------------- naming


CAP = re.compile(r"\b[A-Z][A-Za-z0-9'-]*(?:\s+[A-Z][A-Za-z0-9'-]*)*")


def proper_of(text):
    """Lowercased capitalised runs -- the things a writer meant as names.

    The first word of a sentence is capitalised by grammar rather than by
    intent, so a run that starts one is only kept from its second word on.
    That single rule is what stops "A medium shot of" contributing "A".
    """
    out = set()
    for m in CAP.finditer(text):
        words = m.group(0).split()
        if m.start() == 0 or text[max(0, m.start() - 2):m.start()].strip().endswith((".", "!", "?")):
            words = words[1:]
        words = [w for w in words if w.lower() not in STOP and len(w) > 2]
        # PAIRS ONLY. A lone capitalised word is too weak a signal: "Wars"
        # from "Star Wars" and "Grenade" from a sentence opener both counted
        # as names and kept `wars` and `grenade` as theme names. "star wars"
        # is a name; "wars" is a common noun that happened to be capitalised.
        for i in range(len(words) - 1):
            out.add(" ".join(w.lower() for w in words[i:i + 2]))
    return out


def terms_of(text):
    """Unigrams and bigrams, stop-words dropped from the unigrams."""
    words = [w for w in WORD.findall(text.lower()) if len(w) > 2]
    uni = [w for w in words if w not in STOP]
    bi = [f"{a} {b}" for a, b in zip(words, words[1:])
          if a not in STOP and b not in STOP]
    return set(uni) | set(bi)


def proper_set(texts):
    out = set()
    for text in texts.values():
        out |= proper_of(text)
    return out


def candidates(members, texts, global_df, total, proper=frozenset()):
    """Terms most of this cluster's prompts contain, best first.

    The shape is mana-map's analysis/cluster_regions.py::name_cluster_ability
    -- score a term by how much more common it is here than in the corpus. The
    change that matters is what `cluster_freq` counts: the SHARE OF THE
    CLUSTER'S PROMPTS containing the term, not the term's weight in a centroid.
    Centroid weight is what produced `glass-powered-metal`; document frequency
    is what produces `gameboy`.

    Global frequency is counted over DISTINCT PROMPTS, never over images. A
    prompt run nineteen times would otherwise inflate its own terms' global
    frequency and suppress exactly the terms that should name its cluster.
    """
    df = Counter()
    for key in members:
        df.update(terms_of(texts[key]))
    scored = []
    for term, count in df.items():
        presence = count / len(members)
        if presence < MIN_NAME_PRESENCE:
            continue
        lift = presence / max(global_df.get(term, 0) / total, 1.0 / total)
        if " " in term:
            lift /= BIGRAM_PREFERENCE  # prefer "star wars" over "wars"
        if term in proper:
            lift /= PROPER_PREFERENCE  # prefer "albert bierstadt" over "tree"
        if lift < MIN_NAME_LIFT:
            continue
        scored.append((lift, presence, term))
    scored.sort(reverse=True)
    return scored


def name_clusters(groups, texts, global_df, total, order, proper=frozenset(),
                  strict=True):
    """Name every cluster, in one pass over all of them.

    It has to be all of them at once: whether a term is a subject or house
    style is a fact about the WHOLE clustering, not about any one cluster, and
    that is the fact MAX_TERM_SPREAD measures.
    """
    scored = {c: candidates(groups[c], texts, global_df, total, proper)
              for c in groups}
    # SPREAD IS COUNTED PER WORD, not per term, because a bigram will otherwise
    # smuggle house style past the check by pairing it with a subject: `storm
    # comiccore` is characteristic of exactly one cluster and outscores `storm`
    # alone, so the boilerplate rides into the name on its coat-tails. That is
    # how `x-men hyper-realistic` was picked on the real corpus.
    spread = Counter()
    for rows in scored.values():
        seen = set()
        for _, _, term in rows:
            seen.update(term.split())
        for word in seen:
            spread[word] += 1

    picks = {}
    for c in order:
        own = [(lift, term) for lift, _, term in scored[c]
               if all(spread[w] <= MAX_TERM_SPREAD for w in term.split())]
        if not own:
            picks[c] = None
            continue
        top_lift, top = own[0]
        # A LONE COMMON WORD IS NOT A NAME. The evidence is this tool's own
        # output: the scorer called four clusters `painting`, `sword`,
        # `grenade` and `wars`, while the medoid fallback -- which it was
        # overriding -- called them things a person would have chosen, like
        # `foggy-morning-fireplace` and `keanu-reeves-jedi`. So the scorer only
        # wins when it has found a NAME: a capitalised term, or a phrase.
        # Otherwise the medoid, which is at least a real prompt, keeps the
        # cluster.
        # PRESENTATION ONLY, and `strict` is why. This rule decides whether a
        # name is good enough to show; it must not decide how many clusters
        # there are. It did: the k selector scores "images in a nameable
        # theme", so tightening this made every k look worse, the objective
        # changed shape, and k fell from 33 to 22 -- the whole gallery got
        # coarser as a side effect of a naming rule. The selector now asks
        # only whether a cluster SHARES A TERM, which is a fact about the
        # cluster; the rest is about the label.
        if strict and " " not in top and top not in proper:
            picks[c] = None
            continue
        chosen = [top]
        for lift, term in own[1:]:
            if lift < top_lift * SECOND_TERM_RATIO:
                break
            # Overlap is judged WORD BY WORD, not on whole strings. "star
            # wars" and "wars episode" contain neither the other, and joining
            # them gave `star-wars-wars-episode`; so did
            # `magenta-yellow-cyan-magenta` and
            # `pigeons-daylight-courtyard-pigeons`.
            have = {w for p in chosen for w in p.split()}
            if have & set(term.split()):
                continue
            chosen.append(term)
            break
        picks[c] = chosen
    return picks


def slugify(parts):
    text = "-".join(parts)
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


# ----------------------------------------------------------------- ordering


def chain(rows, start):
    """Greedy nearest-neighbour walk: each step takes the closest unvisited.

    This is what "order by distance from each other" means operationally.
    Sorting by distance to a centroid would put the two most EXTREME members at
    opposite ends and say nothing about adjacency -- two prompts equidistant
    from a centroid can be antipodal. A chain optimises the thing actually
    asked for, which is that neighbours look alike.

    Greedy can strand a point and force one long jump near the end. At this
    scale that is a handful of seams in the whole gallery, and 2-opt refinement
    would buy a little smoothness for another page of code and another
    determinism surface to defend.
    """
    n = len(rows)
    order = [start]
    left = set(range(n)) - {start}
    while left:
        last = rows[order[-1]]
        # Ties break on index, so the walk is a function of the vectors alone.
        nxt = max(left, key=lambda i: (sum(map(mul, last, rows[i])), -i))
        order.append(nxt)
        left.discard(nxt)
    return order


# --------------------------------------------------------------------- main


def build_corpus(data):
    """prompt key -> {text, images}, for every image with a text prompt."""
    keys = {}
    for img in data["images"]:
        key = series_of(img)
        if key.startswith("job:"):
            continue
        keys.setdefault(key, []).append(img)
    return keys


def live_ids_of(data):
    return {i["id"] for i in data["images"] if i.get("status") != "archived"}


def fit_keys_for(corpus, vecs, live_ids):
    """The prompts the model is fit on: those with at least one KEPT take.

    A prompt every take of which has been archived must not steer the
    clustering -- it contributes a point, pulls a centroid, and can take a
    cluster of its own that nobody can ever see on the page. One surviving
    take is enough to stay in, because one take is still on screen.

    A prompt is the unit either way, so a kept prompt counts ONCE however many
    of its takes were archived; the archived takes are not votes.
    """
    return sorted(k for k, imgs in corpus.items()
                  if k in vecs and any(i["id"] in live_ids for i in imgs))


def absorb_tiny(groups, centres, vecs, corpus, live_ids):
    """Fold any theme too small to show a pill into its nearest neighbour.

    A theme below facets.MIN_MEMBERS renders no pill, so its images cannot be
    reached by topic at all. Capping k to avoid producing any was the first
    attempt and it is the wrong lever: it made the WHOLE gallery coarser to
    suppress three fragments of one or two images, and coarse is the original
    complaint. Absorbing them instead buys fine granularity where the corpus
    supports it and costs nothing where it does not.

    Deterministic: smallest first, each into the nearest surviving centroid by
    cosine, ties broken on cluster index.
    """
    def size(c):
        return sum(len([i for i in corpus[key] if i["id"] in live_ids])
                   for key in groups[c])

    live = dict(groups)
    cen = dict(centres)
    while len(live) > 1:
        tiny = [c for c in live if size(c) < facets.MIN_MEMBERS]
        if not tiny:
            break
        c = min(tiny, key=lambda c: (size(c), c))
        rest = [o for o in live if o != c]
        host = max(rest, key=lambda o: (gv.dot(cen[c], cen[o]), -o))
        live[host] = live[host] + live[c]
        cen[host] = gv.centroid([vecs.get(k) for k in live[host]])
        del live[c], cen[c]
    return live, cen


def fit(vecs, fit_keys, k, corpus=None, live_ids=None):
    rows = [vecs.get(key) for key in fit_keys]
    assign, centres = kmeans(rows, k)
    groups = {}
    for key, c in zip(fit_keys, assign):
        groups.setdefault(c, []).append(key)
    centres = {c: centres[c] for c in groups}
    if corpus is not None:
        groups, centres = absorb_tiny(groups, centres, vecs, corpus, live_ids)
    return groups, centres


def named_coverage(groups, corpus, texts, global_df, total, live_ids):
    """(images in a theme that cleared the presence gate, images, unnamed).

    THE SELECTOR. mana-map's balance bound cannot choose k here and the sweep
    says so: this corpus is already balanced at k=12, where the largest theme
    holds 17.5%. Their bound exists for a cluster that swallows the map; the
    embedding space does not produce one. The bound stays as a CONSTRAINT --
    it costs nothing and protects a future corpus that does -- but something
    else has to pick k.

    That something is the presence gate itself. A theme nobody can name after
    a term 60% of its members contain is a theme that is still too coarse,
    which is the reported complaint in one sentence. So: maximise the share of
    images sitting in a theme that is BOTH nameable AND big enough to show a
    pill, and break ties toward the smaller k, because fewer, bigger themes
    make a better panel.

    The second half of that test was missing at first and it mattered. Purely
    nameable coverage peaked at k=36, where the X-Men had shattered into
    seventeen themes and seven of them held fewer than five images -- pure,
    perfectly named, and invisible, because the panel does not render a pill
    below facets.MIN_MEMBERS.
    """
    # strict=False: coherence, not presentability -- see name_clusters.
    picks = name_clusters(groups, texts, global_df, total, sorted(groups),
                          proper_set(texts), strict=False)
    named = unnamed = 0
    for c, keys in groups.items():
        n = sum(len([i for i in corpus[key] if i["id"] in live_ids])
                for key in keys)
        # REACHABLE, not merely nameable. A theme under facets.MIN_MEMBERS
        # renders no pill, so its images cannot be reached by topic at all --
        # which is worse for a reader than sitting in a slightly broader theme
        # that does show one. Counting them as a win is what drove k to 36 and
        # split the X-Men into seventeen fragments, seven of them too small to
        # click.
        if picks[c] and n >= facets.MIN_MEMBERS:
            named += n
        elif not picks[c]:
            unnamed += 1
    return named, unnamed


def _measure(vecs, fit_keys, corpus, live_ids, texts, global_df, k):
    groups, centres = fit(vecs, fit_keys, k, corpus, live_ids)
    sizes = [sum(len([i for i in corpus[key] if i["id"] in live_ids])
                 for key in keys) for keys in groups.values()]
    named, unnamed = named_coverage(groups, corpus, texts, global_df,
                                    len(fit_keys), live_ids)
    total = sum(sizes)
    return {
        "k": k, "groups": groups, "centres": centres,
        "share": max(sizes) / total, "total": total,
        "named": named, "coverage": named / total, "unnamed": unnamed,
        "small": sum(1 for s in sizes if s < facets.MIN_MEMBERS),
    }


def sweep(vecs, fit_keys, corpus, live_ids, texts, global_df):
    print(f"{len(fit_keys)} prompts, "
          f"{sum(len([i for i in corpus[k] if i['id'] in live_ids]) for k in fit_keys)} images\n")
    print("   k   largest  share   named   unnamed  under-5  balance")
    for k in range(K_MIN, K_MAX + 1, 2):
        m = _measure(vecs, fit_keys, corpus, live_ids, texts, global_df, k)
        ok = ("OK" if m["share"] <= MAX_THEME_SHARE
                       and m["small"] <= MAX_TINY_THEMES else "-")
        print(f"  {k:3}   {int(m['share']*m['total']):6}  {m['share']:5.1%}  "
              f"{m['coverage']:6.1%}  {m['unnamed']:7}  {m['small']:6}   {ok}")
    print(f"\n  named   = share of images in a theme some term clears "
          f"{MIN_NAME_PRESENCE:.0%} presence on -- THE SELECTOR")
    print(f"  balance = largest theme within {MAX_THEME_SHARE:.0%} AND at "
          f"most {MAX_TINY_THEMES} theme(s) under {facets.MIN_MEMBERS} images "
          f"(no pill); constraints, not the chooser")


def choose_k(vecs, fit_keys, corpus, live_ids, texts, global_df):
    """The k with the most images in a nameable theme, respecting the bound."""
    best = None
    for k in range(K_MIN, K_MAX + 1):
        m = _measure(vecs, fit_keys, corpus, live_ids, texts, global_df, k)
        if m["share"] > MAX_THEME_SHARE:
            continue
        # Ties toward the smaller k: `-k` is the second sort key, so a later k
        # only wins by covering strictly more images.
        if best is None or (m["coverage"], -k) > (best["coverage"], -best["k"]):
            best = m
    if best is None:
        raise SystemExit(
            f"no k in [{K_MIN}, {K_MAX}] keeps the largest theme under "
            f"{MAX_THEME_SHARE:.0%} of images with at most "
            f"{MAX_TINY_THEMES} theme(s) below {facets.MIN_MEMBERS} images")
    return best


def load_renames():
    if not THEMES.exists():
        return {}, {}
    data = json.loads(THEMES.read_text(encoding="utf-8"))
    return data.get("renames") or {}, data.get("aliases") or {}


def name_needles(name):
    """What it means for a prompt to "mention" a theme called `name`.

    A slug is a lossy rendering of the terms it was built from, so this has to
    put them back. `facets._words` keeps hyphens, so `x-men` is ONE token and
    splitting the slug on hyphens matches nothing -- which scored x-men at 0%
    the first time this ran. Both the hyphen and space forms are needed, plus
    the parts, plus a naive singular so `ducks` finds `duck`.
    """
    parts = [p for p in name.split("-") if p]
    out = {name, " ".join(parts)}
    for p in parts:
        if len(p) > 2:
            out.add(p)
            if p.endswith("s") and len(p) > 3:
                out.add(p[:-1])
    # Adjacent pairs, so a three-word slug still matches the phrase it came
    # from when the middle word is what a prompt actually writes.
    for a, b in zip(parts, parts[1:]):
        out.add(f"{a} {b}")
    # THE CLOSED-UP SPELLING. `game-boy` scored 0% until this was added: the
    # prompts write `gameboy`, one token, so neither the hyphen form, the
    # space form nor the parts matched a single one of its 108 images.
    if len(parts) > 1:
        out.add("".join(parts))
    return sorted(out)


def purity(images, name, aliases, auto):
    """The share of a theme's images whose prompt mentions the theme's name.

    Matched with facets.lexicon_hits, so the report, the naming and the panel
    agree on what "mentions" means by construction -- including the whole-word
    rule that keeps "goldfish" out of gold.
    """
    if name in ("unsorted", "(none)"):
        return None
    # A MEDOID FALLBACK IS A LABEL, NOT A CLAIM, and scoring it as though it
    # were a name is what made a refit look like a regression: three of the
    # biggest themes read 12-18% purely because the slug came off a medoid
    # prompt and nothing ever asserted the rest of the cluster contained it.
    # Themes whose name the tool actually stands behind carry `terms`; the
    # rest are reported as unscored, the way `unsorted` already was.
    needles = aliases.get(name) or auto.get(name, {}).get("terms")
    if not needles:
        return None
    hits = sum(1 for i in images if facets.lexicon_hits(i, {name: needles}))
    return hits / len(images) if images else 0.0


def report(data, aliases, auto):
    live = [i for i in data["images"] if i.get("status") != "archived"]
    by = {}
    for i in live:
        by.setdefault(i.get("theme") or "(none)", []).append(i)
    print(f"{len(live)} non-archived images in {len(by)} themes\n")
    print("  images  on-topic  theme")
    rows = []
    for name, imgs in by.items():
        p = purity(imgs, name, aliases, auto)
        rows.append((p if p is not None else -1, len(imgs), name))
    for p, n, name in sorted(rows):
        shown = " label" if p < 0 else f"{p:6.0%}"
        print(f"  {n:6}  {shown}    {name}")
    scored = [(p, n) for p, n, _ in rows if p >= 0]
    if scored:
        weighted = sum(p * n for p, n in scored) / sum(n for _, n in scored)
        flat = sum(p for p, _ in scored) / len(scored)
        # Both, because they answer different questions. Image-weighted is
        # what a reader browsing the grid experiences; per-theme is what the
        # clusterer optimised, and a big gap means one heavily re-run prompt
        # is carrying (or sinking) a theme on its own.
        unscored = [(n, name) for p, n, name in rows if p < 0]
        print(f"\n  image-weighted purity across {len(scored)} NAMED themes: "
              f"{weighted:.1%}")
        print(f"  per-theme mean:                              {flat:.1%}")
        if unscored:
            print(f"  {len(unscored)} theme(s) carrying a medoid LABEL rather "
                  f"than a name ({sum(n for n, _ in unscored)} images) are not "
                  f"scored:")
            for n, name in sorted(unscored, reverse=True)[:6]:
                print(f"      {n:5}  {name}")


def rename_only(data, renames, auto, dry_run=False):
    """Apply renames to the fit already on disk. No embeddings, no torch.

    A refit applies renames as it writes, but a refit is a heavy, separate
    decision -- it needs the other venv and can move prompts between themes.
    Naming is not. This maps `theme` through the renames in index.json
    (merge-safe, owning only that field) and re-keys the brief to match, so
    the next real refit sees the same names it would have produced itself.
    """
    present = Counter(i.get("theme") for i in data["images"])
    unmatched = sorted(a for a in renames if a not in present and a not in auto)
    moving = {a: b for a, b in renames.items() if a in present and a != b}
    for a, b in sorted(moving.items()):
        print(f"  {present[a]:5}  {a:<34} -> {b}")
    if unmatched:
        print(f"\n{len(unmatched)} rename(s) match no theme and do NOT apply: "
              f"{', '.join(unmatched)}")
    if not moving:
        print("nothing to rename")
        return 0
    if dry_run:
        print("\n--dry-run: nothing written")
        return 0
    updates = {i["id"]: {"theme": moving[i["theme"]], "_status_seen": i.get("status")}
               for i in data["images"] if i.get("theme") in moving}
    written, unseen, concurrent = gallery_index.write_fields(updates, ("theme",))
    if THEMES_AUTO.exists():
        brief = json.loads(THEMES_AUTO.read_text(encoding="utf-8"))
        brief["themes"] = dict(sorted(
            (moving.get(name, name), rec) for name, rec in brief["themes"].items()))
        THEMES_AUTO.write_text(json.dumps(brief, indent=2, ensure_ascii=False),
                               encoding="utf-8")
    print(f"\nrenamed `theme` on {written} images -> {INDEX.relative_to(ROOT)}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("-k", type=int, help="pin k; the balance bound is not consulted")
    ap.add_argument("--sweep", action="store_true", help="print the k table and stop")
    ap.add_argument("--report", action="store_true",
                    help="purity of the themes already in index.json, and stop")
    ap.add_argument("--rename-only", action="store_true",
                    help="apply themes.json renames to the current fit "
                         "without re-clustering, and stop")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    data = json.loads(INDEX.read_text(encoding="utf-8"))
    renames, aliases = load_renames()
    auto = (json.loads(THEMES_AUTO.read_text(encoding="utf-8")).get("themes")
            if THEMES_AUTO.exists() else {}) or {}

    if args.report:
        report(data, aliases, auto)
        return 0

    if args.rename_only:
        return rename_only(data, renames, auto, dry_run=args.dry_run)

    vecs = gv.load()
    corpus = build_corpus(data)
    live_ids = live_ids_of(data)

    # FIT on the prompts of non-archived images only -- the archived ones are
    # curation rejects and must not steer the panel. ASSIGN everything,
    # archived included, so un-archiving never leaves an image themeless.
    fit_keys = fit_keys_for(corpus, vecs, live_ids)
    missing = sorted(k for k in corpus if k not in vecs)
    # SAY THE EXCLUSION OUT LOUD, every run. A model fit on a selection is only
    # trustworthy if you can see which selection, and archiving is continuous --
    # the curation server is usually running while this is. Silence here means
    # nobody notices the day the themes stop describing what is on screen.
    excluded = [k for k in corpus if k in vecs and k not in fit_keys]
    n_live = sum(len([i for i in corpus[k] if i["id"] in live_ids])
                 for k in fit_keys)
    n_arch = sum(len(corpus[k]) for k in excluded)
    print(f"fitting on {len(fit_keys)} prompts / {n_live} kept images")
    print(f"  excluded {len(excluded)} prompt(s) whose every take is archived "
          f"({n_arch} images)")
    print(f"  archived takes of KEPT prompts are excluded from the fit too "
          f"and still get a theme, so un-archiving one is never themeless")

    if missing:
        raise SystemExit(
            f"{len(missing)} prompt(s) are not in the embedding cache, e.g. "
            f"{missing[0][:60]!r}\nRun:  python tools/gallery_embed.py")

    # The PARAMETER-STRIPPED text, from the cache. Naming off the raw prompt
    # produced `medium-expressive-stylize` and `hyper-realistic-pop-stylize-niji`
    # -- Midjourney flags and shared style boilerplate, not subjects.
    texts = {key: (vecs.prompts.get(key)
                   or corpus[key][0].get("prompt") or "") for key in corpus}
    global_df = Counter()
    for key in fit_keys:
        global_df.update(terms_of(texts[key]))

    if args.sweep:
        sweep(vecs, fit_keys, corpus, live_ids, texts, global_df)
        return 0

    if args.k:
        k = args.k
        groups, centres = fit(vecs, fit_keys, k, corpus, live_ids)
        print(f"k={k} pinned; the selector was not consulted")
    else:
        m = choose_k(vecs, fit_keys, corpus, live_ids, texts, global_df)
        k, groups, centres = m["k"], m["groups"], m["centres"]
        print(f"k={k} chosen: {m['coverage']:.0%} of images land in a theme "
              f"nameable at {MIN_NAME_PRESENCE:.0%} presence "
              f"(largest theme {m['share']:.1%}, bound {MAX_THEME_SHARE:.0%})")

    # ---- name, biggest theme first so it keeps the truest name on a collision

    order_by_size = sorted(groups, key=lambda c: -sum(
        len([i for i in corpus[key] if i["id"] in live_ids]) for key in groups[c]))
    picks = name_clusters(groups, texts, global_df, len(fit_keys),
                          order_by_size, proper_set(texts))
    names, used, unnamed, terms_of_theme = {}, set(), [], {}
    for c in order_by_size:
        picked = picks[c]
        if picked:
            base = slugify(picked)
        else:
            # NO TERM CLEARS THE PRESENCE GATE. Say so with an ugly name rather
            # than handing the author a confident wrong one -- that is the
            # failure this whole rewrite exists to end.
            rows = [vecs.get(key) for key in groups[c]]
            med = texts[groups[c][gv.medoid(rows)]]
            # THE MEDOID'S OPENING WORDS. Scoring its terms by rarity and
            # taking the rarest was tried and is WORSE: the rarest word in a
            # prompt is usually an incidental detail, so the Rube Goldberg
            # cluster became `antenna-strings-barbells-ink` and a cluster of
            # skulls became `above-purple-align-constellations`. A prompt
            # states its subject at the front, which is the same finding that
            # set the lexicon facets' `head` scope.
            # Drop the house style first. `gallery_embed` records the phrases
            # it stripped before embedding, and the same ones are noise in a
            # name: without this, five themes were called `medium-<something>`
            # because "A medium shot of" opens a third of the corpus.
            for phrase in (vecs.meta.get("boilerplate") or ()):
                med = re.sub(r"\b" + r"\W+".join(
                    re.escape(w) for w in phrase.split()) + r"\b",
                    " ", med, flags=re.I)
            words = [w for w in WORD.findall(med.lower()) if w not in STOP]
            base = slugify(words[:3]) or "theme"
            if base in used or not words:
                base = slugify(words[:4]) or "theme"
            unnamed.append(c)
        name, n = base, 2
        while name in used:
            name, n = f"{base}-{n}", n + 1
        used.add(name)
        names[c] = name
        # The terms AS MATCHED, not as slugified -- this is what `--report`
        # scores against, so a name and its verification cannot drift apart.
        # A bigram is recorded ALONGSIDE its words, not instead of them:
        # `x-men hyper-realistic` is matched as a contiguous substring and the
        # cluster's prompts say "from the X-men in a fez", which scored a
        # genuinely-X-Men theme at 0%. The baseline this is compared against
        # expands a name into its parts too, so expanding here is what makes
        # the two numbers measure the same thing.
        expanded = []
        for term in (picked or []):
            expanded.append(term)
            expanded.extend(w for w in term.split() if len(w) > 2)
        terms_of_theme[c] = sorted(set(expanded))

    # ---- author overrides
    unmatched = [a for a in renames if a not in used]
    names = {c: renames.get(n, n) for c, n in names.items()}

    # ---- order: chain the themes, then chain the prompts inside each
    cen_rows = [gv.centroid([vecs.get(key) for key in groups[c]])
                for c in sorted(groups)]  # absorb_tiny may leave gaps in ids
    biggest = max(range(len(cen_rows)),
                  key=lambda i: (sum(len(corpus[key]) for key in groups[sorted(groups)[i]]), -i))
    theme_order = chain(cen_rows, biggest)

    seq = []
    for ti in theme_order:
        c = sorted(groups)[ti]
        keys = groups[c]
        rows = [vecs.get(key) for key in keys]
        start = gv.medoid(rows)
        for pi in chain(rows, start):
            seq.append((c, keys[pi]))

    # ---- write
    themed = 0
    order_n = 0
    assigned = {}
    for c, key in seq:
        for img in sorted(corpus[key],
                          key=lambda i: (i.get("date") or "0000-00-00", i["file"]),
                          reverse=True):
            assigned[img["id"]] = (names[c], order_n)
            order_n += 1

    # Prompt-less images (an image prompt alone, no text) cannot be clustered.
    # They keep a theme of `unsorted` and sort after everything else.
    for img in data["images"]:
        if img["id"] not in assigned:
            assigned[img["id"]] = ("unsorted", order_n)
            order_n += 1

    sizes = Counter()
    for img in data["images"]:
        name, o = assigned[img["id"]]
        if img.get("status") != "archived":
            sizes[name] += 1
        themed += 1

    for name, n in sizes.most_common():
        c = next((c for c in names if names[c] == name), None)
        ex = ""
        if c is not None:
            rows = [vecs.get(key) for key in groups[c]]
            ex = texts[groups[c][gv.medoid(rows)]][:64]
        print(f"  {n:5}  {name:<28} {ex}")

    if unnamed:
        print(f"\n{len(unnamed)} theme(s) had no term in "
              f"{MIN_NAME_PRESENCE:.0%} of their prompts and are named after "
              f"their medoid. Rename them in {THEMES.name}.")
    if unmatched:
        print(f"\n{len(unmatched)} rename(s) in {THEMES.name} matched no "
              f"theme and did NOT apply: {', '.join(sorted(unmatched))}")

    if args.dry_run:
        print("\n--dry-run: nothing written")
        return 0

    # MERGE, never overwrite the file wholesale. The curation server writes
    # index.json whenever the author clicks the X on a tile, and it runs while
    # they work; a whole-file write taken from a read minutes earlier silently
    # restores anything they archived in between. This tool owns `theme` and
    # `order` and touches nothing else.
    updates = {}
    for img in data["images"]:
        name, o = assigned[img["id"]]
        updates[img["id"]] = {"theme": name, "order": o,
                              "_status_seen": img.get("status")}
    written, unseen, concurrent = gallery_index.write_fields(
        updates, ("theme", "order"))
    if concurrent:
        print(f"note: {concurrent} image(s) were re-filed by the curation "
              f"server while this ran; their new status is kept")
    if unseen:
        print(f"note: {len(unseen)} image(s) vanished from the index while "
              f"this ran and were not written")

    brief = {}
    for c, name in names.items():
        rows = [vecs.get(key) for key in groups[c]]
        med = gv.medoid(rows)
        centre = gv.centroid(rows)
        near = sorted(range(len(rows)),
                      key=lambda i: (-gv.dot(rows[i], centre), i))[:4]
        brief[name] = {
            "terms": terms_of_theme.get(c) or [],
            "exemplar": texts[groups[c][med]][:200],
            "also": [texts[groups[c][i]][:120] for i in near if i != med][:3],
            "prompts": len(groups[c]),
            "images": sizes.get(name, 0),
        }
    THEMES_AUTO.write_text(json.dumps(
        {"_comment": [
            "GENERATED by tools/gallery_themes.py. Do not edit -- a re-run",
            "overwrites it. Rename a theme in themes.json instead; this file",
            "is the brief for doing that, and the definition --report scores",
            "each theme against.",
        ],
         "k": k,
         # WHAT THIS FIT SAW. The build compares it against the index to say
         # whether the themes still describe the selection -- archiving is
         # continuous here and a model nobody refits quietly stops matching
         # what is on screen.
         "fit": {"prompts": len(fit_keys),
                 "images": sum(len([i for i in corpus[key]
                                    if i["id"] in live_ids])
                               for key in fit_keys),
                 "keys": sorted(fit_keys)},
         "themes": dict(sorted(brief.items()))},
        indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\nwrote `theme` + `order` onto {written} images -> "
          f"{INDEX.relative_to(ROOT)}")
    print(f"wrote the naming brief -> {THEMES_AUTO.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
