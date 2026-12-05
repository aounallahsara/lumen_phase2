"""Evaluation measures and experiment runner, all written by hand (no trec_eval / numpy).

A ranking is a list of 0/1 relevance flags in rank order; R is the number of relevant
documents of the query in the whole collection.
"""
import math

from .search import MATCHINGS, MODEL_LABEL, RANKED

MODELS = ("bow", "f", "tf", "tfidf")
RECALL_LEVELS = [i / 10 for i in range(11)]
KS = (10, 20)


# ---------------------------------------------------------------- per-query measures
def hits_in(rels, k):
    return sum(rels[:k])


def precision_at(rels, k):
    return hits_in(rels, k) / k if k > 0 else 0.0


def recall_at(rels, R, k):
    return hits_in(rels, k) / R if R else 0.0


def f_measure(p, r):
    return 2 * p * r / (p + r) if p + r else 0.0


def average_precision(rels, R):
    s = h = 0
    for i, r in enumerate(rels, 1):
        if r:
            h += 1
            s += h / i
    return s / R if R else 0.0


def r_precision(rels, R):
    return hits_in(rels, R) / R if R else 0.0


def reciprocal_rank(rels):
    for i, r in enumerate(rels, 1):
        if r:
            return 1.0 / i
    return 0.0


def ndcg_at(rels, R, k=10):
    """Binary gain, discount 1 / log2(rank + 1)."""
    dcg = sum(r / math.log2(i + 1) for i, r in enumerate(rels[:k], 1))
    idcg = sum(1 / math.log2(i + 1) for i in range(1, min(R, k) + 1))
    return dcg / idcg if idcg else 0.0


def hit_table(rels, R):
    """[(rank of the relevant doc, hits so far, precision, recall)] at every relevant document."""
    out, h = [], 0
    for i, r in enumerate(rels, 1):
        if r:
            h += 1
            out.append((i, h, h / i, h / R if R else 0.0))
    return out


def interpolated_11(rels, R):
    """Precision at the 11 recall levels: max precision over observed recall >= r."""
    pts = [(rec, p) for _, _, p, rec in hit_table(rels, R)]
    return [max([p for rec, p in pts if rec >= lvl - 1e-12], default=0.0) for lvl in RECALL_LEVELS]


def evaluate_ranking(rels, R):
    m = {"R": R, "retrieved": len(rels), "ap": average_precision(rels, R), "rprec": r_precision(rels, R),
         "rr": reciprocal_rank(rels), "ndcg10": ndcg_at(rels, R, 10),
         "p5": precision_at(rels, 5), "p10": precision_at(rels, 10), "p20": precision_at(rels, 20),
         "pk": [precision_at(rels, k) for k in range(1, 51)], "interp": interpolated_11(rels, R),
         "hits": hit_table(rels, R)}
    for k in KS:
        p, r = precision_at(rels, k), recall_at(rels, R, k)
        m[f"cut{k}"] = {"hits": hits_in(rels, k), "p": p, "r": r, "f": f_measure(p, r)}
    return m


def evaluate_set(retrieved, relevant):
    """Set measures for the Boolean model (no ranking): precision, recall, F."""
    hit = len(set(retrieved) & relevant)
    p = hit / len(retrieved) if retrieved else 0.0
    r = hit / len(relevant) if relevant else 0.0
    return {"p": p, "r": r, "f": f_measure(p, r), "size": len(retrieved)}


# ---------------------------------------------------------------- aggregation
def _mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def aggregate(per_query):
    """per_query: {qid: metrics} -> MAP, means, mean P@k curve and mean 11-point curve."""
    ms = list(per_query.values())
    agg = {"map": _mean(m["ap"] for m in ms), "p5": _mean(m["p5"] for m in ms), "p10": _mean(m["p10"] for m in ms),
           "p20": _mean(m["p20"] for m in ms), "rprec": _mean(m["rprec"] for m in ms),
           "mrr": _mean(m["rr"] for m in ms), "ndcg10": _mean(m["ndcg10"] for m in ms),
           "pk": [_mean(m["pk"][i] for m in ms) for i in range(50)],
           "interp": [_mean(m["interp"][i] for m in ms) for i in range(11)]}
    for k in KS:
        for key in ("p", "r", "f"):
            agg[f"{key}@{k}"] = _mean(m[f"cut{k}"][key] for m in ms)
    return agg


