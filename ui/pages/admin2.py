"""Phase 2 · administrator pages: corpus & judgments, search settings, evaluation (setup, dashboard, analysis), validation."""
import csv
import io
import json
from datetime import datetime

import streamlit as st

from core import evaluation as ev
from core import p2store, validation
from core.search import MATCHINGS, MODEL_LABEL, RANKED
from core.indexer import MODELS
from ui import charts
from ui import components as C
from ui.state import S, goto

TOPBAR = "Phase 2"


def _head(page, title, sub):
    C.topbar(page, TOPBAR)
    C.header("LUMEN / PHASE 2", title, sub)


def _engine():
    from ui.pages.user_app import _engine as eng
    return eng(p2store.stamp())


def _classes():
    return p2store.config().get("classes") or p2store.DEFAULT_CLASSES


def _need_index():
    with st.container(key="card-noindex"):
        C.md('<div class="lm-title">No index published yet</div><div class="lm-muted">Generate an index in Phase 1, then publish it '
             'from “Corpus and judgments”.</div>')
        st.button("Go to Corpus and judgments", on_click=goto, args=("p2_corpus",), key="ni_go", type="primary")


# =================================================================== 1. corpus and judgments
def _publish_current():
    n = p2store.publish_index(S.index, _classes_input())
    st.cache_resource.clear()
    S.pub_msg = f"Published {S.index.run_id}: inverted lists of the 4 models + metadata ({n / 1024:.0f} KB)."


def _classes_input():
    from core.lexicon import parse_word_list
    return parse_word_list(S.get("p2_classes_txt", ", ".join(p2store.DEFAULT_CLASSES))) or p2store.DEFAULT_CLASSES


def _load_topics(upload):
    """Supply classes for corpora without tags: JSON {NEWID: [classes]} or CSV newid,classes (| ; or space separated)."""
    text = upload.getvalue().decode("utf-8", "replace")
    m = {}
    if upload.name.lower().endswith(".json"):
        m = {str(k): [c.lower() for c in (v if isinstance(v, list) else [v])] for k, v in json.loads(text).items()}
    else:
        for row in csv.reader(io.StringIO(text)):
            if len(row) >= 2 and row[0].strip().lower() not in ("newid", "id"):
                cs = row[1].replace("|", " ").replace(";", " ").replace(",", " ").split()
                m[row[0].strip()] = [c.lower() for c in cs]
    docs = p2store.read_json("docs.json", {})
    hit = 0
    for lab, d in docs.items():
        if lab in m:
            d["topics"], hit = m[lab], hit + 1
    p2store.write_json("docs.json", docs)
    p2store.write_json("classes.json", p2store.classes_map(docs, _classes()))
    st.cache_resource.clear()
    return hit, len(docs)


