"""NLP pipeline: enable / reorder the five operations and tune each one."""
import streamlit as st

from core import lexicon
from core.nlp import DEFAULT_ORDER, STEP_LABELS, Pipeline
from ui import components as C
from ui.state import S, get_corpus, start_generation

DESCRIPTIONS = {
    "tag_cleaning": "Removes SGML/XML markup (REUTERS, TEXT, BODY…) and keeps the readable text of each record.",
    "normalization": "Lowercases the text and replaces punctuation by spaces so that tokens are clean words.",
    "stopwords": "Remove common words using your own editable dictionary.",
    "stemming": "Cuts word endings with hand-written suffix rules (or the Porter algorithm coded from scratch).",
    "lemmatization": "Maps inflected forms to a lemma with a manual lemma map, optionally with plural rules.",
}


def _select(step):
    S.sel_step = step


def _move(i, delta):
    order = S.cfg["order"]
    j = i + delta
    if 0 <= j < len(order):
        order[i], order[j] = order[j], order[i]


def _restore_order():
    S.cfg["order"] = list(DEFAULT_ORDER)


def _load_dictionary():
    name = S["w_stop_dict"]
    text = {lexicon.STOP_DICTS[0]: lexicon.DEFAULT_STOPWORDS,
            lexicon.STOP_DICTS[1]: lexicon.EXTENDED_STOPWORDS}.get(name, "")
    S.cfg["stop_words"] = text
    S["w_stop_words"] = text


def _reset_dictionary():
    S.cfg["stop_dict"] = lexicon.STOP_DICTS[0]
    S["w_stop_dict"] = lexicon.STOP_DICTS[0]
    _load_dictionary()

def _import_stopwords():
    up = S.get("stop_upload")
    if up is None:
        return
    text = up.getvalue().decode("utf-8-sig", errors="ignore")
    S.cfg["stop_words"] = text
    S["w_stop_words"] = text

def _edit_rules():
    S.sel_step = "stemming" if S.cfg["stem_algo"] == lexicon.STEM_ALGOS[0] else "lemmatization"


