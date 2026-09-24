"""Read the prompt embedding cache. STDLIB ONLY -- no numpy, no torch.

This file is the boundary. `gallery_embed.py` needs sentence-transformers and
runs under another repository's interpreter; everything downstream of it --
clustering, naming, ordering -- is arithmetic on a 336x384 float32 matrix, and
arithmetic that lives behind `import numpy` is arithmetic `make test` cannot
reach. So the cache is the seam, and it is the only thing the two halves share.

The reader is deliberately paranoid, for the reason mana-map's
`pilot/common.py::load_rules_db` is: a matrix and its index are two files, and
a half-written pair that still loads will serve row i's vector under row j's
name. Every mismatch raises. Rows are asserted unit-length on load, which is
what lets everything above use a bare dot product for cosine -- the same
contract as `analysis/common.py::top_k_similar`.
"""

import ast
import array
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "archive" / "embeddings"
VECTORS = CACHE_DIR / "prompts.npy"
INDEX = CACHE_DIR / "prompts.json"

# A row that is off by more than this is not a rounding artifact, it is a file
# written by something that did not normalise. Refuse it rather than silently
# returning cosines that are not cosines.
NORM_TOLERANCE = 1e-5


class CacheError(RuntimeError):
    """The cache is missing, stale, or internally inconsistent."""


def read_npy(path):
    """Parse a 2-D little-endian float32 .npy into (rows, cols, array('f')).

    Twenty lines instead of numpy. The alternative was a raw float32 blob with
    the shape in a sidecar, which is three lines -- and puts the shape in a
    second file that can disagree with the first, which is the exact failure
    this module exists to prevent. .npy is self-describing: a truncated or
    byte-swapped file fails here rather than later.
    """
    raw = path.read_bytes()
    if raw[:6] != b"\x93NUMPY":
        raise CacheError(f"{path}: not a .npy file")
    major = raw[6]
    if major == 1:
        hlen = int.from_bytes(raw[8:10], "little")
        start = 10 + hlen
        header = raw[10:10 + hlen]
    elif major in (2, 3):
        hlen = int.from_bytes(raw[8:12], "little")
        start = 12 + hlen
        header = raw[12:12 + hlen]
    else:
        raise CacheError(f"{path}: unsupported .npy version {major}")

    meta = ast.literal_eval(header.decode("latin-1").strip())
    if meta.get("descr") not in ("<f4", "|f4"):
        raise CacheError(f"{path}: expected little-endian float32, got "
                         f"{meta.get('descr')!r}")
    if meta.get("fortran_order"):
        raise CacheError(f"{path}: fortran_order arrays are not supported")
    shape = meta.get("shape")
    if not (isinstance(shape, tuple) and len(shape) == 2):
        raise CacheError(f"{path}: expected a 2-D array, got shape {shape!r}")

    rows, cols = shape
    body = raw[start:]
    want = rows * cols * 4
    if len(body) != want:
        raise CacheError(f"{path}: expected {want} bytes of data, found "
                         f"{len(body)} -- the file is truncated")
    flat = array.array("f")
    flat.frombytes(body)
    if sys.byteorder == "big":
        flat.byteswap()
    return rows, cols, flat


def write_npy(path, rows_of_floats):
    """Write a 2-D float32 .npy. Here so the tests can round-trip without numpy."""
    rows = len(rows_of_floats)
    cols = len(rows_of_floats[0]) if rows else 0
    flat = array.array("f")
    for r in rows_of_floats:
        if len(r) != cols:
            raise CacheError("ragged rows")
        flat.extend(r)
    if sys.byteorder == "big":
        flat.byteswap()
    header = ("{'descr': '<f4', 'fortran_order': False, "
              "'shape': (%d, %d), }" % (rows, cols))
    # The header is padded so the data starts on a 64-byte boundary, which is
    # what numpy does and what numpy's own reader expects to find.
    pad = 64 - ((10 + len(header) + 1) % 64)
    header = header + " " * pad + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as fh:
        fh.write(b"\x93NUMPY\x01\x00")
        fh.write(len(header).to_bytes(2, "little"))
        fh.write(header.encode("latin-1"))
        fh.write(flat.tobytes())