def corpus():
    _head("Corpus and judgments", "A sound foundation for comparison.", "Prepare a labeled corpus and reproducible relevance judgments.")
    cfg = p2store.config()
    docs = p2store.read_json("docs.json", {}) or {}
    classes = _classes()
    with st.container(key="card-pub"):
        C.md('<div class="lm-title">Phase 1 index</div>')
        a, b = st.columns(2)
        with a:
            st.button("Publish the index generated in Phase 1", key="pub_cur", type="primary", disabled=S.index is None,
                      on_click=_publish_current, width="stretch")
            if S.index is None:
                C.md('<div class="lm-muted">No index in this session. Generate one, or upload a saved package →</div>')
        with b:
            up = st.file_uploader("…or a saved package (.zip with the 4 inverted lists + metadata)", type=["zip"], key="pub_zip")
            if up is not None and S.get("_pub_zip") != up.file_id:
                try:
                    n = p2store.publish_package(up.getvalue(), classes)
                    S._pub_zip = up.file_id
                    st.cache_resource.clear()
                    S.pub_msg = f"Uploaded package published ({n / 1024:.0f} KB)."
                    st.rerun()
                except Exception as exc:      # noqa: BLE001 - shown to the administrator
                    st.error(str(exc))
        if S.get("pub_msg"):
            st.success(S.pop("pub_msg"))
    if not docs:
        _need_index()
        return
    cmap = p2store.read_json("classes.json", {}) or {}
    counts = {c: sum(c in v for v in cmap.values()) for c in classes}
    labeled = sum(bool(v) for v in cmap.values())
    members = sum(len(v) for v in cmap.values())
    ok = labeled >= 1000 and sum(n > 0 for n in counts.values()) >= 10
    C.md(f'<div class="{"lm-ok" if ok else "lm-note"}" style="margin:10px 0"><b>{"Ready for Phase 2" if ok else "Check the corpus"} · {cfg.get("index", "")}</b><br>'
         f'{labeled:,} labeled documents of {len(docs):,} · {sum(n > 0 for n in counts.values())} classes with documents · {members:,} class memberships<br>'
         f'{len(docs) - labeled:,} documents without a selected class (they should be excluded). Assignment: at least 1,000 documents and 10 classes.</div>')
    b1, b2, b3 = st.columns(3)
    b1.download_button("Export classes · JSON", json.dumps(cmap, indent=1), file_name="classes.json", mime="application/json", width="stretch")
    rows = "newid,classes\n" + "\n".join(f'{k},{"|".join(v)}' for k, v in cmap.items())
    b2.download_button("Export classes · CSV", rows, file_name="classes.csv", mime="text/csv", width="stretch")
    with b3.popover("Load TOPICS metadata", width="stretch"):
        st.caption("For a corpus without tags: JSON {NEWID: [classes]} or CSV with columns newid,classes.")
        t = st.file_uploader("Classes file", type=["json", "csv"], key="topics_up")
        if t is not None and S.get("_topics_up") != t.file_id:
            hit, tot = _load_topics(t)
            S._topics_up = t.file_id
            st.success(f"{hit:,} of {tot:,} documents received classes.")
    with st.container(key="card-classes"):
        C.md('<div class="lm-title" style="font-size:22px">A labeled, multi-topic collection</div>')
        half = (len(classes) + 1) // 2
        left, right = classes[:half], classes[half:]
        trs = "".join(f"<tr><td>{a}</td><td>{counts[a]}</td><td>{b}</td><td>{counts.get(b, '')}</td></tr>"
                      for a, b in zip(left, right + [""] * (len(left) - len(right))))
        C.md(f'<table class="lm-table"><tr><th>Class</th><th>Documents</th><th>Class</th><th>Documents</th></tr>{trs}</table>'
             '<div class="lm-muted" style="margin-top:8px">Counts overlap: every label of a multi-label document is kept. '
             'Aim for about 100 documents per class.</div>')
    over = [(c, sum(1 for v in cmap.values() if c in v and "grain" in v), counts[c]) for c in ("wheat", "corn") if c in counts and counts[c]]
    if over and "grain" in classes:
        txt = "; ".join(f"{n_g:,} of {n:,} {c} documents are also labeled grain ({n_g / n:.0%})" for c, n_g, n in over)
        C.md(f'<div class="lm-note"><b>wheat and corn overlap grain.</b> {txt}. Keep this selection and discuss the overlap in the report, '
             'or replace them with coffee / gold / sugar and record a justification before freezing experiments.</div>')
    with st.container(key="card-qrels"):
        C.md('<div class="lm-title" style="font-size:22px">From class labels to ground truth</div>'
             '<div class="lm-muted">classes.json → { NEWID: [TOPICS] } · qrels.txt → query_id 0 NEWID relevance. '
             'A document is relevant to a class if and only if that class is in its TOPICS. No inference from the text.</div>')
        q1, q2 = st.columns([1, 1])
        if q1.button("Generate qrels.txt", type="primary", key="gen_qrels", width="stretch"):
            lines = ev.build_qrels(cmap, classes)
            p2store.write_text("qrels.txt", "\n".join(lines) + "\n")
            S.qrels_msg = f"qrels.txt written: {len(lines):,} judgments ({len(classes)} classes × 2 formulations × {len(cmap):,} documents)."
        if S.get("qrels_msg"):
            st.success(S.qrels_msg)
        text = p2store.read_text("qrels.txt")
        if text:
            with q2.popover("Preview judgments", width="stretch"):
                st.code("\n".join(l for l in text.splitlines() if l.endswith(" 1"))[:1500] or text[:1500])
            st.download_button("Download qrels.txt", text, file_name="qrels.txt", key="dl_qrels")
        C.md('<div class="lm-muted">Query ids are &lt;class&gt;-nom and &lt;class&gt;-desc so Q-nom / Q-desc stay separate in the TREC files. '
             'NEWID must match the loaded index.</div>')


