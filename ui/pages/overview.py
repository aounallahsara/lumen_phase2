"""Overview: entry point of the 3-step workflow."""
import streamlit as st

from ui import components as C
from ui.state import get_corpus, goto, load_phase2_demo, load_sample


def _demo():
    load_sample()
    goto("corpus")


def _demo2():
    load_phase2_demo()
    goto("corpus")


def render():
    C.topbar("Overview")
    C.header("DYNAMIC INDEXING / REUTERS-21578", "Bring your research into focus.",
             "A clear path from local documents to reusable indexes.")
    corpus = get_corpus()
    with st.container(key="ytint-banner"):
        left, right = st.columns([1.75, 1], gap="large")
        with left:
            C.md("""<div class="lm-kicker">Your workspace is ready</div>
            <div class="lm-h2">Start with a little source material.</div>
            <div class="lm-muted" style="max-width:430px;margin-bottom:6px">Choose a local Reuters-21578 subset. Lumen will help you check
            your documents, shape the text, and prepare every index in one run.</div>""")
            b1, b2, _ = st.columns([1.25, 1.1, 1.2])
            b1.button("Import local files  →", type="primary", on_click=goto, args=("corpus",), key="ov_import")
            b2.button("Explore demo run", on_click=_demo, key="ov_demo")
            st.button("Load the Phase 2 demo corpus (1,100 labeled documents, invented text)", on_click=_demo2, key="ov_demo2", type="tertiary")
        with right:
            if corpus and corpus.docs:
                title, line = f"{corpus.readable:,} documents ready", f"{len(corpus.files)} local files · {corpus.detected:,} records detected"
            else:
                title, line = "No corpus loaded", "Your original files stay unchanged."
            with st.container(key="card-ov-corpus"):
                C.md(f"""<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#2350D5" stroke-width="2"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/></svg>
                <div class="lm-title" style="font-size:20px;margin-top:8px">{C.esc(title)}</div>
                <div class="lm-muted">{C.esc(line)}</div>
                <div style="height:3px;background:#F6E27A;border-radius:2px;margin:12px 0 10px"></div>
                <div class="lm-muted" style="font-size:11px">SGML · XML · Plain text · CSV</div>""")
    C.md('<div class="lm-section" style="font-size:22px;margin-top:26px">A deliberate workflow. Three clear steps.</div>')
    steps = [("01", "Import & validate", "Select files, choose a subset, and inspect the source."),
             ("02", "Configure your pipeline", "Choose and reorder all five optional NLP operations."),
             ("03", "Generate & save", "Build 4 models × 3 representations. Save what you need.")]
    for col, (n, t, d) in zip(st.columns(3, gap="medium"), steps):
        with col, st.container(key=f"card-step{n}"):
            C.md(f'<div class="lm-title">{t}</div><div class="lm-step-n">{n}</div><div class="lm-muted">{d}</div>')
    C.footer()
