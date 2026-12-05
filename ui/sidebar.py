"""Left navigation (Phase 1 admin pages + Phase 2 concept links)."""
import streamlit as st

from ui import components as C
from ui.state import PAGES, PAGES2, S, goto


def logout():
    for k in list(S.keys()):
        del S[k]


def render():
    with st.sidebar:
        C.md(f'<div class="lm-logo">{C.LOGO}<span>lumen</span></div>')
        C.md(f"""<div class="lm-side-label">Research workspace</div>
        <div class="lm-side-ws">Reuters · Local subset</div>
        <span class="chip chip-yellow">Local workspace</span>
        <div class="lm-side-label">Phase 1 / Indexing</div>""")
        for pid, label, icon in PAGES:
            st.button(label, key=f"nav_{pid}", icon=icon, on_click=goto, args=(pid,),
                      type="primary" if S.page == pid else "tertiary", width="stretch")
        C.md('<div class="lm-side-label">Phase 2 / Search &amp; evaluation</div>')
        for pid, label, icon in PAGES2:
            st.button(label, key=f"nav_{pid}", icon=icon, on_click=goto, args=(pid,),
                      type="primary" if S.page == pid else "tertiary", width="stretch")
        st.button("Open public search", key="nav_guest", icon=":material/north_east:", on_click=goto,
                  args=("guest",), type="primary" if S.page == "guest" else "tertiary", width="stretch")
        C.md('<div class="lm-side-foot">Local-first research.<br>Clear by design.<br><br>Phases 1 &amp; 2 · Admin only</div>')
        st.button("Sign out", key="logout", icon=":material/logout:", on_click=logout, type="tertiary", width="stretch")