# =================================================================== 2. search settings
def settings():
    _head("Search settings", "One configuration. Consistent answers.", "Choose how the shared search interface retrieves and orders results.")
    sidx, docs = _engine()
    if sidx is None:
        _need_index()
        return
    cfg = p2store.config()
    names = {"bow": "BoW", "f": "F", "tf": "TF", "tfidf": "TF-IDF"}
    a, b = st.columns(2, gap="medium")
    with a, st.container(key="card-set1"):
        C.md(f'<div class="lm-kicker">Saved Phase 1 index</div><div style="font-size:14px;margin-bottom:8px">{cfg.get("index", "")} · {sidx.n:,} documents</div>')
        mats = list(MATCHINGS)
        matching = st.selectbox("Matching function", mats, index=mats.index(cfg["matching"]) if cfg["matching"] in mats else 2,
                                format_func=MATCHINGS.get, key="set_match")
        if matching == "boolean":
            mode = st.radio("Query mode (BoW only)", ["AND", "OR"], index=["AND", "OR"].index(cfg["bool_mode"]), horizontal=True, key="set_bool",
                            help="AND: all terms · OR: at least one term. No ranking: results sorted by NEWID.")
            model = "bow"
        else:
            mode = cfg["bool_mode"]
            model = st.radio("Weighting model", list(names), index=list(names).index(cfg["model"]), format_func=names.get, horizontal=True, key="set_model")
        C.md('<div class="lm-muted"><b>Available measures</b><br>Boolean (BoW only): AND / OR · Dot product · Cosine · Dice · Jaccard · Euclidean distance<br>'
             'Optional bonus models (not required): fuzzy Boolean, p-norm, LSI.</div>')
    with b, st.container(key="card-set2"):
        mt = int(st.number_input("Maximum processed query terms", 1, 100, int(cfg["max_terms"]), key="set_max"))
        ov = st.radio("On limit exceeded", ["Reject with message", "Truncate"], index=0 if cfg["overflow"] == "reject" else 1, horizontal=True, key="set_ov")
        k = int(st.number_input("Results shown (K)", 1, 100, int(cfg["k"]), key="set_k", help="Top 5, 10, 20…"))
        C.md('<div class="lm-muted">Length is checked after the shared preprocessing pipeline. If truncating, the first processed terms are kept and the user is notified.</div>')
    steps = " → ".join(s.replace("_", " ").capitalize() for s in sidx.pipeline.steps)
    C.md(f'<div class="lm-info" style="margin:10px 0"><b>The same language rules, every time.</b><br>Index pipeline: {steps}. '
         f'Queries use exactly this pipeline and order. TF-IDF queries use the collection IDF = log2(N / df); out-of-vocabulary terms are ignored and reported.<br>'
         'Candidates are scored from inverted posting lists only; zero-score documents are omitted; ties are resolved by ascending NEWID. '
         'Similarity: descending score. Euclidean: ascending distance. Boolean: no ranking, ascending NEWID.</div>')
    with st.container(key="card-prev"):
        q = st.text_input("Preview query", "OPEC oil prices", key="set_prev")
        prep = sidx.prepare_query(q, mt, "reject" if ov.startswith("Reject") else "truncate")
        if prep["error"]:
            st.warning(prep["error"])
        else:
            rk = sidx.rank(prep["terms"], model, matching, mode)[:k]
            C.md(f'<div style="color:var(--blue);font-size:13px"><b>{" · ".join(prep["terms"])}</b> / {len(prep["terms"])} terms / '
                 f'{MODEL_LABEL[model]} / {MATCHINGS[matching].split(" (")[0]} / Top {k}</div>'
                 + "".join(f'<div style="font-size:12.5px;padding:3px 0">{i}. NEWID {sidx.labels[d]} · {docs.get(sidx.labels[d], {}).get("title", "")} · '
                           f'{"—" if matching == "boolean" else format(s, ".4f")}</div>' for i, (d, s) in enumerate(rk, 1)))
        new = dict(cfg, model=model, matching=matching, bool_mode=mode, max_terms=mt, overflow="reject" if ov.startswith("Reject") else "truncate", k=k)
        c1, c2, _ = st.columns([1, 1.3, 2])
        if c1.button("Save configuration", type="primary", key="set_save", width="stretch"):
            p2store.write_json("config.json", new)
            S.set_msg = "Configuration saved. The search interface reads it immediately; the index is not regenerated."
        c2.download_button("Download search_config.json", json.dumps(new, indent=2), file_name="search_config.json", width="stretch")
        if S.get("set_msg"):
            st.success(S.pop("set_msg"))


# =================================================================== 3. evaluation setup
def _queries_state():
    saved = p2store.read_json("queries.json", {}) or {}
    return {r["cls"]: r["desc"] for r in saved.get("queries", [])}, saved.get("frozen_at")


