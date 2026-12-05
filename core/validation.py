"""Mandatory validation tests of the assignment (mini-corpus + TD3 exercise 2), run with the real code."""
from . import lexicon
from .corpus import Doc
from .evaluation import average_precision, r_precision
from .indexer import build_index
from .nlp import DEFAULT_ORDER, Pipeline
from .search import SearchIndex

TOL = 1e-4
DOCS = [("d1", "<TITLE>Oil prices rise</TITLE><BODY>Oil prices rose as OPEC cut its output.</BODY>"),
        ("d2", "<BODY>OPEC meets; oil output is steady.</BODY>"), ("d3", "<BODY>Wheat prices fall.</BODY>")]
QUERY = "OPEC oil prices"
EXPECTED = {   # (model, measure) -> (d1, d2, d3)
    ("bow", "cosine"): (0.6547, 0.5164, 0.3333), ("f", "cosine"): (0.8006, 0.5164, 0.3333),
    ("tf", "cosine"): (0.8006, 0.5164, 0.3333), ("tfidf", "cosine"): (0.5101, 0.2746, 0.1458),
    ("bow", "dot"): (3.0, 2.0, 1.0), ("f", "dot"): (5.0, 2.0, 1.0), ("tf", "dot"): (2.5, 2.0, 1.0),
    ("tfidf", "dot"): (0.8555, 0.6844, 0.3422), ("tfidf", "dice"): (0.4543, 0.1934, 0.1070),
    ("tfidf", "jaccard"): (0.2939, 0.1070, 0.0566), ("tfidf", "euclidean"): (1.4336, 2.3893, 2.3893)}
TD3 = {"System 1": ("R N N R N N N N R R", 0.5583, 0.50), "System 2": ("N R N N R R R N N N", 0.4929, 0.25)}


def mini_config():
    return {"order": list(DEFAULT_ORDER),
            "enabled": {"tag_cleaning": True, "normalization": True, "stopwords": True, "stemming": True, "lemmatization": False},
            "tag_mode": lexicon.TAG_MODES[1], "lowercase": True, "strip_punct": True,
            "stop_dict": lexicon.STOP_DICTS[0], "stop_matching": lexicon.STOP_MATCHING[0], "stop_words": "as, its, is",
            "stem_algo": lexicon.STEM_ALGOS[1], "suffix_rules": lexicon.DEFAULT_SUFFIX_RULES, "min_stem": 3,
            "lemma_algo": lexicon.LEMMA_ALGOS[0], "lemma_map": lexicon.DEFAULT_LEMMA_MAP}


def run_search_checks():
    """Returns (rows, info): rows = [(model, measure, doc, expected, actual, delta, ok)]."""
    pipe = Pipeline(mini_config())
    ix = build_index([Doc(i, "validation", raw) for i, raw in DOCS], pipe)
    s = SearchIndex.from_indexset(ix)
    q = s.prepare_query(QUERY)
    info = {"query_terms": q["terms"], "d1_tokens": pipe.run(DOCS[0][1]), "idf": "log2(N / df)"}
    rows = []
    for (model, meas), exp in EXPECTED.items():
        got = {s.labels[d]: v for d, v in s.rank(q["terms"], model, meas)}
        for lab, e in zip(("d1", "d2", "d3"), exp):
            a = got.get(lab, 0.0)
            rows.append((model, meas, lab, e, a, a - e, abs(a - e) <= TOL))
    return rows, info


def run_td3_checks():
    rows = []
    for name, (seq, ap, rp) in TD3.items():
        rels = [1 if x == "R" else 0 for x in seq.split()]
        a, r = average_precision(rels, 4), r_precision(rels, 4)
        rows.append((name, seq, ap, a, rp, r, abs(a - ap) <= TOL and abs(r - rp) <= TOL))
    return rows


def parse_trec_eval(text):
    """Read 'measure  qid  value' lines of a trec_eval output; returns {measure: value} for qid == all."""
    out = {}
    for ln in text.splitlines():
        p = ln.split()
        if len(p) == 3 and p[1] == "all":
            try:
                out[p[0]] = float(p[2])
            except ValueError:
                pass
    return out


TREC_MAP = {"map": "map", "Rprec": "rprec", "recip_rank": "mrr", "P_10": "p10", "ndcg_cut_10": "ndcg10", "P_5": "p5", "P_20": "p20"}
