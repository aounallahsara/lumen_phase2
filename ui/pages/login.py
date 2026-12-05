"""Login screen: administrator, user (sign in / create account) and guest."""
import streamlit as st

from core import auth
from ui import components as C
from ui.state import S


def _enter(role, user=None, page="overview"):
    S.role, S.user, S.page = role, user, page
    S.upage = "Search"


def render():
    C.md(f'<div class="lm-logo" style="justify-content:center">{C.LOGO}<span>lumen</span></div>'
         '<div class="lm-h1" style="text-align:center;font-size:38px">Welcome back to clarity.</div>'
         '<div class="lm-sub" style="text-align:center">Prepare indexes, search the collection, keep your research.</div>')
    with st.container(key="card-login"):
        tab_admin, tab_user, tab_guest = st.tabs(["Administrator", "User", "Guest"])
        with tab_admin:
            user = st.text_input("Username", key="login_user", placeholder="admin")
            pwd = st.text_input("Password", type="password", key="login_pwd")
            if st.button("Sign in", type="primary", key="login_go", width="stretch"):
                if user.strip() and auth.login(user, pwd) == "admin":
                    _enter("admin", user.strip())
                    st.rerun()
                st.error("Invalid administrator username or password.")
        with tab_user:
            mode = st.radio("Account", ["Sign in", "Create account"], horizontal=True, key="u_mode", label_visibility="collapsed")
            if mode == "Sign in":
                u = st.text_input("Username", key="u_user")
                p = st.text_input("Password", type="password", key="u_pwd")
                if st.button("Sign in", type="primary", key="u_go", width="stretch"):
                    if u.strip() and auth.login(u, p) == "user":
                        _enter("user", u.strip(), "search")
                        st.rerun()
                    st.error("Invalid username or password.")
            else:
                u = st.text_input("Username", key="r_user", placeholder="Choose a research username")
                em = st.text_input("Email", key="r_mail", placeholder="you@university.edu")
                p1 = st.text_input("Password", type="password", key="r_p1")
                p2 = st.text_input("Confirm password", type="password", key="r_p2")
                C.md('<div class="lm-muted">Use a strong, unique password. It is stored as a salted hash, never in plain text.</div>')
                if st.button("Create account", type="primary", key="r_go", width="stretch"):
                    ok, msg = auth.register(u, em, p1, p2)
                    if ok:
                        _enter("user", u.strip(), "search")
                        st.rerun()
                    st.error(msg)
        with tab_guest:
            C.md('<div class="lm-muted">Guests can search and see the top K results. Marking, saving, downloads and history need an account.</div>')
            if st.button("Continue as guest", key="login_guest", width="stretch"):
                _enter("guest", None, "guest")
                st.rerun()
    C.md('<div class="lm-foot"><span>Lumen / Information retrieval lab</span><span>Local-first research</span></div>')