def evalsetup():
    _head("Evaluation setup", "Make every experiment comparable.", "Freeze the query set, choose configurations, and retain full rankings.")
    sidx, docs = _engine()
    if sidx is None:
        _need_index()
        return
    classes = _classes()
    saved, frozen_at = _queries_state()
    C.md(f'<div class="lm-note"><b>Experiment EVAL-001 · {"Frozen inputs" if frozen_at else "Queries not frozen yet"}</b><br>'
         f'Index {p2store.config().get("index", "")} · {sidx.n:,} documents · {len(classes)} classes · classes.json + qrels.txt<br>'
         f'{2 * len(classes)} query formulations = {len(classes)} Q-nom + {len(classes)} Q-desc. Descriptions contain 3–8 words.'
         f'{"<br>Frozen at " + frozen_at if frozen_at else ""}</div>')
    with st.container(key="card-queries"):
        C.md('<div class="lm-title" style="font-size:22px">Define the question before measuring it.</div>'
             '<div class="lm-muted">Use cat-descriptions_120396.txt as a writing aid. “acq” and “money-fx” may miss vocabulary terms: compare both formulations explicitly.</div>')
        descs, bad = {}, []
        for c in classes:
            x, y = st.columns([1, 4], vertical_alignment="center")
            x.markdown(f"**{c}**")
            descs[c] = y.text_input(f"Q-desc {c}", saved.get(c, p2store.DEFAULT_DESC.get(c, "")), key=f"qd_{c}", label_visibility="collapsed").strip()
            n = len(descs[c].split())
            if not 3 <= n <= 8:
                bad.append(f"{c} ({n} words)")
        if bad:
            st.warning("A description needs 3 to 8 words: " + ", ".join(bad))
        if st.button("Freeze queries.json", type="primary", key="freeze", disabled=bool(bad)):
            p2store.write_json("queries.json", {"frozen_at": datetime.now().isoformat(timespec="seconds"),
                                                "queries": [{"cls": c, "nom": c, "desc": descs[c]} for c in classes]})
            st.rerun()
    full = st.toggle("Full ranked grid (4 models × 5 measures = 20 configurations, recommended)", value=True, key="ev_full")
    cfgs = ev.required_configs(full)
    with st.container(key="card-grid"):
        C.md(f'<div class="lm-title" style="font-size:22px">Required runs · {len(cfgs)} ranked + 2 Boolean configurations</div>')
        head = "".join(f"<th>{MATCHINGS[m].split(' (')[0]}</th>" for m in RANKED)
        rows = "".join("<tr><td>" + MODEL_LABEL[m] + "</td>" + "".join(f"<td>{'On' if (m, k) in cfgs else '—'}</td>" for k in RANKED) +
                       f"<td>{'AND / OR' if m == 'bow' else '—'}</td></tr>" for m in MODELS)
        C.md(f'<table class="lm-table"><tr><th>Model</th>{head}<th>Boolean</th></tr>{rows}</table>'
             '<div class="lm-muted" style="margin-top:8px">Minimum: cosine + dot product for all four models; all ranked measures on TF-IDF. Boolean runs use BoW and set measures only.</div>')
    C.md(f'<div class="lm-info" style="margin:10px 0"><b>Full non-zero rankings, not the interface’s Top K.</b><br>{len(cfgs)} ranked configurations × {2 * len(classes)} formulations = '
         f'{len(cfgs) * 2 * len(classes)} ranked lists, plus {2 * 2 * len(classes)} Boolean result sets. One TREC run file per ranked configuration. '
         'Computed: P/R/F at K=10 and 20, P@5/10/20, P@k for k=1…50, AP, R-precision, RR, nDCG@10, 11-point interpolated precision; aggregated separately per formulation.</div>')
    a, b, c = st.columns([1, 1.4, 1.4])
    if a.button("Run evaluation", type="primary", key="run_eval", disabled=not frozen_at, width="stretch"):
        cmap = p2store.read_json("classes.json", {}) or {}
        qs = [{"cls": r["cls"], "form": f, "text": r[f]} for r in p2store.read_json("queries.json")["queries"] for f in ("nom", "desc")]
        bar = st.progress(0.0, "Starting…")
        res = ev.run_experiment(sidx, qs, cmap, cfgs, progress=lambda p, t: bar.progress(min(1.0, p), t))
        for name, v in res["configs"].items():
            p2store.write_text(f"runs/{name}.run", "\n".join(v.pop("run")) + "\n")
        res["meta"] = {"date": datetime.now().isoformat(timespec="seconds"), "index": p2store.config().get("index", ""), "classes": classes,
                       "n_docs": sidx.n, "full_grid": full}
        p2store.write_json("eval.json", res)
        p2store.write_text("qrels.txt", "\n".join(ev.build_qrels(cmap, classes)) + "\n")
        bar.progress(1.0, "Done")
        st.success(f"{len(res['configs'])} ranked configurations evaluated. Open the Evaluation dashboard.")
    if not frozen_at:
        a.caption("Freeze the queries first.")
    qtxt = json.dumps(p2store.read_json("queries.json", {}), indent=2)
    b.download_button("Export query set (queries.json)", qtxt, file_name="queries.json", width="stretch", disabled=not frozen_at)
    q = p2store.read_text("qrels.txt")
    c.download_button("Export qrels.txt", q or "", file_name="qrels.txt", width="stretch", disabled=not q)


