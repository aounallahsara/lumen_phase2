"""Index explorer: inspect every generated matrix and inverted list."""
import streamlit as st

from core.indexer import MODELS, MODEL_INFO, REP_INFO, REPS
from ui import components as C
from ui.state import S, goto

PAGE_SIZE = 5
DOC_WINDOW = 4
FILTERS = ["All terms", "Present in the selected documents", "Search a term…"]


def _fmt(model, v):
    if v == 0:
        return "0"
    return f"{v:.3f}" if MODEL_INFO[model]["code"] == "d" else str(int(v))


def _cell(model, v):
    return f'<td class="{"nz" if v else ""}">{_fmt(model, v)}</td>'


def _page(delta, last):
    S.exp_page = max(0, min(last, S.exp_page + delta))


def _reset_page():
    S.exp_page = 0


def _meaning(model, ix, d):
    label = ix.doc_labels[d]
    toks = ix.doc_tokens[d]
    top, topf = (None, 0)
    for t in set(toks):
        f = toks.count(t)
        if f > topf:
            top, topf = t, f
    ex = ""
    if top:
        ex = f"“{top}” appears {topf} time{'s' if topf != 1 else ''} in document {label}."
    forms = {"bow": ("b(t, d)", "1 if the term occurs in the document, otherwise 0."),
             "f": ("f(t, d)", "How many times a term occurs in a document."),
             "tf": ("tf(t, d) = f / max_f", "Raw count divided by the highest count in the same document."),
             "tfidf": ("w(t, d) = tf × idf", "Normalized frequency weighted by how rare the term is in the corpus.")}
    formula, text = forms[model]
    return formula, f"{text} {ex}" if model in ("bow", "f") else text


