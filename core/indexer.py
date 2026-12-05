"""Index generation: 4 models x 3 representations = 12 artifacts, all by hand.

Models           : BoW (binary), F (raw count), TF (f / max_f), TF-IDF (TF * log2(N/df))
Representations  : Document-Term  (rows = words,     columns = documents)
                   Term-Document  (rows = documents, columns = words)
                   Inverted list  (term -> posting list)
"""
import math
import time
from array import array
from datetime import datetime

from .docs import doc_record
from .memory import deep_sizeof, matrix_ram

MODELS = ("bow", "f", "tf", "tfidf")
MODEL_INFO = {
    "bow": {"label": "BoW", "long": "Binary presence", "tab": "BoW · Binary", "code": "B"},
    "f": {"label": "F", "long": "Raw counts", "tab": "F · Counts", "code": "I"},
    "tf": {"label": "TF", "long": "Normalized frequency", "tab": "TF · Normalized", "code": "d"},
    "tfidf": {"label": "TF-IDF", "long": "Weighted frequency", "tab": "TF-IDF · Weighted", "code": "d"},
}
REPS = ("dt", "td", "inv")
REPS = ("td", "dt", "inv")      # ordre d'affichage : Document–Term en premier
# clés internes : "td" = lignes documents / colonnes mots, "dt" = lignes mots / colonnes documents
REP_INFO = {"td": "Document–Term", "dt": "Term–Document", "inv": "Inverted list"}
MAX_MATRIX_CELLS = 8_000_000


class IndexTooLarge(Exception):
    pass


class Matrix:
    """Dense matrix stored row-major in one contiguous typed array."""
    __slots__ = ("rows", "cols", "data", "ncols")

    def __init__(self, rows, cols, typecode):
        self.rows, self.cols, self.ncols = rows, cols, len(cols)
        n = len(rows) * len(cols)
        self.data = array(typecode, bytes(n * array(typecode).itemsize))

    @property
    def nrows(self):
        return len(self.rows)

    def get(self, r, c):
        return self.data[r * self.ncols + c]

    def row(self, r):
        return self.data[r * self.ncols:(r + 1) * self.ncols]


class IndexSet:
    pass


def _weight_fn(model, idf):
    if model == "bow":
        return lambda f, mf, t: 1
    if model == "f":
        return lambda f, mf, t: f
    if model == "tf":
        return lambda f, mf, t: f / mf
    return lambda f, mf, t: (f / mf) * idf[t]


def build_index(docs, pipeline, cb=None, run_id="LUM-001"):
    """docs: list of corpus.Doc.  cb(**event) receives progress events."""
    emit = cb or (lambda **kw: None)
    t0 = time.time()
    n = len(docs)
    step = max(1, n // 25)

    # ---- 1. preprocessing ------------------------------------------------
    emit(stage="pre", status="running", done=0, total=n,
         log=f"Preflight accepted: {n} valid documents")
    doc_tokens, counters = [], []
    for i, d in enumerate(docs):
        toks = pipeline.run(d.raw)
        doc_tokens.append(toks)
        c = {}
        for t in toks:
            c[t] = c.get(t, 0) + 1
        counters.append(c)
        if (i + 1) % step == 0 or i + 1 == n:
            emit(stage="pre", status="running", done=i + 1, total=n)

    vocab_set = set()
    for c in counters:
        vocab_set.update(c)
    vocab = sorted(vocab_set)
    v = len(vocab)
    if v == 0:
        raise ValueError("The pipeline removed every token: no vocabulary to index.")
    if v * n > MAX_MATRIX_CELLS:
        raise IndexTooLarge(
            f"{v:,} terms x {n:,} documents = {v * n:,} matrix cells (limit {MAX_MATRIX_CELLS:,}). "
            "Reduce 'Maximum documents' or enable more cleaning steps."
        )
    term_id = {t: i for i, t in enumerate(vocab)}
    doc_post = [[(term_id[t], f) for t, f in c.items()] for c in counters]
    max_f = [max(c.values()) if c else 1 for c in counters]
    df = [0] * v
    for post in doc_post:
        for t, _ in post:
            df[t] += 1
    idf = [math.log2(n / x) for x in df]
    emit(stage="pre", status="done", done=n, total=n,
         log=f"Preprocessing completed · {len(pipeline.steps)} steps applied")

    ix = IndexSet()
    ix.run_id, ix.created = run_id, datetime.now()
    ix.vocab, ix.term_id = vocab, term_id
    ix.doc_labels = [d.label for d in docs]
    ix.doc_files = [d.file for d in docs]
    ix.doc_tokens, ix.df, ix.idf, ix.max_f = doc_tokens, df, idf, max_f
    ix.doc_meta = [doc_record(d.raw) for d in docs]      # title / text / TOPICS for Phase 2 results
    ix.n_docs, ix.pipeline_cfg = n, pipeline.cfg
    ix.artifacts, ix.ram = {}, {}

    # ---- 2. models --------------------------------------------------------
    for model in MODELS:
        info, w = MODEL_INFO[model], _weight_fn(model, idf)
        code = info["code"]
        # pass 1: Document-Term (rows = words, columns = documents)
        emit(stage=model, status="running", done=0, total=n, reps=0)
        dt = Matrix(vocab, ix.doc_labels, code)
        for d, post in enumerate(doc_post):
            mf = max_f[d]
            for t, f in post:
                dt.data[t * n + d] = w(f, mf, t)
            if (d + 1) % step == 0:
                emit(stage=model, status="running", done=d + 1, total=n, reps=0)
        # pass 2: Term-Document (rows = documents, columns = words)
        td = Matrix(ix.doc_labels, vocab, code)
        for d, post in enumerate(doc_post):
            mf = max_f[d]
            for t, f in post:
                td.data[d * v + t] = w(f, mf, t)
            if (d + 1) % step == 0:
                emit(stage=model, status="running", done=d + 1, total=n, reps=1)
        # pass 3: inverted posting lists
        if model != "bow":
            emit(stage=model, status="running", done=0, total=n, reps=2,
                 log=f"{info['label']} / writing inverted posting list…")
        lists = [[] for _ in range(v)]
        for d, post in enumerate(doc_post):
            mf = max_f[d]
            for t, f in post:
                lists[t].append(d if model == "bow" else (d, w(f, mf, t)))
            if (d + 1) % step == 0:
                emit(stage=model, status="running", done=d + 1, total=n, reps=2)
        inv = dict(zip(vocab, lists))

        ix.artifacts[(model, "dt")], ix.artifacts[(model, "td")] = dt, td
        ix.artifacts[(model, "inv")] = inv
        ix.ram[(model, "dt")], ix.ram[(model, "td")] = matrix_ram(dt), matrix_ram(td)
        ix.ram[(model, "inv")] = deep_sizeof(inv)
        msg = (f"{info['label']} / Document-Term, Term-Document, postings ready"
               if model == "bow" else f"{info['label']} / all representations ready")
        emit(stage=model, status="done", done=n, total=n, reps=3, log=msg)

    ix.duration = time.time() - t0
    return ix
