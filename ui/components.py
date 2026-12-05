"""Reusable HTML blocks and config-bound widgets."""
import html as _html

import streamlit as st

S = st.session_state
esc = _html.escape

LOGO = ('<svg width="30" height="30" viewBox="0 0 30 30" fill="none" stroke="#E8C84A" stroke-width="2" stroke-linecap="round">'
        '<path d="M15 2v7M15 21v7M2 15h7M21 15h7M5.8 5.8l5 5M19.2 19.2l5 5M24.2 5.8l-5 5M10.8 19.2l-5 5"/></svg>')


def h(s):
    """Strip indentation / blank lines so Markdown never treats HTML as a code block."""
    return "\n".join(line.strip() for line in s.strip().splitlines() if line.strip())


def md(s):
    st.markdown(h(s), unsafe_allow_html=True)


def chip(text, kind="grey"):
    return f'<span class="chip chip-{kind}">{esc(text)}</span>'


def pre(text, cls="code", limit=900):
    text = text if len(text) <= limit else text[:limit].rstrip() + " …"
    lines = [esc(ln) if ln.strip() else "&#8203;" for ln in text.splitlines()] or ["&#8203;"]
    return f'<div class="{cls}">' + "\n".join(lines) + "</div>"


def fmt_int(n):
    return f"{n:,}"


def topbar(current, phase="Phase 1"):
    md(f"""<div class="lm-topbar"><span>Desktop / {phase} / <span class="cur">{esc(current)}</span></span>
    <span class="lm-badge">Administrator</span></div>""")


def header(eyebrow, title, sub):
    md(f"""<div class="lm-eyebrow">{esc(eyebrow)}</div><div class="lm-h1">{esc(title)}</div>
    <div class="lm-sub">{esc(sub)}</div>""")


def footer():
    md("""<div class="lm-foot"><span>Lumen / Information retrieval lab</span>
    <span>Local indexing · Nothing leaves your machine</span></div>""")


def need_corpus(corpus, goto):
    """Empty-state shown when a page needs documents that are not loaded yet."""
    with st.container(key="card-empty"):
        md('<div class="lm-title">No corpus loaded</div><div class="lm-muted">Import a local Reuters-21578 subset first.</div>')
        st.button("Go to corpus import", type="primary", on_click=goto, args=("corpus",), key="empty_go")


def need_index(goto):
    with st.container(key="card-noindex"):
        md('<div class="lm-title">No indexes generated yet</div><div class="lm-muted">Run the generation first: results appear here afterwards.</div>')
        st.button("Go to NLP pipeline", type="primary", on_click=goto, args=("pipeline",), key="noidx_go")


# ---- config-bound widgets: values survive page changes ------------------------------------
def _seed(key, value):
    if key not in S:
        S[key] = value


def wcheck(label, cfg, k, **kw):
    key = "w_" + k
    _seed(key, cfg[k])
    cfg[k] = st.checkbox(label, key=key, **kw)
    return cfg[k]


def wselect(label, options, cfg, k, **kw):
    key = "w_" + k
    _seed(key, cfg[k] if cfg[k] in options else options[0])
    cfg[k] = st.selectbox(label, options, key=key, **kw)
    return cfg[k]


def wtext(label, cfg, k, height=120, **kw):
    key = "w_" + k
    _seed(key, cfg[k])
    cfg[k] = st.text_area(label, key=key, height=height, **kw)
    return cfg[k]


def wnumber(label, cfg, k, **kw):
    key = "w_" + k
    _seed(key, cfg[k])
    cfg[k] = st.number_input(label, key=key, **kw)
    return cfg[k]