def render():
    C.topbar("Index explorer")
    ix = S.index
    C.header("DYNAMIC INDEXING / REUTERS-21578", "Look inside the index.",
             f"{ix.run_id} / 12 generated artifacts. Tabs select what you inspect, never what gets built." if ix else "Generate indexes first.")
    if ix is None:
        C.need_index(goto)
        return

    labels = {m: MODEL_INFO[m]["tab"] for m in MODELS}
    with st.container(key="seg-model"):
        model = st.radio("Model", MODELS, format_func=lambda m: labels[m], horizontal=True, key="exp_model",
                         label_visibility="collapsed", on_change=_reset_page)
    left, right = st.columns([2.3, 1], gap="large")

    with left, st.container(key="card-explore"):
        C.md(f'<div class="lm-title" style="font-size:22px">{MODEL_INFO[model]["label"]} / {{REP}}</div>'.replace("{REP}", REP_INFO[S.get("exp_rep", "td")]))
        with st.container(key="seg-rep"):
            rep = st.radio("Representation", REPS, format_func=lambda r: REP_INFO[r], horizontal=True, key="exp_rep",
                           label_visibility="collapsed", on_change=_reset_page)
        info = {"dt": "Rows = words. Columns = documents. This is the transpose of Document–Term.",
                "td": "Rows = documents. Columns = words. This is the transpose of Term–Document.",
                "inv": "One posting list per term: the documents containing it, with the weight of this model."}[rep]
        C.md(f'<div class="lm-info">{info}</div>')

        # ---- documents window and term filter
        windows = [(i, min(i + DOC_WINDOW, ix.n_docs) - 1) for i in range(0, ix.n_docs, DOC_WINDOW)]
        wlabels = [f"{ix.doc_labels[a]}–{ix.doc_labels[b]}" for a, b in windows]
        f1, f2 = st.columns(2)
        flt = f1.selectbox("Filter terms", FILTERS, key="exp_filter", on_change=_reset_page)
        wsel = f2.selectbox("Document range", range(len(windows)), format_func=lambda i: wlabels[i], key="exp_win", on_change=_reset_page)
        a, b = windows[wsel]
        doc_idx = list(range(a, b + 1))
        needle = ""
        if flt == FILTERS[2]:
            needle = st.text_input("Term contains", key="exp_needle", on_change=_reset_page).strip().lower()

        dt = ix.artifacts[(model, "dt")]
        terms = list(range(len(ix.vocab)))
        if flt == FILTERS[1]:
            terms = [t for t in terms if any(dt.get(t, d) for d in doc_idx)]
        elif needle:
            terms = [t for t in terms if needle in ix.vocab[t]]
        last = max(0, (len(terms) - 1) // PAGE_SIZE)
        S.exp_page = min(S.exp_page, last)
        chunk = terms[S.exp_page * PAGE_SIZE:(S.exp_page + 1) * PAGE_SIZE]

        if rep == "dt":
            head = "".join(f'<th><a>{ix.doc_labels[d]} ↗</a></th>' for d in doc_idx)
            body = "".join(f'<tr><td class="w">{C.esc(ix.vocab[t])}</td>' + "".join(_cell(model, dt.get(t, d)) for d in doc_idx) + "</tr>" for t in chunk)
            C.md(f'<table class="lm-table"><tr><th>Word ↓ / Doc →</th>{head}</tr>{body}</table>')
            foot = f"{len(chunk)} of {len(terms):,} words · {len(doc_idx)} of {ix.n_docs:,} documents"
        elif rep == "td":
            td = ix.artifacts[(model, "td")]
            head = "".join(f'<th>{C.esc(ix.vocab[t])}</th>' for t in chunk)
            body = "".join(f'<tr><td class="w"><a style="color:#2350D5">{ix.doc_labels[d]} ↗</a></td>' + "".join(_cell(model, td.get(d, t)) for t in chunk) + "</tr>" for d in doc_idx)
            C.md(f'<div style="overflow-x:auto"><table class="lm-table"><tr><th>Doc ↓ / Word →</th>{head}</tr>{body}</table></div>')
            foot = f"{len(chunk)} of {len(terms):,} words · {len(doc_idx)} of {ix.n_docs:,} documents"
        else:
            inv = ix.artifacts[(model, "inv")]
            rows = ""
            for t in chunk:
                post = inv[ix.vocab[t]]
                if model == "bow":
                    prev = ", ".join(ix.doc_labels[d] for d in post[:4])
                else:
                    prev = ", ".join(f"({ix.doc_labels[d]}, {_fmt(model, w)})" for d, w in post[:3])
                rows += f'<tr><td class="w">{C.esc(ix.vocab[t])}</td><td>{ix.df[t]}</td><td class="nz">{C.esc(prev)}{" …" if len(post) > 4 else ""}</td></tr>'
            C.md(f'<table class="lm-table"><tr><th>Term</th><th>Documents</th><th>Postings (preview)</th></tr>{rows}</table>')
            foot = f"{len(chunk)} of {len(terms):,} terms"

        p1, p2, p3, p4 = st.columns([4, 1.2, 1, 1.2], vertical_alignment="center")
        p1.markdown(f'<span class="lm-muted" style="font-size:11px">{foot}</span>', unsafe_allow_html=True)
        p2.button("‹ Prev", key="pg_prev", on_click=_page, args=(-1, last), type="tertiary", disabled=S.exp_page == 0)
        p3.markdown(f'<span class="lm-muted" style="font-size:11px">{S.exp_page + 1} / {last + 1}</span>', unsafe_allow_html=True)
        p4.button("Next ›", key="pg_next", on_click=_page, args=(1, last), type="tertiary", disabled=S.exp_page >= last)
        C.md('<div class="lm-muted" style="font-size:11px">0 means absent, not missing. F uses integer counts; TF and TF-IDF display 3 decimals with full precision in exports.</div>')

    with right:
        with st.container(key="card-weight"):
            d_for_text = doc_idx[0]
            formula, text = _meaning(model, ix, d_for_text)
            C.md(f"""<div class="lm-title" style="font-size:22px">What the weight means</div>
            {C.chip('Inspecting ' + MODEL_INFO[model]['label'], 'blue')}
            <div class="lm-h2" style="margin:10px 0 6px">{C.esc(formula)}</div>
            <div class="lm-muted" style="color:#1C2733">{C.esc(text)}</div>
            <hr style="border:none;border-top:1px solid #E6E7E4;margin:12px 0">
            <div class="lm-kicker" style="text-transform:none;font-size:11px;color:#2B3644;font-weight:600">All generated models</div>
            <div class="lm-muted">BoW · 1 if f &gt; 0, otherwise 0<br>F · raw term count f<br>TF · f / max_f in the document<br>TF-IDF · TF × IDF</div>
            <div class="lm-muted" style="font-size:11px;margin-top:10px">Convention: IDF = log2(N / df). N = {ix.n_docs:,}; df counts documents containing the term.</div>""")
        with st.container(key="card-docdetail"):
            sel = st.selectbox("Inspect document", range(ix.n_docs), format_func=lambda i: ix.doc_labels[i], key="exp_doc")
            toks = ix.doc_tokens[sel]
            uniq = sorted(set(toks))
            C.md(f'<div class="lm-title" style="font-size:22px">Document {ix.doc_labels[sel]}</div>'
                 f'<div class="lm-muted">{C.esc(ix.doc_files[sel])} / Source ID {ix.doc_labels[sel]}</div>'
                 + C.pre(" ".join(toks) or "(no token)", limit=300)
                 + f'<div class="lm-muted">{len(toks)} final tokens · {len(uniq)} unique terms<br>max_f = {ix.max_f[sel]}</div>')
            with st.expander("Open document detail  ↗"):
                counts = sorted(((t, toks.count(t)) for t in uniq), key=lambda p: (-p[1], p[0]))
                st.dataframe({"term": [t for t, _ in counts], "f": [f for _, f in counts],
                              "df": [ix.df[ix.term_id[t]] for t, _ in counts],
                              "weight": [ix.artifacts[(model, "dt")].get(ix.term_id[t], sel) for t, _ in counts]},
                             hide_index=True, width="stretch", height=240)
        C.md(f'<div class="lm-note">Document–Term: rows = documents, columns = words. Term–Document is its transpose. All 12 artifacts remain available.</div>')

    # ---- same model, inverted view
    inv = ix.artifacts[(model, "inv")]
    with st.container(key="card-sameinv"):
        C.md('<div class="lm-title" style="font-size:22px">Same model, inverted view</div>')
        default_term = max(range(len(ix.vocab)), key=lambda t: (ix.df[t], -t))
        term = st.text_input("Term", value=ix.vocab[default_term], key="exp_term").strip().lower()
        if term in inv:
            post = inv[term]
            if model == "bow":
                shown = ", ".join(ix.doc_labels[d] for d in post[:3])
                C.md(C.chip(f"{MODEL_INFO[model]['label']} / Inverted posting list") + C.chip(f"Term: {term}", "blue")
                     + C.pre(f"{term} → {shown}{', …' if len(post) > 3 else ''}", limit=400))
            else:
                shown = ", ".join(f"({ix.doc_labels[d]}, {_fmt(model, w)})" for d, w in post[:3])
                C.md(C.chip(f"{MODEL_INFO[model]['label']} / Inverted posting list") + C.chip(f"Term: {term}", "blue")
                     + C.pre(f"{term} → {shown}{', …' if len(post) > 3 else ''}", limit=400))
            C.md(f'<div class="lm-muted" style="font-size:11px">{len(post)} documents contain “{C.esc(term)}”. Preview shows {min(3, len(post))} of {len(post)} postings.</div>')
        else:
            C.md(f'<div class="lm-note">“{C.esc(term)}” is not in the vocabulary after preprocessing (it may have been removed by a pipeline step).</div>')
    C.footer()
