"""The theme algorithm, on synthetic vectors.

NO TORCH, NO NUMPY, NO EMBEDDING CACHE. That is the point of splitting the
embedding into its own file: clustering, naming and ordering are arithmetic
over a float32 matrix, and arithmetic behind `import numpy` is arithmetic this
suite could never reach. Everything here runs on planted clusters built from a
seeded Random, so it proves the algorithm rather than the corpus -- and it
cannot fail because the author has curated more or fewer pictures.
"""

import base64
import math
import pathlib
import random
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))

import gallery_themes as themes  # noqa: E402
import gallery_vectors as gv  # noqa: E402


def planted(groups=3, per=12, dim=8, spread=0.15, seed=0):
    """Well-separated blobs on the unit sphere, and the true labels."""
    rng = random.Random(seed)
    rows, truth = [], []
    for g in range(groups):
        centre = [0.0] * dim
        centre[g % dim] = 1.0
        for _ in range(per):
            row = [c + rng.gauss(0, spread) for c in centre]
            rows.append(gv.normalise(row))
            truth.append(g)
    return rows, truth


# ----------------------------------------------------------------- the .npy


def test_the_npy_reader_round_trips(tmp_path):
    rows = [[1.0, 2.0, 3.0], [4.0, 5.0, 6.5]]
    path = tmp_path / "x.npy"
    gv.write_npy(path, rows)
    r, c, flat = gv.read_npy(path)
    assert (r, c) == (2, 3)
    assert list(flat) == [1.0, 2.0, 3.0, 4.0, 5.0, 6.5]


# A 2x3 float32 .npy written by numpy, inline as base64 rather than as a
# committed fixture: .gitattributes declares `* text eol=lf`, and a binary
# fixture without an explicit rule risks git normalising a 0x0D0A byte pair
# inside a float into an intermittent, baffling failure.
NUMPY_WRITTEN = base64.b64decode(
    "k05VTVBZAQB2AHsnZGVzY3InOiAnPGY0JywgJ2ZvcnRyYW5fb3JkZXInOiBGYWxzZSwg"
    "J3NoYXBlJzogKDIsIDMpLCB9ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg"
    "ICAgICAgICAgICAgICAgICAgICAgICAgIAoAAAAAAACAPwAAAEAAAEBAAACAQAAAoEA=")


def test_it_reads_what_numpy_writes(tmp_path):
    path = tmp_path / "n.npy"
    path.write_bytes(NUMPY_WRITTEN)
    r, c, flat = gv.read_npy(path)
    assert (r, c) == (2, 3)
    assert list(flat) == [0.0, 1.0, 2.0, 3.0, 4.0, 5.0]


def test_a_truncated_matrix_raises_rather_than_serving_short_rows(tmp_path):
    path = tmp_path / "x.npy"
    gv.write_npy(path, [[1.0, 2.0], [3.0, 4.0]])
    path.write_bytes(path.read_bytes()[:-4])
    with pytest.raises(gv.CacheError, match="truncated"):
        gv.read_npy(path)


def test_a_fortran_ordered_matrix_is_refused(tmp_path):
    path = tmp_path / "f.npy"
    gv.write_npy(path, [[1.0, 2.0], [3.0, 4.0]])
    raw = path.read_bytes().replace(b"'fortran_order': False",
                                    b"'fortran_order': True ")
    path.write_bytes(raw)
    with pytest.raises(gv.CacheError, match="fortran"):
        gv.read_npy(path)


def test_a_matrix_and_an_index_from_different_runs_raise(tmp_path):
    import json
    v, i = tmp_path / "p.npy", tmp_path / "p.json"
    gv.write_npy(v, [[1.0, 0.0], [0.0, 1.0], [1.0, 0.0]])
    i.write_text(json.dumps({"meta": {"dim": 2}, "order": ["a", "b"]}))
    with pytest.raises(gv.CacheError, match="two different runs"):
        gv.load(v, i)