# =================================================================== 4. evaluation dashboard
def _need_eval():
    with st.container(key="card-noeval"):
        C.md('<div class="lm-title">No evaluation yet</div><div class="lm-muted">Freeze the queries and run the evaluation first.</div>')
        st.button("Go to Evaluation setup", on_click=goto, args=("p2_evalsetup",), key="ne_go", type="primary")


def _figs(res, form):
    cf, classes = res["configs"], res["meta"]["classes"]
    cos = {m: cf[f"{m}-cosine"] for m in MODELS if f"{m}-cosine" in cf}
    mats = {k: cf[f"tfidf-{k}"] for k in RANKED if f"tfidf-{k}" in cf}
    lab = {"desc": "Q-desc", "nom": "Q-nom"}[form]
    ap = {m: [v["per_query"][ev.qid(c, form)]["ap"] for c in classes] for m, v in cos.items()}
    return {
        "models_rp": charts.recall_precision(f"Models · 11-point recall / precision (cosine · {lab})", {m: v["agg"][form]["interp"] for m, v in cos.items()}),
        "matching_rp": charts.recall_precision(f"Matching · TF-IDF · 11-point R/P ({lab})", {k: v["agg"][form]["interp"] for k, v in mats.items()}),
        "ap_query": charts.ap_by_query(ap, classes),
        "pk": charts.p_at_k({m: v["agg"][form]["pk"] for m, v in cos.items()})}


def dashboard():
    _head("Evaluation dashboard", "See what each model reveals.", "Compare retrieval quality across models, matching functions, and query formulations.")
    res = p2store.read_json("eval.json")
    if not res:
        _need_eval()
        return
    meta = res["meta"]
    a, b = st.columns([1, 3], vertical_alignment="center")
    form = a.radio("Formulation", ["desc", "nom"], format_func={"desc": "Q-desc", "nom": "Q-nom"}.get, horizontal=True, key="dash_form")
    b.markdown(C.chip(f"EVAL · {meta['date'][:16].replace('T', ' ')}", "grey") + C.chip(f"{meta['n_docs']:,} documents", "grey") +
               C.chip(f"{len(res['configs'])} ranked configurations", "yellow"), unsafe_allow_html=True)
    cf = res["configs"]
    best = max(cf, key=lambda n: cf[n]["agg"][form]["map"])
    g = cf[best]["agg"][form]
    other = "nom" if form == "desc" else "desc"
    C.md(f'<div class="lm-note"><b>Best MAP for {"Q-desc" if form == "desc" else "Q-nom"}: {ev.config_name(cf[best]["model"], cf[best]["matching"])}.</b><br>'
         f'MAP {g["map"]:.3f} · Mean P@10 {g["p10"]:.3f} · R-precision {g["rprec"]:.3f} · MRR {g["mrr"]:.3f} · nDCG@10 {g["ndcg10"]:.3f}<br>'
         f'Same configuration with {"Q-nom" if other == "nom" else "Q-desc"}: MAP {cf[best]["agg"][other]["map"]:.3f}. '
         'These values are measured on your corpus: interpret them in the report.</div>')
    figs = _figs(res, form)
    c1, c2 = st.columns(2, gap="medium")
    c3, c4 = st.columns(2, gap="medium")
    for col, k in zip((c1, c2, c3, c4), ("models_rp", "matching_rp", "ap_query", "pk")):
        with col, st.container(key=f"card-fig-{k}"):
            st.pyplot(figs[k], clear_figure=False)
    with st.container(key="card-allcfg"):
        C.md('<div class="lm-title" style="font-size:22px">All required ranked configurations</div>'
             f'<div class="lm-muted">Metrics: {"Q-desc" if form == "desc" else "Q-nom"}; the other formulation’s MAP is shown alongside. Aggregates average the {len(res["meta"]["classes"])} queries of a formulation.</div>')
        rows = ""
        for n, v in cf.items():
            x, y = v["agg"][form], v["agg"][other]["map"]
            rows += (f'<tr class="{"total" if n == best else ""}"><td>{ev.config_name(v["model"], v["matching"])}</td><td>{x["map"]:.3f}</td><td>{x["p10"]:.3f}</td>'
                     f'<td>{x["rprec"]:.3f}</td><td>{x["mrr"]:.3f}</td><td>{x["ndcg10"]:.3f}</td><td>{y:.3f}</td></tr>')
        C.md(f'<table class="lm-table"><tr><th>Configuration</th><th>MAP</th><th>P@10</th><th>R-prec.</th><th>MRR</th><th>nDCG@10</th>'
             f'<th>{"Q-nom" if form == "desc" else "Q-desc"} MAP</th></tr>{rows}</table>')
    with st.container(key="card-bool"):
        C.md('<div class="lm-title" style="font-size:22px">Boolean · unranked, set measures only</div>')
        rows = "".join(f'<tr><td>{m}</td><td>{v[form]["p"]:.3f}</td><td>{v[form]["r"]:.3f}</td><td>{v[form]["f"]:.3f}</td><td>NEWID ascending</td></tr>'
                       for m, v in res["boolean"].items())
        C.md(f'<table class="lm-table"><tr><th>BoW mode</th><th>Precision</th><th>Recall</th><th>F-measure</th><th>Ordering</th></tr>{rows}</table>'
             '<div class="lm-muted" style="margin-top:8px">No AP, MAP, reciprocal rank, nDCG or ranking curves are attributed to Boolean sets.</div>')
    d1, d2, d3, d4 = st.columns(4)
    table = [{"configuration": n, "model": v["model"], "matching": v["matching"],
              **{f"{f}_{k}": round(v["agg"][f][k], 4) for f in ("desc", "nom") for k in ("map", "p10", "rprec", "mrr", "ndcg10")}} for n, v in cf.items()]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(table[0]))
    w.writeheader()
    w.writerows(table)
    d1.download_button("Tables · CSV", buf.getvalue(), file_name="evaluation_tables.csv", mime="text/csv", width="stretch")
    d2.download_button("Tables · JSON", json.dumps(table, indent=1), file_name="evaluation_tables.json", width="stretch")
    d3.download_button("Charts · PNG (zip)", p2store.zip_files({f"{k}_{form}.png": charts.png(f) for k, f in _figs(res, form).items()}),
                       file_name=f"evaluation_charts_{form}.zip", width="stretch")
    import os
    runs = {fn: open(os.path.join(p2store.DIR, "runs", fn), "rb").read() for fn in sorted(os.listdir(os.path.join(p2store.DIR, "runs")))} \
        if os.path.isdir(os.path.join(p2store.DIR, "runs")) else {}
    d4.download_button("TREC run bundle", p2store.zip_files(runs), file_name="trec_runs.zip", type="primary", width="stretch", disabled=not runs)
    e1, e2, _ = st.columns([1, 1, 3])
    e1.button("Open query analysis", on_click=goto, args=("p2_query",), key="d_qa")
    e2.button("Open validation checks", on_click=goto, args=("p2_valid",), key="d_vl")


