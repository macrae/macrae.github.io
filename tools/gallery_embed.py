"""Embed the gallery's distinct prompts. THE ONLY FILE HERE THAT NEEDS TORCH.

Run it by hand, never from `make site`:

    python tools/gallery_embed.py            # re-execs into mana-map's venv
    python tools/gallery_embed.py --verify   # prove incremental == full

WHY THIS IS A SEPARATE INTERPRETER AND NOT AN EXTRA. The site venv is 3.12 and
has no numpy; the working, already-cached sentence-transformers stack is
mana-map's 3.10. Putting torch in this repo's pyproject.toml would make "no
torch in the renderer's dependency graph" a claim about which extras CI happens
to install, rather than a structural fact -- and `make site`'s hermeticity is
the repo's central promise. A separate interpreter is a fence you cannot walk
through by accident. It costs one path, read from $GALLERY_EMBED_PYTHON.

WHAT IS PINNED, AND WHY EACH ONE.

  device="cpu"     THE IMPORTANT ONE. sentence-transformers picks MPS on this
                   machine when you pass no device, which is what mana-map
                   does -- it makes no cross-machine reproducibility claim and
                   can afford not to. This writes into a COMMITTED file that CI
                   byte-diffs, so a vector whose value depends on which machine
                   ran it is a liability. CPU costs 8 seconds.
  batch_size=1     With no padding, row i is a pure function of text i, so an
                   incremental run and a full re-embed are bit-identical. That
                   is what makes the per-row cache below sound rather than
                   merely plausible. --verify measures it.
  threads=1        Multithreaded GEMM does not fix its reduction order.
  revision         Recorded in the index. An upstream model-card update would
                   otherwise silently change every vector.

THE CACHE IS KEYED PER ROW, NOT PER CORPUS. The key is the prompt key -- the
same `series_of()` the series pages group on, imported rather than restated. A
whole-corpus hash would re-embed all 336 prompts the moment one new image
landed, and every theme could reassign for no reason anybody could review.
Adding forty images with three new prompts embeds three prompts.
"""

import argparse
import json
import os
import re
from collections import Counter
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

MODEL = "all-MiniLM-L6-v2"

# STRIP THE HOUSE STYLE BEFORE EMBEDDING. A third of these prompts end in the
# same style suffix -- "hyper-realistic pop comiccore cinematic" is in 116 of
# 394 distinct prompts, "a medium shot of" in 74 -- and in a 29-word prompt
# that is a third of the text. MiniLM then reads
#
#   A medium shot of Storm from the X-men: Hyper-realistic pop, comiccore
#   A medium shot of Apocalypse from the X-men: Hyper-realistic pop, comiccore
#
# as near-identical, so the clustering groups by HOW A PROMPT IS WRITTEN rather
# than what it depicts. That is why one 80-image theme held 43 different
# characters, and why an Art Deco butterfly sat beside a 35mm room.
#
# MEASURED over a probe of 48 prompts naming exactly one X-Men character, and
# a second independent probe of 95 naming one of ten subjects (Game Boys,
# solarpunk, piggies, Bierstadt, Frazetta, Star Wars, hammam, ducks, cottages,
# Tim Jacobus), scoring mean same-label similarity minus mean different-label:
#
#   min_df   phrases   x-men sep   subject sep
#   raw          0       0.168       0.314
#   0.04         5       0.254       0.300
#   0.08         2       0.254       0.307
#   0.10-0.16    3       0.322       0.307     <- plateau
#   0.20         1       0.229       0.307
#
# 0.12 sits in the middle of the plateau. The subject probe stays flat, which
# is what says this is not overfitted to the X-Men: stripping helps the
# template-dominated clusters and costs nothing on the ones that were fine.
# Truncating to the opening 25 words instead was tried and barely moved it
# (0.145), so the boilerplate is not simply at the end.
BOILERPLATE_MIN_DF = 0.12
BOILERPLATE_LEN = (3, 8)
DEFAULT_PYTHON = Path("/Users/michellemacrae/mana-map/.venv/bin/python")


