"""Run:  python tests/test_phase2.py   (or pytest). Checks the professor's reference values."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import validation as V          # noqa: E402
from core.search import SearchIndex       # noqa: E402


def test_reference_search_values():
    rows, info = V.run_search_checks()
    assert info["query_terms"] == ["opec", "oil", "price"]
    assert info["d1_tokens"] == ["oil", "price", "rise", "oil", "price", "rose", "opec", "cut", "output"]
    bad = [r for r in rows if not r[-1]]
    assert not bad, bad


def test_td3_exercise_2():
    assert all(r[-1] for r in V.run_td3_checks())


def test_tie_break_and_zero_scores():
    from core.corpus import Doc
    from core.indexer import build_index
    from core.nlp import Pipeline
    ix = build_index([Doc(i, "t", raw) for i, raw in V.DOCS], Pipeline(V.mini_config()))
    s = SearchIndex.from_indexset(ix)
    q = s.prepare_query("wheat")
    assert [s.labels[d] for d, _ in s.rank(q["terms"], "tfidf", "cosine")] == ["d3"]     # zero scores not returned
    eu = s.rank(s.prepare_query(V.QUERY)["terms"], "tfidf", "euclidean")
    assert [s.labels[d] for d, _ in eu] == ["d1", "d2", "d3"]                            # d2/d3 tie -> ascending NEWID
    assert s.prepare_query("zzzz qqqq")["error"]                                         # all terms out of vocabulary


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