# =================================================================== 5. query analysis
def query():
    _head("Query analysis", "Look closer at one question.", "Inspect ranked relevance, per-query measures, and precision at every relevant hit.")
    res = p2store.read_json("eval.json")
    if not res:
        _need_eval()
        return
    classes, cf = res["meta"]["classes"], res["configs"]
    a, b = st.columns(2)
    qopts = [ev.qid(c, f) for c in classes for f in ("desc", "nom")]
    q = a.selectbox("Query", qopts, key="qa_q", format_func=lambda x: x.replace("-desc", " / Q-desc").replace("-nom", " / Q-nom"))
    cfgname = b.selectbox("Configuration", list(cf), key="qa_cfg", index=list(cf).index("tfidf-cosine") if "tfidf-cosine" in cf else 0,
                          format_func=lambda n: ev.config_name(cf[n]["model"], cf[n]["matching"]))
    m = cf[cfgname]["per_query"][q]
    cls = q.rsplit("-", 1)[0]
    text = next((r[q.rsplit("-", 1)[1]] for r in p2store.read_json("queries.json", {"queries": []})["queries"] if r["cls"] == cls), q)
    C.md(f'<div class="lm-note"><b>{C.esc(text)}</b><br>EVAL · {m["R"]:,} class-relevant documents in the corpus · {m["retrieved"]:,} documents retrieved (full non-zero ranking retained). '
         f'Terms: {" · ".join(res["queries"].get(q, []))}</div>')
    with st.container(key="card-qa1"):
        C.md('<div class="lm-title" style="font-size:22px">Precision, recall, and more than a single score.</div>')
        cut5 = round(m["p5"] * 5)
        rows = f'<tr><td>K=5</td><td>{cut5}</td><td>{m["p5"]:.4f}</td><td>{cut5 / m["R"] if m["R"] else 0:.4f}</td><td>{ev.f_measure(m["p5"], cut5 / m["R"] if m["R"] else 0):.4f}</td></tr>'
        for k in ev.KS:
            c = m[f"cut{k}"]
            rows += f'<tr><td>K={k}</td><td>{c["hits"]}</td><td>{c["p"]:.4f}</td><td>{c["r"]:.4f}</td><td>{c["f"]:.4f}</td></tr>'
        C.md(f'<table class="lm-table"><tr><th>Cutoff</th><th>Relevant hits</th><th>Precision</th><th>Recall</th><th>F1</th></tr>{rows}</table>'
             f'<div style="color:var(--blue);font-size:13px;margin-top:10px">AP {m["ap"]:.4f} · R-precision {m["rprec"]:.4f} · Reciprocal rank {m["rr"]:.4f} · nDCG@10 {m["ndcg10"]:.4f}<br>'
             f'P@5 {m["p5"]:.4f} · P@10 {m["p10"]:.4f} · P@20 {m["p20"]:.4f} · Binary relevance gain</div>')
    with st.container(key="card-qa2"):
        C.md('<div class="lm-title" style="font-size:22px">Relevant hits · precision and recall at each hit</div>')
        hits = m["hits"]
        rows = "".join(f"<tr><td>{r}</td><td>{h}</td><td>{p:.4f}</td><td>{rc:.4f}</td></tr>" for r, h, p, rc in hits if r <= 10)
        C.md(f'<table class="lm-table"><tr><th>Relevant rank</th><th>Hits so far</th><th>Precision</th><th>Recall</th></tr>{rows}</table>'
             '<div class="lm-muted" style="margin-top:8px">Preview of the relevant hits in the first 10 positions. The export includes every relevant hit of the retained ranking.</div>')
    with st.container(key="card-qa3"):
        C.md('<div class="lm-title" style="font-size:22px">11-point interpolated precision</div>')
        ip = m["interp"]
        C.md('<table class="lm-table"><tr><th>Recall</th>' + "".join(f"<th>{i / 10:.1f}</th>" for i in range(11)) + "</tr><tr><td>Precision</td>" +
             "".join(f"<td>{v:.2f}</td>" for v in ip) + '</tr></table><div class="lm-muted" style="margin-top:8px">At each recall level r: the maximum precision over all observed recall ≥ r (full ranking).</div>')
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["query", "config", "rank", "hits_so_far", "precision", "recall"])
    for r, h, p, rc in m["hits"]:
        w.writerow([q, cfgname, r, h, f"{p:.4f}", f"{rc:.4f}"])
    st.download_button("Export per-query measures (CSV)", buf.getvalue(), file_name=f"{q}_{cfgname}.csv", type="primary")
    C.md('<div class="lm-note"><b>Q-nom vs Q-desc, and overlapping classes.</b> Compare the class name with its description. Review “acq” and “money-fx” for vocabulary mismatch; '
         'inspect wheat / corn / grain overlaps before attributing model gains. Record your explanations next to the exported evidence.</div>')