class Vectors:
    """Unit-length prompt vectors, addressable by prompt key."""

    def __init__(self, order, rows, dim, meta, prompts=None):
        self.order = order
        self.rows = rows
        self.dim = dim
        self.meta = meta
        # The parameter-stripped text that was actually embedded. Naming reads
        # THIS, never the raw prompt: `--stylize 250 --niji 5` is not a theme.
        self.prompts = prompts or {}
        self._at = {key: n for n, key in enumerate(order)}

    def __len__(self):
        return len(self.order)

    def __contains__(self, key):
        return key in self._at

    def get(self, key):
        n = self._at.get(key)
        return None if n is None else self.rows[n]

    def index(self, key):
        return self._at[key]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def normalise(row):
    n = sum(x * x for x in row) ** 0.5
    # The same 1e-8 floor as build_rules_db.py. A zero vector cannot be
    # normalised and must not become a NaN that poisons every later cosine.
    n = n if n > 1e-8 else 1e-8
    return [x / n for x in row]


def centroid(rows):
    """The unit-length mean of a set of unit rows -- a spherical centroid."""
    if not rows:
        raise CacheError("centroid of nothing")
    dim = len(rows[0])
    acc = [0.0] * dim
    for r in rows:
        for i, x in enumerate(r):
            acc[i] += x
    return normalise(acc)


def medoid(rows):
    """The index of the member closest to the set's own centroid.

    This is the prompt that NAMES a cluster: unlike a centroid, it is a real
    prompt somebody actually wrote, which is the property the old
    centroid-weight labels lacked when they produced `glass-powered-metal`.
    """
    c = centroid(rows)
    best, best_sim = 0, -2.0
    for n, r in enumerate(rows):
        s = dot(r, c)
        if s > best_sim:
            best, best_sim = n, s
    return best


_CACHE = {}


def load(vectors_path=VECTORS, index_path=INDEX):
    """Load the cache, memoised on the mtime and size of BOTH files.

    Keying on both is the point. `load_rules_db` does the same because a cache
    keyed on one file happily serves a matrix from one run beside an index
    from the next.
    """
    if not vectors_path.exists() or not index_path.exists():
        raise CacheError(
            f"no embedding cache at {CACHE_DIR}.\n"
            f"Run:  python tools/gallery_embed.py")
    sv, si = vectors_path.stat(), index_path.stat()
    key = (str(vectors_path), sv.st_mtime_ns, sv.st_size,
           str(index_path), si.st_mtime_ns, si.st_size)
    if key in _CACHE:
        return _CACHE[key]

    meta_all = json.loads(index_path.read_text(encoding="utf-8"))
    order = meta_all.get("order") or []
    meta = meta_all.get("meta") or {}
    rows, cols, flat = read_npy(vectors_path)

    if rows != len(order):
        raise CacheError(
            f"{vectors_path.name} has {rows} rows but {index_path.name} lists "
            f"{len(order)} prompts -- the pair is from two different runs")
    if meta.get("dim") not in (None, cols):
        raise CacheError(
            f"index says dim={meta['dim']}, matrix has {cols} columns")

    out = []
    for n in range(rows):
        row = list(flat[n * cols:(n + 1) * cols])
        norm = sum(x * x for x in row) ** 0.5
        if abs(norm - 1.0) > NORM_TOLERANCE:
            raise CacheError(
                f"row {n} ({order[n][:40]!r}) has norm {norm:.6f}, not 1.0 -- "
                f"the cache was written without normalising")
        out.append(row)

    vecs = Vectors(order, out, cols, meta, meta_all.get("prompts"))
    _CACHE[key] = vecs
    return vecs


def as_float32(row):
    """Round a list of floats through float32, the precision the cache stores.

    Comparing a freshly computed float64 row against one that has been through
    the .npy and back measures the storage round-trip rather than the thing
    under test. `gallery_embed --verify` needs both sides at the same
    precision or its answer is a foregone conclusion.
    """
    a = array.array("f", row)
    return list(a)