def test_unnormalised_rows_raise_because_cosine_assumes_they_are_not(tmp_path):
    import json
    v, i = tmp_path / "p.npy", tmp_path / "p.json"
    gv.write_npy(v, [[3.0, 4.0]])
    i.write_text(json.dumps({"meta": {"dim": 2}, "order": ["a"]}))
    with pytest.raises(gv.CacheError, match="without normalising"):
        gv.load(v, i)


# ------------------------------------------------------------------ k-means


def test_kmeans_recovers_planted_clusters():
    """The actual proof the clusterer works, and it needs no corpus."""
    rows, truth = planted()
    assign, _ = themes.kmeans(rows, 3)
    pairs = {(a, b) for a, b in zip(assign, truth)}
    assert len(pairs) == 3, f"partition is not exact: {sorted(pairs)}"


def test_kmeans_is_deterministic():
    rows, _ = planted()
    assert themes.kmeans(rows, 3)[0] == themes.kmeans(rows, 3)[0]


def test_kmeans_refuses_more_clusters_than_points():
    rows, _ = planted(groups=1, per=3)
    with pytest.raises(ValueError):
        themes.kmeans(rows, 5)


# ------------------------------------------------------------------- naming


def _texts(spec, filler=40):
    """The named prompts, plus filler so the cluster is a small part of a
    corpus. Concentration is a RATIO: in a corpus that is nothing but the
    cluster, no term can be more common here than everywhere, and the lift
    floor correctly refuses to name anything."""
    out = {str(n): t for n, t in enumerate(spec)}
    for n in range(filler):
        out[f"filler{n}"] = f"an unrelated subject numbered {n} in a field"
    return out


def _gdf(texts):
    from collections import Counter
    gdf = Counter()
    for t in texts.values():
        gdf.update(themes.terms_of(t))
    return gdf


def test_a_name_must_be_present_in_most_of_the_cluster():
    """The presence gate: the rule that makes `game-boy` at 28% impossible.

    The fixture capitalises "Game Boy" because a LONE COMMON WORD no longer
    names a cluster -- the scorer must find a capitalised pair or a phrase, or
    the medoid label keeps it. That rule was added after the scorer called four
    real clusters `painting`, `sword`, `grenade` and `wars`.
    """
    texts = _texts(["a Game Boy by DeWalt", "a Game Boy by Tesla",
                    "a Game Boy by Nike", "a volcano by Dali"])
    members = [str(n) for n in range(4)]
    picks = themes.name_clusters({0: members}, texts, _gdf(texts),
                                 len(texts), [0], themes.proper_set(texts))
    assert picks[0] and "game boy" in " ".join(picks[0])


def test_a_term_in_only_a_minority_cannot_name_a_cluster():
    # Only one of four mentions a gameboy -- the shape of the reported bug.
    texts = _texts(["a Game Boy by DeWalt", "a volcano by Dali",
                    "a tractor by Picasso", "a duck by Monet"])
    members = [str(n) for n in range(4)]
    picks = themes.name_clusters({0: members}, texts, _gdf(texts),
                                 len(texts), [0], themes.proper_set(texts))
    assert not picks[0] or "game boy" not in " ".join(picks[0])


def test_house_style_cannot_name_anything_however_present_it_is():
    """SPREAD is what tells boilerplate from a subject, not frequency.

    The corpus is sized so the lift floor CANNOT be what excludes the
    boilerplate: `comiccore` appears in 12 of 64 prompts and is in 100% of
    both clusters, which clears both the presence gate and the lift floor.
    The only thing left that can refuse it is that it is characteristic of
    two clusters rather than one. A first version of this test used a corpus
    where lift excluded it anyway -- it passed, and went on passing with the
    spread check deleted, which is the definition of a test that proves
    nothing.
    """
    texts = {}
    for n in range(6):
        texts[f"a{n}"] = f"Storm Cloud {n} Comiccore Cinematic"
    for n in range(6):
        texts[f"b{n}"] = f"Cottage Garden {n} Comiccore Cinematic"
    for n in range(52):
        texts[f"c{n}"] = f"an unrelated subject {n} in a field"
    gdf = _gdf(texts)
    assert gdf["comiccore cinematic"] / len(texts) < 1 / themes.MIN_NAME_LIFT, (
        "the corpus must let the boilerplate clear the lift floor, or this "
        "test is measuring the floor instead of the spread check")
    groups = {0: [k for k in texts if k.startswith("a")],
              1: [k for k in texts if k.startswith("b")]}
    picks = themes.name_clusters(groups, texts, gdf, len(texts), [0, 1],
                                 themes.proper_set(texts))
    joined = " ".join(w for p in picks.values() if p for w in p)
    assert "comiccore" not in joined
    assert "storm" in joined and "cottage" in joined


