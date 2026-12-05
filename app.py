"""Lumen · Phase 1 (administrator indexing) + Phase 2 (search, users, evaluation) · Streamlit entry point.

Run with:  streamlit run app.py
"""
import streamlit as st

st.set_page_config(page_title="Lumen · Information retrieval lab", page_icon="✨", layout="wide",
                   initial_sidebar_state="expanded")

from ui import sidebar, state, styles                      # noqa: E402
from ui.pages import (admin2, corpus_import, explorer, generation, login, nlp_pipeline,   # noqa: E402
                      overview, results, save, user_app)

state.init()
S = st.session_state

if S.role is None:
    styles.inject(login=True)
    login.render()
    st.stop()

styles.inject()
if S.role in ("guest", "user"):                       # public search module: no administrator sidebar
    st.markdown("<style>[data-testid='stSidebar'],[data-testid='stSidebarCollapsedControl']{display:none !important}</style>",
                unsafe_allow_html=True)
    user_app.render(S.role)
    st.stop()

sidebar.render()
PAGES = {
    "overview": overview.render, "corpus": corpus_import.render, "pipeline": nlp_pipeline.render,
    "generation": generation.render, "results": results.render, "explorer": explorer.render, "save": save.render,
    "p2_corpus": admin2.corpus, "p2_settings": admin2.settings, "p2_evalsetup": admin2.evalsetup,
    "p2_dash": admin2.dashboard, "p2_query": admin2.query, "p2_valid": admin2.validation_lab,
    "guest": lambda: user_app.render("guest", embedded=True),
}
PAGES.get(S.page, overview.render)()
