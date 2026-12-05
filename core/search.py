"""Search engine written by hand: query processing, weighting and matching on inverted lists.

Rules (assignment 2.2):
  * the query goes through exactly the same pipeline as the documents;
  * the query vector uses the same weighting scheme as the index
    (BoW 0/1, F = f, TF = f / max_f, TF-IDF = tf * idf with idf = log2(N / df));
  * scores are computed from the inverted lists only (documents holding >= 1 query term);
  * ties are broken by ascending NEWID, zero-score documents are not returned.
"""
import math

from .nlp import Pipeline

MATCHINGS = {"boolean": "Boolean (BoW)", "dot": "Dot product", "cosine": "Cosine", "dice": "Dice",
             "jaccard": "Jaccard", "euclidean": "Euclidean distance"}
RANKED = ("dot", "cosine", "dice", "jaccard", "euclidean")
MODEL_LABEL = {"bow": "BoW", "f": "F", "tf": "TF", "tfidf": "TF-IDF"}


def newid_key(label):
    """Sort key for NEWID labels: numeric prefix first, then the full label."""
    i = 0
    while i < len(label) and label[i].isdigit():
        i += 1
    return (int(label[:i]) if i else 10 ** 15, label)


class SearchIndex:
    def __init__(self, labels, vocab, idf, pipeline_cfg, inverted, run_id=""):
        self.labels, self.vocab, self.idf, self.cfg, self.run_id = labels, vocab, idf, pipeline_cfg, run_id
        self.n = len(labels)
        self.term_id = {t: i for i, t in enumerate(vocab)}
        self.keys = [newid_key(x) for x in labels]
        self.inv, self.sq = {}, {}
        for model, post in inverted.items():
            conv, sq = {}, [0.0] * self.n
            for t, lst in post.items():
                items = [(d, 1.0) for d in lst] if model == "bow" else [(int(d), float(w)) for d, w in lst]
                conv[t] = items
                for d, w in items:
                    sq[d] += w * w
            self.inv[model], self.sq[model] = conv, sq
        self.models = [m for m in ("bow", "f", "tf", "tfidf") if m in self.inv]
        self._pipe = None

    # ---- constructors ---------------------------------------------------
    @classmethod
    def from_indexset(cls, ix):
        inv = {m: ix.artifacts[(m, "inv")] for m in ("bow", "f", "tf", "tfidf") if (m, "inv") in ix.artifacts}
        return cls(list(ix.doc_labels), ix.vocab, ix.idf, ix.pipeline_cfg, inv, ix.run_id)

    @classmethod
    def from_package(cls, pkg):
        docs = sorted(pkg["documents"]["documents"], key=lambda d: d["index"])
        inv = {m: a for (m, r), a in pkg["artifacts"].items() if r == "inv"}
        v = pkg["vocabulary"]
        return cls([d["id"] for d in docs], v["terms"], v["idf"], pkg["pipeline"], inv,
                   pkg.get("manifest", {}).get("run", ""))

    @property
    def pipeline(self):
        if self._pipe is None:
            self._pipe = Pipeline(self.cfg)
        return self._pipe

    # ---- query ------------------------------------------------------------
    def prepare_query(self, raw, max_terms=None, overflow="reject"):
        """Shared preprocessing + length control + out-of-vocabulary report."""
        toks = self.pipeline.run(raw)
        out = {"raw": raw, "tokens": toks, "n_tokens": len(toks), "truncated": False, "error": None,
               "terms": [], "oov": []}
        if max_terms and len(toks) > max_terms:
            if overflow == "truncate":
                toks, out["truncated"] = toks[:max_terms], True
            else:
                out["error"] = (f"Query too long: {len(toks)} terms after preprocessing "
                                f"(maximum {max_terms}). Shorten it and try again.")
                return out
        out["terms"] = [t for t in toks if t in self.term_id]
        out["oov"] = list(dict.fromkeys(t for t in toks if t not in self.term_id))
        if not toks:
            out["error"] = "The query has no usable term after preprocessing."
        elif not out["terms"]:
            out["error"] = "None of the query terms appear in the collection vocabulary."
        return out

    def query_vector(self, model, terms):
        """Weight the query like the documents of the chosen model."""
        counts = {}
        for t in terms:
            counts[t] = counts.get(t, 0) + 1
        if not counts:
            return {}
        mf = max(counts.values())
        w = {}
        for t, f in counts.items():
            if model == "bow":
                w[t] = 1.0
            elif model == "f":
                w[t] = float(f)
            elif model == "tf":
                w[t] = f / mf
            else:
                w[t] = (f / mf) * self.idf[self.term_id[t]]
        return w

    # ---- matching -----------------------------------------------------------
    def rank(self, terms, model, matching, bool_mode="AND"):
        """Full ranking [(doc_index, score)] of every visited document with a valid score."""
        if matching == "boolean":
            return self._boolean(terms, bool_mode)
        q = self.query_vector(model, terms)
        post = self.inv[model]
        dot = {}
        for t, wq in q.items():                       # visit only the posting lists of query terms
            for d, wd in post.get(t, ()):
                dot[d] = dot.get(d, 0.0) + wd * wq
        qq, sq, out = sum(w * w for w in q.values()), self.sq[model], []
        for d, s in dot.items():
            dd = sq[d]
            if matching == "dot":
                v = s
            elif matching == "cosine":
                v = s / (math.sqrt(dd) * math.sqrt(qq)) if dd > 0 and qq > 0 else 0.0
            elif matching == "dice":
                v = 2 * s / (dd + qq) if dd + qq > 0 else 0.0
            elif matching == "jaccard":
                den = dd + qq - s
                v = s / den if den > 0 else 0.0
            elif matching == "euclidean":
                v = math.sqrt(max(0.0, dd + qq - 2 * s))
            else:
                raise ValueError(f"unknown matching function: {matching}")
            if matching == "euclidean" or v > 0:      # zero-score documents are not returned
                out.append((d, v))
        sign = 1 if matching == "euclidean" else -1   # distance ascending, similarity descending
        out.sort(key=lambda x: (sign * x[1], self.keys[x[0]]))
        return out

    def _boolean(self, terms, mode):
        sets = [set(d for d, _ in self.inv["bow"].get(t, ())) for t in dict.fromkeys(terms)]
        if not sets:
            return []
        docs = set.intersection(*sets) if mode == "AND" else set.union(*sets)
        return [(d, 1.0) for d in sorted(docs, key=lambda d: self.keys[d])]