def test_a_name_and_its_needles_agree_on_hyphens():
    """`x-men` must not be split into parts the prompts never contain."""
    assert "x-men" in themes.name_needles("x-men")
    # `game-boy` scored 0% until the closed-up spelling was added.
    assert "gameboy" in themes.name_needles("game-boy")
    assert "duck" in themes.name_needles("ducks")


# ----------------------------------------------------------------- ordering


def test_the_chain_is_a_permutation_and_deterministic():
    rows, _ = planted()
    a = themes.chain(rows, 0)
    assert sorted(a) == list(range(len(rows)))
    assert a == themes.chain(rows, 0)


def test_adjacent_items_are_more_alike_than_random_pairs():
    """The property the feature CLAIMS, asserted without a magic number."""
    rng = random.Random(1)
    rows, _ = planted()
    walk = themes.chain(rows, 0)
    adjacent = [gv.dot(rows[a], rows[b]) for a, b in zip(walk, walk[1:])]
    pairs = [(rng.randrange(len(rows)), rng.randrange(len(rows)))
             for _ in range(400)]
    random_sim = [gv.dot(rows[a], rows[b]) for a, b in pairs if a != b]
    assert sum(adjacent) / len(adjacent) > sum(random_sim) / len(random_sim)


def test_the_chain_visits_a_cluster_before_leaving_it():
    """Similar things end up CONTIGUOUS, which is what the grid shows."""
    rows, truth = planted(groups=3, per=10)
    walk = themes.chain(rows, 0)
    runs = [truth[walk[0]]]
    for i in walk[1:]:
        if truth[i] != runs[-1]:
            runs.append(truth[i])
    assert len(runs) == 3, f"clusters interleave: {runs}"


# ------------------------------------------------- writing beside a curator


import gallery_index  # noqa: E402


def _index(tmp_path, records):
    import json
    p = tmp_path / "index.json"
    p.write_text(json.dumps({"images": records}))
    return p


def test_a_concurrent_archive_survives_a_tool_write(tmp_path):
    """THE BUG THIS PREVENTS.

    The curation server writes index.json on every X click and runs for hours.
    A tool that reads the file, works for four minutes and writes the whole
    thing back restores anything archived in between -- the click vanishes
    with nothing on screen to say so. Here the tool read `staged` and the
    curator then archived it; the archive must win.
    """
    import json
    path = _index(tmp_path, [{"id": "a", "status": "staged", "theme": "old"}])
    # What the tool computed, from its own earlier read.
    updates = {"a": {"theme": "new", "order": 3, "_status_seen": "staged"}}
    # Meanwhile the curator archives it.
    path.write_text(json.dumps({"images": [{"id": "a", "status": "archived",
                                            "theme": "old"}]}))
    written, unseen, concurrent = gallery_index.write_fields(
        updates, ("theme", "order"), path=path)
    rec = json.loads(path.read_text())["images"][0]
    assert rec["status"] == "archived", "the curator's click was clobbered"
    assert rec["theme"] == "new" and rec["order"] == 3
    assert (written, unseen, concurrent) == (1, [], 1)


def test_a_tool_writes_only_the_fields_it_owns():
    """A field the tool does not declare must survive untouched."""
    import json, tempfile, pathlib
    tmp = pathlib.Path(tempfile.mkdtemp())
    path = _index(tmp, [{"id": "a", "status": "staged", "title": "keep me",
                         "theme": "old", "bytes": 10}])
    gallery_index.write_fields(
        {"a": {"theme": "new", "bytes": 99, "title": "CLOBBERED"}},
        ("theme",), path=path)
    rec = json.loads(path.read_text())["images"][0]
    assert rec["title"] == "keep me"
    assert rec["bytes"] == 10
    assert rec["theme"] == "new"


