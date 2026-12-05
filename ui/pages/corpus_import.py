"""Corpus import: local files, subset & parsing, validation, source preview."""
import streamlit as st

from core.corpus import SOURCE_MODES
from ui import components as C
from ui.state import S, add_file, get_corpus, goto


def _clear():
    S.files, S.preview_i, S.replace_idx = [], 0, None


def _remove(i):
    if 0 <= i < len(S.files):
        S.files.pop(i)
    S.replace_idx = None
    S.preview_i = 0


def _replace(i):
    S.replace_idx = i


def _step(delta, total):
    S.preview_i = (S.preview_i + delta) % max(1, total)


def render():
    C.topbar("Corpus import")
    C.header("DYNAMIC INDEXING / REUTERS-21578", "Every index starts at the source.",
             "01 / Import a local Reuters-21578 subset and validate it before processing.")
    left, right = st.columns([1, 1], gap="large")

    # ------------------------------------------------------------------ left
    with left:
        with st.container(key="drop-zone"):
            C.md("""<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#2350D5" stroke-width="2"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M12 16v-5M9.5 13.5 12 11l2.5 2.5"/></svg>
            <div class="lm-title">Drop source files here</div>
            <div class="lm-muted">Or browse your computer · .sgm .sgml .xml .txt .csv</div>""")
            if S.replace_idx is not None and 0 <= S.replace_idx < len(S.files):
                st.info(f"Choose the file that replaces “{S.files[S.replace_idx]['name']}”.")
            else:
                S.replace_idx = None
            ups = st.file_uploader("Source files", type=["sgm", "sgml", "xml", "txt", "csv"],
                                   accept_multiple_files=True, key=f"up_{S.uploader_n}",
                                   label_visibility="collapsed")
            C.md('<div class="lm-muted" style="font-size:11px">Only selected files are read. No folder access assumed.</div>')
        if ups:
            for f in ups:
                add_file(f.name, f.getvalue())
            S.uploader_n += 1
            st.rerun()

        corpus = get_corpus()
        with st.container(key="card-files"):
            C.md('<div class="lm-title" style="font-size:20px">Selected files</div>')
            if corpus:
                C.md(C.chip(f"{len(corpus.files)} files", "blue") + C.chip(f"{corpus.detected:,} detected records"))
                for i, pf in enumerate(corpus.files):
                    c1, c2 = st.columns([9, 1])
                    c1.markdown(C.h(f"""<div class="lm-file"><b>{C.esc(pf.name)}</b><br>
                        <span>{pf.kind} · {len(pf.records):,} records · {pf.size / 1024:,.0f} KB</span></div>"""),
                                unsafe_allow_html=True)
                    c2.button("✕", key=f"rm_x{i}", on_click=_remove, args=(i,), type="tertiary")
                    a, b, _ = st.columns([1.2, 1, 3])
                    a.button("Replace file", key=f"rp{i}", on_click=_replace, args=(i,), type="tertiary")
                    with b.container(key=f"grey-rm{i}"):
                        st.button("Remove", key=f"rm{i}", on_click=_remove, args=(i,), type="tertiary")
                total = sum(f.size for f in corpus.files) / 1024
                C.md(f'<div class="lm-muted" style="margin-top:6px">{total:,.0f} KB source total</div>')
            else:
                C.md('<div class="lm-muted">No file selected yet.</div>')

        with st.container(key="card-subset"):
            invalid = False
            total = corpus.detected if corpus else None
            c1, c2 = st.columns(2)
            with c1:
                S.start = int(C.wnumber("Start at record", _Proxy("start"), "start", min_value=1, step=1))
            with c2:
                S.limit = int(C.wnumber("Maximum documents", _Proxy("limit"), "limit", min_value=1, step=1))
            if total:
                if S.start > total:
                    st.error(f"Invalid value: “Start at record” cannot exceed {total:,} (the number of records in the dataset).")
                    invalid = True
                if S.limit > total:
                    st.error(f"Invalid value: “Maximum documents” cannot exceed {total:,} (the number of records in the dataset).")
                    invalid = True
            C.wselect("Source handling", SOURCE_MODES, _Proxy("source_mode"), "source_mode")
            if C.wcheck("Phase 2 · keep only documents labelled with the classes below", _Proxy("p2_filter"), "p2_filter"):
                C.wtext("Classes (TOPICS), comma separated", _Proxy("p2_classes_txt"), "p2_classes_txt", height=70)
                if corpus and corpus.unlabeled:
                    C.md(f'<div class="lm-muted">{corpus.unlabeled:,} records without any of these classes were excluded.</div>')
            C.md("""<div class="lm-muted" style="font-size:11px">Tagged: use each REUTERS body. Untagged: blank lines separate documents.
            CSV: the text column is detected automatically. Keep source IDs in the document mapping.</div>""")

    # ------------------------------------------------------------------ right
    with right:
        corpus = get_corpus()
        docs = corpus.docs if corpus else []
        with st.container(key="card-preview"):
            C.md('<div class="lm-kicker">Source preview</div><div class="lm-title" style="font-size:22px">Read before you index</div>')
            if docs:
                i = S.preview_i % len(docs)
                n1, n2, n3 = st.columns([2.2, 1, 1])
                n1.markdown(C.chip(f"Document {docs[i].label}"), unsafe_allow_html=True)
                n2.button("‹ Previous", key="pv_prev", on_click=_step, args=(-1, len(docs)), type="tertiary")
                n3.button("Next ›", key="pv_next", on_click=_step, args=(1, len(docs)), type="tertiary")
                C.md(C.pre(docs[i].raw))
                C.md(f'<div class="lm-muted" style="font-size:11px">Raw source of {C.esc(docs[i].file)}, before any pipeline step.</div>')
            else:
                C.md('<div class="lm-muted">Select files to preview a document.</div>')
            C.md('<hr style="border:none;border-top:1px solid #E6E7E4;margin:14px 0 8px">'
                 '<div class="lm-title" style="font-size:15px">Validation summary</div>')
            if corpus:
                rows = [f"{corpus.detected:,} records detected in {len(corpus.files)} files",
                        f"{corpus.selected:,} selected by subset limit",
                        f"{corpus.readable:,} readable bodies · {corpus.empty:,} empty bodies",
                        f"{corpus.outside:,} outside selection · {corpus.rejected:,} selected records rejected"]
                C.md("".join(f'<div class="lm-check"><i>✓</i>{r}</div>' for r in rows))
                if corpus.readable:
                    msg = (f"Ready to configure. All {corpus.readable:,} selected documents are valid." if not corpus.rejected
                           else f"Ready to configure. {corpus.readable:,} documents are valid; {corpus.rejected:,} empty ones were rejected.")
                    C.md(f'<div class="lm-ok">{msg}</div>')
                else:
                    C.md('<div class="lm-note">No readable document in the selection. Check the subset and source handling options.</div>')
            else:
                C.md('<div class="lm-muted">The validation summary appears once files are selected.</div>')
        C.md('<div class="lm-note">Tagged and plain text sources can share a corpus. Tag cleaning remains an optional pipeline operation.</div>')
        b1, b2 = st.columns([1, 1.4])
        b1.button("Clear selection", on_click=_clear, key="clear_sel", disabled=not S.files)
        with b2:
            st.button("Configure pipeline  →", type="primary", on_click=goto, args=("pipeline",),
                      key="to_pipeline", disabled=not docs)
    C.footer()


class _Proxy:
    """Lets the config-bound widgets read/write plain session-state entries."""

    def __init__(self, key):
        self._k = key

    def __getitem__(self, _):
        return S[self._k]

    def __setitem__(self, _, value):
        S[self._k] = value