def reexec_if_needed(argv):
    """Hand ourselves to an interpreter that has sentence-transformers.

    Re-exec is magic, so it announces itself. --no-reexec prints the command
    and exits instead, for anyone who would rather run it themselves.
    """
    try:
        import sentence_transformers  # noqa: F401
        return
    except ImportError:
        pass
    if os.environ.get("_GALLERY_EMBED_REEXEC"):
        raise SystemExit(
            "re-exec'd into an interpreter that still cannot import "
            "sentence_transformers -- fix the path and try again")
    python = Path(os.environ.get("GALLERY_EMBED_PYTHON") or DEFAULT_PYTHON)
    if "--python" in argv:
        python = Path(argv[argv.index("--python") + 1])
    if "--no-reexec" in argv or not python.exists():
        print(f"this needs sentence-transformers, which {sys.executable} "
              f"does not have.\nRun:\n\n  {python} {' '.join(sys.argv)}\n",
              file=sys.stderr)
        raise SystemExit(2)
    print(f"[re-exec] {python}", file=sys.stderr)
    os.environ["_GALLERY_EMBED_REEXEC"] = "1"
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    os.execv(str(python), [str(python), str(Path(__file__).resolve())] + argv)


TOKEN = re.compile(r"[A-Za-z0-9'-]+")


def boilerplate(texts, min_df=BOILERPLATE_MIN_DF, span=BOILERPLATE_LEN):
    """Word runs that recur across at least `min_df` of the distinct prompts.

    Only MAXIMAL phrases are returned -- "hyper-realistic pop" is dropped in
    favour of the longer run that contains it -- so stripping does not leave
    fragments behind.
    """
    lo, hi = span
    total = len(texts)
    seen = Counter()
    for text in texts:
        words = [w.lower() for w in TOKEN.findall(text)]
        here = set()
        for n in range(lo, hi + 1):
            for i in range(len(words) - n + 1):
                here.add(" ".join(words[i:i + n]))
        seen.update(here)
    common = {g for g, c in seen.items() if c / total >= min_df}
    return sorted((g for g in common
                   if not any(g != o and g in o for o in common)),
                  key=lambda g: -len(g.split()))


def strip_boilerplate(text, phrases):
    """Remove the phrases at TOKEN level, so punctuation cannot hide them.

    A first version matched on the raw string and silently did almost nothing:
    the corpus writes "Hyper-realistic pop, comiccore, cinematic" with commas,
    and the phrase has none, so it never matched. Separation moved 0.129 ->
    0.146 instead of 0.129 -> 0.291.
    """
    words = TOKEN.findall(text)
    low = [w.lower() for w in words]
    keep = [True] * len(words)
    for phrase in phrases:
        run = phrase.split()
        n = len(run)
        for i in range(len(words) - n + 1):
            if low[i:i + n] == run:
                for j in range(i, i + n):
                    keep[j] = False
    out = " ".join(w for w, k in zip(words, keep) if k)
    # Never hand the model an empty string: a prompt that is ALL boilerplate
    # keeps its original text rather than becoming a zero vector.
    return out or text