# ---------------------------------------------------------------- qrels / TREC files
def qid(cls, form):
    return f"{cls}-{form}"


def build_qrels(doc_topics, classes):
    """doc_topics: {NEWID: [classes]} -> TREC qrels lines 'qid 0 NEWID rel' (every document is judged)."""
    lines = []
    for c in classes:
        for form in ("nom", "desc"):
            for newid in sorted(doc_topics, key=_key):
                lines.append(f"{qid(c, form)} 0 {newid} {1 if c in doc_topics[newid] else 0}")
    return lines


def _key(label):
    i = 0
    while i < len(label) and label[i].isdigit():
        i += 1
    return (int(label[:i]) if i else 10 ** 15, label)


def trec_lines(q, ranking, labels, tag):
    return [f"{q} Q0 {labels[d]} {r} {s:.6f} {tag}" for r, (d, s) in enumerate(ranking, 1)]


# ---------------------------------------------------------------- experiment
def required_configs(full_grid=False):
    """11 ranked configurations (assignment minimum) or the full 4 x 5 grid."""
    if full_grid:
        return [(m, k) for m in MODELS for k in RANKED]
    cfg = [(m, k) for m in MODELS for k in ("cosine", "dot")]
    return cfg + [("tfidf", k) for k in ("dice", "jaccard", "euclidean")]


def config_name(model, matching):
    return f"{MODEL_LABEL[model]} / {MATCHINGS[matching].split(' (')[0]}"


def run_experiment(sidx, queries, doc_topics, configs, progress=None):
    """queries: [{'cls','form','text'}]; returns per-config metrics, aggregates, TREC runs and Boolean sets."""
    rel = {}
    for newid, ts in doc_topics.items():
        for c in ts:
            rel.setdefault(c, set()).add(newid)
    prepared = {qid(q["cls"], q["form"]): sidx.prepare_query(q["text"]) for q in queries}
    res = {"configs": {}, "boolean": {}, "queries": {k: v["terms"] for k, v in prepared.items()}}
    total, done = len(configs) + 2, 0
    for model, matching in configs:
        name = f"{model}-{matching}"
        per, runs = {}, []
        for q in queries:
            k = qid(q["cls"], q["form"])
            ranking = sidx.rank(prepared[k]["terms"], model, matching)       # full non-zero ranking
            relset = rel.get(q["cls"], set())
            rels = [1 if sidx.labels[d] in relset else 0 for d, _ in ranking]
            per[k] = evaluate_ranking(rels, len(relset))
            runs += trec_lines(k, ranking, sidx.labels, name)
        res["configs"][name] = {"model": model, "matching": matching, "per_query": per, "run": runs,
                                "agg": {form: aggregate({k: v for k, v in per.items() if k.endswith("-" + form)})
                                        for form in ("nom", "desc")}}
        done += 1
        if progress:
            progress(done / total, config_name(model, matching))
    for mode in ("AND", "OR"):
        per = {}
        for q in queries:
            k = qid(q["cls"], q["form"])
            got = [sidx.labels[d] for d, _ in sidx.rank(prepared[k]["terms"], "bow", "boolean", mode)]
            per[k] = evaluate_set(got, rel.get(q["cls"], set()))
        res["boolean"][mode] = {form: {key: _mean(v[key] for k, v in per.items() if k.endswith("-" + form))
                                       for key in ("p", "r", "f")} for form in ("nom", "desc")}
        done += 1
        if progress:
            progress(done / total, f"Boolean {mode}")
    return res