# =================================================================== 6. validation lab
def _fill_state():
    rows, info = validation.run_search_checks()
    S.val = {"rows": rows, "info": info, "td3": validation.run_td3_checks(), "ts": datetime.now().isoformat(timespec="seconds")}


def validation_lab():
    _head("Validation lab", "Confidence starts with known answers.", "Reference checks from the assignment, executed with the project’s own code.")
    st.button("Run reference checks", type="primary", on_click=_fill_state, key="val_run")
    v = S.get("val")
    if not v:
        C.md('<div class="lm-note"><b>Expected references · Not run.</b> These are the professor’s reference values. Actual values and deltas stay empty until the checks are executed.</div>')
    d = "".join(f'<div style="font-size:12.5px">{n}: {C.esc(raw)}</div>' for n, raw in validation.DOCS)
    C.md(f'<div class="lm-cardbox"><div class="lm-title">Search validation · 3 documents</div>{d}<div style="color:var(--blue);font-size:12.5px;margin-top:8px">'
         'Tag cleaning → Normalization → Stopwords (as, its, is at minimum) → Porter stemming<br>IDF = log₂(N / df). The query is weighted like the documents.<br>'
         '“OPEC oil prices” → (opec, oil, price)<br>d1 → (oil, price, rise, oil, price, rose, opec, cut, output)</div>'
         '<div class="lm-muted">Porter does not change the irregular “rose” to “rise”. Title terms are kept when validating d1.</div></div>')
    names = {"cosine": "Cosine", "dot": "Dot product", "dice": "Dice", "jaccard": "Jaccard", "euclidean": "Euclidean"}
    lab = {"bow": "BoW", "f": "F", "tf": "TF", "tfidf": "TF-IDF"}
    rows = ""
    for (model, meas), exp in validation.EXPECTED.items():
        cells = ""
        for i, lbl in enumerate(("d1", "d2", "d3")):
            if v:
                r = next(x for x in v["rows"] if x[:3] == (model, meas, lbl))
                cells += f'<td>{exp[i]:.4f}<br><span style="color:{"#1F7A3D" if r[-1] else "#B3261E"}">{r[4]:.4f} {"✓" if r[-1] else "✗"}</span></td>'
            else:
                cells += f"<td>{exp[i]:.4f}</td>"
        rows += f"<tr><td>{lab[model]} · {names[meas]}</td>{cells}</tr>"
    C.md(f'<div class="lm-cardbox"><div class="lm-title">Expected{" / actual" if v else ""} · cosine, dot product, Dice, Jaccard, Euclidean</div>'
         f'<table class="lm-table"><tr><th>Model · measure</th><th>d1</th><th>d2</th><th>d3</th></tr>{rows}</table>'
         '<div class="lm-muted" style="margin-top:8px">Euclidean distances sort ascending; d2 and d3 tie, broken by ascending NEWID. Tolerance 1e-4.</div></div>')
    t = ""
    for i, (name, seq, eap, rp_e) in enumerate((n, s, a, r) for n, (s, a, r) in validation.TD3.items()):
        act = ""
        if v:
            r = v["td3"][i]
            act = f'<td>{r[3]:.4f} / {r[5]:.2f} <span style="color:{"#1F7A3D" if r[-1] else "#B3261E"}">{"✓" if r[-1] else "✗"}</span></td>'
        else:
            act = "<td>—</td>"
        t += f"<tr><td>{name} · {seq}</td><td>{eap:.4f} / {rp_e:.2f}</td>{act}</tr>"
    C.md(f'<div class="lm-cardbox"><div class="lm-title">TD 3 · Exercise 2 · four relevant documents</div>'
         f'<table class="lm-table"><tr><th>System / relevance sequence</th><th>Expected AP / R-precision</th><th>Actual</th></tr>{t}</table></div>')
    with st.container(key="card-verify"):
        C.md('<div class="lm-title">Verify at least one configuration with trec_eval / pytrec_eval.</div>'
             '<div class="lm-muted">Run trec_eval on a TREC run file and the qrels from the dashboard, then import its output (lines “measure  all  value”). '
             'Verification libraries are for checking only, not for implementing your metrics.</div>')
        res = p2store.read_json("eval.json")
        up = st.file_uploader("trec_eval output", type=["txt", "out", "log"], key="trec_up")
        if res and up is not None:
            cfgs = list(res["configs"])
            c1, c2 = st.columns(2)
            name = c1.selectbox("Configuration", cfgs, key="vf_cfg", index=cfgs.index("tfidf-cosine") if "tfidf-cosine" in cfgs else 0)
            form = c2.selectbox("Formulation (run file restricted to its queries)", ["desc", "nom"], key="vf_form")
            ref = validation.parse_trec_eval(up.getvalue().decode("utf-8", "replace"))
            mine = res["configs"][name]["agg"][form]
            rows, ok_all = "", True
            for tname, key in validation.TREC_MAP.items():
                if tname in ref:
                    delta = mine[key] - ref[tname]
                    ok = abs(delta) <= 1e-4
                    ok_all &= ok
                    rows += f"<tr><td>{tname}</td><td>{ref[tname]:.4f}</td><td>{mine[key]:.4f}</td><td>{delta:+.5f}</td><td>{'✓' if ok else '✗'}</td></tr>"
            C.md(f'<table class="lm-table"><tr><th>Measure</th><th>trec_eval</th><th>Lumen</th><th>Delta</th><th>Status</th></tr>{rows}</table>' if rows
                 else '<div class="lm-note">No “measure all value” line recognised in this file.</div>')
            S.verify_ok = (name, form, ok_all, rows != "")
        elif res is None:
            C.md('<div class="lm-muted">Run the evaluation first to compare with trec_eval.</div>')
    if v:
        ok = all(r[-1] for r in v["rows"]) and all(r[-1] for r in v["td3"])
        report = ["# Lumen · Validation report", f"Date: {v['ts']}", f"Query terms: {', '.join(v['info']['query_terms'])}", "IDF: log2(N/df)", ""]
        report += [f"- {lab[r[0]]} / {r[1]} / {r[2]}: expected {r[3]:.4f}, actual {r[4]:.4f}, delta {r[5]:+.5f}, {'OK' if r[-1] else 'FAIL'}" for r in v["rows"]]
        report += [f"- TD3 {r[0]} ({r[1]}): AP {r[2]:.4f} vs {r[3]:.4f}; R-precision {r[4]:.2f} vs {r[5]:.2f}, {'OK' if r[-1] else 'FAIL'}" for r in v["td3"]]
        C.md(f'<div class="{"lm-ok" if ok else "lm-note"}" style="margin-top:10px">{"All reference values reproduced within 1e-4." if ok else "Some values differ: see the ✗ marks."}</div>')
        st.download_button("Export validation report", "\n".join(report), file_name="validation_report.md", key="val_dl")