def render():
    cfg = S.cfg
    corpus = get_corpus()
    docs = corpus.docs if corpus else []
    C.topbar("NLP pipeline")
    C.header("DYNAMIC INDEXING / REUTERS-21578", "Shape the text. Keep the meaning.",
             "02 / Every operation is optional. Its position changes the output.")
    left, right = st.columns([1, 1.45], gap="large")

    # ------------------------------------------------------------ left column
    with left:
        enabled_n = sum(1 for k in cfg["order"] if cfg["enabled"].get(k))
        with st.container(key="card-order"):
            C.md(f"""<div class="lm-kicker">{enabled_n} of 5 enabled</div>
            <div class="lm-title" style="font-size:21px">Execution order</div>
            <div class="lm-muted">Use the arrow buttons to reorder. Uncheck any step to skip it.</div>""")
            for i, sid in enumerate(cfg["order"]):
                selected = S.sel_step == sid
                with st.container(key=f"{'steprowsel' if selected else 'steprow'}-{sid}"):
                    c_n, c_ck, c_lb, c_up, c_dn = st.columns([0.9, 0.6, 3, 0.55, 0.55], vertical_alignment="center")
                    c_n.markdown(f"<span style='color:#9AA3AE'>⠿</span> <span style='font-size:12px;color:#6B7684'>{i + 1}</span>",
                                 unsafe_allow_html=True)
                    key = f"w_en_{sid}"
                    if key not in S:
                        S[key] = cfg["enabled"].get(sid, True)
                    cfg["enabled"][sid] = c_ck.checkbox(STEP_LABELS[sid], key=key, label_visibility="collapsed")
                    c_lb.button(STEP_LABELS[sid], key=f"sel_{sid}", on_click=_select, args=(sid,), type="tertiary")
                    c_up.button("", key=f"up_{sid}", icon=":material/keyboard_arrow_up:", on_click=_move, args=(i, -1),
                                type="tertiary", disabled=i == 0)
                    c_dn.button("", key=f"dn_{sid}", icon=":material/keyboard_arrow_down:", on_click=_move, args=(i, 1),
                                type="tertiary", disabled=i == len(cfg["order"]) - 1)
            st.button("Restore default order", key="restore_order", on_click=_restore_order, type="tertiary")
        C.md("""<div class="lm-note">Ordering matters: stemming before lemmatization can change the input each step receives.
        The saved configuration is reused for future queries.</div>""")

        with st.container(key="card-other"):
            C.md('<div class="lm-title" style="font-size:21px">Other step settings</div>')
            C.wselect("Tag cleaning", lexicon.TAG_MODES, cfg, "tag_mode")
            C.wcheck("Normalize to lowercase", cfg, "lowercase")
            C.wcheck("Remove punctuation", cfg, "strip_punct")
            C.wselect("Stemming", lexicon.STEM_ALGOS, cfg, "stem_algo")
            C.wselect("Lemmatization", lexicon.LEMMA_ALGOS, cfg, "lemma_algo")
            st.button("Edit suffix rules / lemma map ↗", key="edit_rules", on_click=_edit_rules, type="tertiary")
            C.md('<div class="lm-muted" style="font-size:11px">Every operation is implemented from scratch; no NLP library is used.</div>')

    # ----------------------------------------------------------- right column
    with right:
        step = S.sel_step
        pos = cfg["order"].index(step) + 1
        with st.container(key="card-step-detail"):
            C.md(f'<div class="lm-kicker">Selected step / {pos:02d}</div><div class="lm-title" style="font-size:22px">{STEP_LABELS[step]}</div>'
                 f'<div class="lm-muted">{DESCRIPTIONS[step]}</div>')
            if step == "stopwords":
                a, b = st.columns(2)
                with a:
                    C.wselect("Dictionary", lexicon.STOP_DICTS, cfg, "stop_dict", on_change=_load_dictionary)
                with b:
                    C.wselect("Matching", lexicon.STOP_MATCHING, cfg, "stop_matching")
                C.wtext("Manual stopword dictionary", cfg, "stop_words", height=110)
                n = len(lexicon.parse_word_list(cfg["stop_words"]))
                C.md(f'<div class="lm-muted" style="font-size:11px">{n} entries · comma or newline separated · lowercase</div>')
                c1, c2, _ = st.columns([1, 1.2, 1.4])
                with c1.popover("Import .txt"):
                    st.file_uploader("Stopword file", type=["txt"], key="stop_upload", on_change=_import_stopwords)
                c2.button("Reset dictionary", key="reset_dict", on_click=_reset_dictionary)
            elif step == "stemming":
                C.wnumber("Minimum stem length", cfg, "min_stem", min_value=1, max_value=8, step=1)
                if cfg["stem_algo"] == lexicon.STEM_ALGOS[0]:
                    C.wtext("Suffix rules (suffix => replacement, top to bottom)", cfg, "suffix_rules", height=200)
                else:
                    C.md('<div class="lm-info">Porter algorithm selected: the five-step stemmer coded from scratch in <code>core/porter.py</code> is used. Suffix rules are ignored.</div>')
            elif step == "lemmatization":
                C.wtext("Lemma map (form => lemma)", cfg, "lemma_map", height=200)
            elif step == "tag_cleaning":
                C.md(f'<div class="lm-info">Mode: <b>{C.esc(cfg["tag_mode"])}</b>. Change it in “Other step settings”.</div>')
            else:
                C.md('<div class="lm-info">Lowercase and punctuation options are in “Other step settings”. '
                     'Apostrophes are removed (don’t → dont); other symbols become spaces.</div>')

        with st.container(key="card-before-after"):
            doc = docs[S.preview_i % len(docs)] if docs else None
            C.md('<div class="lm-title" style="font-size:21px">A document, before and after</div>')
            if doc:
                pl = Pipeline(cfg)
                toks = pl.run(doc.raw)
                C.md(C.chip(f"Document {doc.label}") + C.chip("Live preview", "yellow"))
                C.md('<div class="lm-kicker">Before / source</div>' + C.pre(doc.raw, limit=500))
                shown = " ".join(toks[:60]) + (" …" if len(toks) > 60 else "") if toks else "(no token left)"
                C.md('<hr style="border:none;border-top:1px solid #E6E7E4"><div class="lm-kicker">After / final tokens</div>'
                     + C.pre(shown, "code tokens"))
                base = pl.baseline_token_count(doc.raw)
                C.md(f'<div class="lm-muted" style="font-size:11px">{base} word tokens → {len(toks)} tokens · {len(set(toks))} unique terms. '
                     'Tags are not word tokens.</div>')
            else:
                C.md('<div class="lm-muted">Import a corpus to preview the pipeline on a real document.</div>')

        with st.container(key="ynote-ready"):
            n_docs = len(docs)
            C.md(f"""<div class="lm-title" style="font-size:21px">Ready to generate</div>
            <div class="lm-muted" style="color:#1C2733">{n_docs:,} documents · {enabled_n} enabled steps · All models</div>
            <div class="lm-muted" style="margin:8px 0">BoW · F · TF · TF-IDF × 3 representations = 12 artifacts</div>""")
            r1, r2 = st.columns([2, 1.3], vertical_alignment="center")
            r1.markdown('<span class="lm-muted" style="font-size:11px">Review preflight before starting.</span>', unsafe_allow_html=True)
            r2.button("Generate indexes  →", type="primary", key="gen_btn", on_click=start_generation, disabled=not docs)
    C.footer()