def test_a_record_that_vanished_is_reported_not_resurrected(tmp_path):
    import json
    path = _index(tmp_path, [{"id": "a", "status": "staged"}])
    written, unseen, _ = gallery_index.write_fields(
        {"a": {"theme": "x"}, "gone": {"theme": "y"}}, ("theme",), path=path)
    assert written == 1 and unseen == ["gone"]
    assert len(json.loads(path.read_text())["images"]) == 1


def test_a_fully_archived_prompt_is_excluded_from_the_fit():
    """THE MODEL IS FIT ON THE SELECTION, NOT ON THE ARCHIVE.

    A prompt every take of which has been archived must not steer the
    clustering: it contributes a point, pulls a centroid, and can take a
    cluster of its own that nobody can ever see. A prompt with even one
    surviving take stays in -- it is still on screen.
    """
    corpus = {
        "kept":  [{"id": "a", "status": "staged"}],
        "mixed": [{"id": "b", "status": "archived"},
                  {"id": "c", "status": "published"}],
        "gone":  [{"id": "d", "status": "archived"},
                  {"id": "e", "status": "archived"}],
    }
    data = {"images": [i for v in corpus.values() for i in v]}
    live = themes.live_ids_of(data)
    vecs = {"kept", "mixed", "gone"}          # all three are embedded
    assert themes.fit_keys_for(corpus, vecs, live) == ["kept", "mixed"]


def test_an_unembedded_prompt_cannot_enter_the_fit():
    """Fitting on a prompt with no vector would index past the matrix."""
    corpus = {"kept": [{"id": "a", "status": "staged"}],
              "novec": [{"id": "b", "status": "staged"}]}
    data = {"images": [i for v in corpus.values() for i in v]}
    assert themes.fit_keys_for(corpus, {"kept"},
                               themes.live_ids_of(data)) == ["kept"]


def test_archived_takes_do_not_weight_a_kept_prompt():
    """A prompt is one point whether one take survived or forty."""
    one = {"p": [{"id": "a", "status": "staged"}]}
    many = {"p": [{"id": "a", "status": "staged"}] +
                 [{"id": f"x{n}", "status": "archived"} for n in range(40)]}
    for corpus in (one, many):
        data = {"images": list(corpus["p"])}
        assert themes.fit_keys_for(corpus, {"p"},
                                   themes.live_ids_of(data)) == ["p"]


def test_a_lone_common_word_does_not_name_a_cluster():
    """`painting`, `sword`, `grenade`, `wars` -- all real output, all useless.

    The scorer only wins when it has found a NAME: a capitalised pair or a
    multi-word phrase. Otherwise the cluster keeps its medoid label, which is
    at least a real prompt somebody wrote.
    """
    texts = _texts(["a sword on a table", "a sword in the grass",
                    "a sword held aloft", "a sword and a stone"])
    members = [str(n) for n in range(4)]
    picks = themes.name_clusters({0: members}, texts, _gdf(texts),
                                 len(texts), [0], themes.proper_set(texts))
    assert picks[0] is None, f"named {picks[0]} off a lone common word"


def test_a_lone_capitalised_word_is_not_a_proper_noun():
    """`Wars` from "Star Wars" and `Grenade` from a sentence opener both
    counted as names and kept those as theme names. Only PAIRS count."""
    proper = themes.proper_set({"a": "Arnold as a Sith Lord in Star Wars"})
    assert "star wars" in proper
    assert "wars" not in proper
    assert "lord" not in proper


def test_a_capitalised_pair_does_name_a_cluster():
    """The other half: the rule must not refuse everything."""
    texts = _texts(["Star Wars on Tatooine", "Star Wars and a droid",
                    "Star Wars at dusk", "a duck by Monet"])
    members = [str(n) for n in range(4)]
    picks = themes.name_clusters({0: members}, texts, _gdf(texts),
                                 len(texts), [0], themes.proper_set(texts))
    assert picks[0] and "star wars" in " ".join(picks[0])