def prompt_texts(images):
    """{prompt key: the text to embed}, one entry per distinct prompt.

    The KEY is `series_of()` -- the same unit the series pages group on, so a
    theme becomes a property of the prompt and the two views agree by
    construction. The TEXT is the full parameter-stripped prompt, since the
    key is truncated for use as a path and we want the model to read all of it.
    Where several images share a key, the text is taken from the
    lexicographically first file, which is stable across runs.
    """
    from sitegen.gallery import series_of, PARAMS_RE
    best = {}
    for img in sorted(images, key=lambda i: i.get("file") or ""):
        key = series_of(img)
        if key.startswith("job:"):
            continue  # no text prompt at all -- nothing to embed
        if key in best:
            continue
        text = PARAMS_RE.sub(" ", img.get("prompt") or "")
        text = " ".join(text.split())
        if text:
            best[key] = text
    return best


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    reexec_if_needed(argv)

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh", action="store_true",
                    help="re-embed every prompt, ignoring the cache")
    ap.add_argument("--verify", action="store_true",
                    help="re-embed everything into scratch and report the "
                         "largest per-row difference against the cache")
    ap.add_argument("--python", help="interpreter to re-exec into")
    ap.add_argument("--no-reexec", action="store_true")
    args = ap.parse_args(argv)

    import numpy as np
    import torch
    from sentence_transformers import SentenceTransformer
    import gallery_vectors as gv

    torch.set_num_threads(1)

    index_path = ROOT / "content" / "gallery" / "index.json"
    data = json.loads(index_path.read_text(encoding="utf-8"))
    # EMBED EVERYTHING, archived included. Two extra seconds, and it means
    # un-archiving an image never leaves it without a theme.
    texts = prompt_texts(data["images"])
    keys = sorted(texts)
    print(f"{len(data['images'])} images, {len(keys)} distinct prompts")

    # TWO TEXTS PER PROMPT, on purpose. `embedded` is what the model reads,
    # with the house style removed so the clustering groups by subject. `texts`
    # stays intact and is what the NAMING reads -- stripping "from the x-men"
    # would make it impossible to name the X-Men themes after the X-Men.
    phrases = boilerplate([texts[k] for k in keys])
    embedded = {k: strip_boilerplate(texts[k], phrases) for k in keys}
    print(f"  stripping {len(phrases)} house-style phrase(s) at "
          f"{BOILERPLATE_MIN_DF:.0%} document frequency:")
    for g in phrases:
        print(f"    {g!r}")

    have = {}
    if not args.refresh and gv.VECTORS.exists() and gv.INDEX.exists():
        try:
            cached = gv.load()
        except gv.CacheError as exc:
            raise SystemExit(f"cache is unusable: {exc}\nPass --refresh.")
        # The boilerplate set is part of WHAT WAS EMBEDDED. Change it and every
        # cached row describes different text, so rows from two runs must never
        # be mixed -- the same reason the model and device are checked.
        stale = [f"{k}: {cached.meta.get(k)!r} != {v!r}"
                 for k, v in (("model", MODEL), ("device", "cpu"),
                              ("boilerplate", phrases))
                 if cached.meta.get(k) != v]
        if stale:
            raise SystemExit(
                "the cache was built differently and its rows cannot be mixed "
                "with new ones:\n  " + "\n  ".join(stale) + "\nPass --refresh.")
        have = {k: cached.get(k) for k in cached.order if k in texts}
        print(f"  {len(have)} already cached")

    todo = [k for k in keys if k not in have]
    model = None
    if todo or args.verify:
        print(f"  loading {MODEL} on cpu ...")
        model = SentenceTransformer(MODEL, device="cpu")

    if todo:
        print(f"  embedding {len(todo)} prompt(s) ...")
        raw = model.encode([embedded[k] for k in todo], batch_size=1,
                           show_progress_bar=len(todo) > 50,
                           convert_to_numpy=True, normalize_embeddings=False)
        for k, row in zip(todo, raw):
            have[k] = gv.normalise([float(x) for x in row])

    rows = [have[k] for k in keys]
    if not rows:
        raise SystemExit("nothing to embed")

    if args.verify:
        print("  --verify: re-embedding everything into scratch ...")
        raw = model.encode([embedded[k] for k in keys], batch_size=1,
                           convert_to_numpy=True, normalize_embeddings=False)
        worst, worst_key = 0.0, ""
        for k, row, cachedrow in zip(keys, raw, rows):
            # Round the fresh row through float32 before comparing. The cached
            # row has been through the .npy and back; comparing a float64
            # normalisation against it measures the storage round-trip, not
            # the model, and can never report zero however deterministic the
            # embedding is.
            fresh = gv.as_float32(gv.normalise([float(x) for x in row]))
            d = max(abs(a - b) for a, b in zip(fresh, gv.as_float32(cachedrow)))
            if d > worst:
                worst, worst_key = d, k
        print(f"  largest per-element difference: {worst:.3e}  ({worst_key[:50]})")
        if worst == 0.0:
            print("  incremental and full embeddings are BIT-IDENTICAL")

    meta = {
        "model": MODEL,
        "revision": getattr(model, "model_card_data", None)
                    and getattr(model.model_card_data, "base_model_revision", None),
        "device": "cpu",
        "batch_size": 1,
        "max_seq_length": int(model.max_seq_length),
        "dim": len(rows[0]),
        "count": len(rows),
        "normalised": True,
        "boilerplate": phrases,
        "boilerplate_min_df": BOILERPLATE_MIN_DF,
    }
    gv.write_npy(gv.VECTORS, rows)
    gv.INDEX.write_text(json.dumps(
        {"meta": meta, "order": keys,
         # `prompts` is the naming text; `embedded` is what the model read.
         # Both are written so a reader can see exactly what was stripped.
         "prompts": {k: texts[k] for k in keys},
         "embedded": {k: embedded[k] for k in keys}},
        indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nwrote {len(rows)}x{meta['dim']} to "
          f"{gv.VECTORS.relative_to(ROOT)} (+ .json index)")

    truncated = [k for k in keys
                 if len(texts[k].split()) > meta["max_seq_length"] * 0.75]
    if truncated:
        print(f"note: {len(truncated)} prompt(s) are long enough to be "
              f"truncated at {meta['max_seq_length']} tokens. The subject is "
              f"stated in the opening clause, so this is accepted.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
