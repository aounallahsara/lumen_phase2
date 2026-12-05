"""Session state, navigation helpers, cached parsing and package building."""
import hashlib

import streamlit as st

from core import lexicon
from core.corpus import SOURCE_MODES, parse_file, select
from core.p2store import DEFAULT_CLASSES
from core.nlp import DEFAULT_ORDER
from core.sample import build_sample_files
from core.indexer import MODELS, REPS
from core.storage import build_package

S = st.session_state

PAGES = [
    ("overview", "Overview", ":material/grid_view:"),
    ("corpus", "Corpus import", ":material/folder_open:"),
    ("pipeline", "NLP pipeline", ":material/tune:"),
    ("generation", "Generation", ":material/flare:"),
    ("explorer", "Index explorer", ":material/table_chart:"),
    ("results", "Results & memory", ":material/bar_chart:"),
    ("save", "Save indexes", ":material/download:"),
]
PAGES2 = [
    ("p2_corpus", "Corpus and judgments", ":material/label:"),
    ("p2_settings", "Search settings", ":material/settings:"),
    ("p2_evalsetup", "Evaluation setup", ":material/rule:"),
    ("p2_dash", "Evaluation dashboard", ":material/insights:"),
    ("p2_query", "Query analysis", ":material/manage_search:"),
    ("p2_valid", "Validation lab", ":material/fact_check:"),
]
PAGE_TITLES = {k: v for k, v, _ in PAGES + PAGES2} | {"guest": "Public search"}


def default_cfg():
    return {
        "order": list(DEFAULT_ORDER), "enabled": {k: True for k in DEFAULT_ORDER},
        "tag_mode": lexicon.TAG_MODES[0], "lowercase": True, "strip_punct": True,
        "stop_dict": lexicon.STOP_DICTS[0], "stop_matching": lexicon.STOP_MATCHING[0],
        "stop_words": lexicon.DEFAULT_STOPWORDS,
        "stem_algo": lexicon.STEM_ALGOS[0], "suffix_rules": lexicon.DEFAULT_SUFFIX_RULES, "min_stem": 3,
        "lemma_algo": lexicon.LEMMA_ALGOS[0], "lemma_map": lexicon.DEFAULT_LEMMA_MAP,
    }


def init():
    defaults = {
        "role": None, "page": "overview", "files": [], "uploader_n": 0, "replace_idx": None,
        "start": 1, "limit": 120, "source_mode": SOURCE_MODES[0], "preview_i": 0,
        "cfg": default_cfg(), "sel_step": "stopwords", "index": None, "run_no": 0,
        "gen_run": False, "meta": None,
        "save_sel": {(m, r): True for m in MODELS for r in REPS}, "save_fmt": "JSON",
        "save_meta": True, "exp_page": 0,
        "user": None, "upage": "Search", "p2_filter": False, "p2_classes_txt": ", ".join(DEFAULT_CLASSES),
    }
    for k, v in defaults.items():
        if k not in S:
            S[k] = v


def goto(page):
    S.page = page


def start_generation():
    S.gen_run = True
    S.page = "generation"


def add_file(name, data):
    key = hashlib.md5(data).hexdigest() + str(len(data))
    entry = {"name": name, "data": data, "key": key}
    idx = S.replace_idx
    if idx is not None and 0 <= idx < len(S.files):
        S.files[idx] = entry
        S.replace_idx = None
    elif all(f["name"] != name for f in S.files):
        S.files.append(entry)
    else:
        S.files[[f["name"] for f in S.files].index(name)] = entry
    S.preview_i = 0


def load_phase2_demo():
    from core.sample import build_phase2_demo_files
    S.files = []
    for name, data in build_phase2_demo_files():
        add_file(name, data)
    S.start, S.limit, S.p2_filter = 1, 5000, True
    for k in ("w_start", "w_limit", "w_p2_filter"):
        S.pop(k, None)


def load_sample():
    S.files = []
    for name, data in build_sample_files():
        add_file(name, data)
    S.start, S.limit = 1, 120
    for k in ("w_start", "w_limit"):
        S.pop(k, None)


@st.cache_resource(show_spinner=False, max_entries=16)
def _parse(key, mode, name, _data):
    return parse_file(name, _data, mode)


def get_corpus():
    files = S.files
    if not files:
        return None
    classes = lexicon.parse_word_list(S.p2_classes_txt) if S.p2_filter else None
    sig = (tuple(f["key"] for f in files), S.source_mode, int(S.start), int(S.limit), tuple(classes or ()))
    if S.get("_corpus_sig") != sig:
        parsed = [_parse(f["key"], S.source_mode, f["name"], f["data"]) for f in files]
        S._corpus = select(parsed, S.start, S.limit, classes)
        S._corpus_sig = sig
    return S._corpus


def get_package(ix, selection, fmt, include_meta):
    """Build (and cache in the session) the ZIP package for the current choices."""
    sig = (ix.run_id, id(ix), tuple(sorted(selection)), fmt, include_meta)
    if S.get("_pkg_sig") != sig:
        S._pkg = build_package(ix, set(selection), fmt, include_meta)
        S._pkg_sig = sig
    return S._pkg
