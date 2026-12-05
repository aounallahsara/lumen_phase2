"""Phase 2 · search interface for Guest and signed-in users (search, my searches, history, profile)."""
import time
from datetime import datetime

import streamlit as st

from core import history, p2store
from core.search import MATCHINGS, MODEL_LABEL
from core.snippet import excerpt_html
from ui import components as C
from ui.state import S


# ------------------------------------------------------------------ shared helpers
@st.cache_resource(show_spinner="Loading the search index…")
def _engine(stamp):
    return p2store.load_search_index()


def _ctx():
    sidx, docs = _engine(p2store.stamp())
    if sidx is None:
        return None
    cmap = p2store.read_json("classes.json", {}) or {}
    return {"cfg": p2store.config(), "sidx": sidx, "docs": docs, "cmap": cmap}


def _fmt(iso):
    return datetime.fromisoformat(iso).strftime("%d %b %Y · %H:%M")


def _label(cfg):
    if cfg["matching"] == "boolean":
        return "BoW", f"Boolean {cfg['bool_mode']}"
    return MODEL_LABEL[cfg["model"]], MATCHINGS[cfg["matching"]].split(" (")[0]


def _test_text(cls, form):
    if form == "nom":
        return cls
    q = p2store.read_json("queries.json", {}) or {}
    for row in q.get("queries", []):
        if row["cls"] == cls:
            return row["desc"]
    return p2store.DEFAULT_DESC.get(cls, cls)


def _goto(page):
    S.upage = S.unav = page


def _out():
    for k in list(S.keys()):
        del S[k]


# ------------------------------------------------------------------ layout
def render(role, embedded=False):
    nav = ["Search"] + (["My searches", "History", "My profile"] if role == "user" else [])
    if embedded:
        C.topbar("Public search", "Phase 2")
    else:
        a, b, c = st.columns([1, 3, 1.6], vertical_alignment="center")
        a.markdown(f'<div class="lm-logo" style="margin:0">{C.LOGO}<span>lumen</span></div>', unsafe_allow_html=True)
        with b:
            if len(nav) > 1:
                S.upage = st.segmented_control("Navigate", nav, default=S.upage if S.upage in nav else "Search",
                                               key="unav", label_visibility="collapsed") or S.upage
            else:
                S.upage = "Search"
        with c:
            if role == "user":
                st.button(f"{S.user} · Sign out", on_click=_out, key="u_out", type="tertiary")
            else:
                st.button("Guest · Sign in / Create account", on_click=_out, key="g_in", type="tertiary")
    page = S.upage if S.upage in nav else "Search"
    {"Search": _search, "My searches": _saved, "History": _history, "My profile": _profile}[page](role)
    C.md('<div class="lm-foot"><span>Lumen · Research, brought to light.</span><span>Phase 2 · Search module</span></div>')


def _need_index():
    with st.container(key="card-noindex"):
        C.md('<div class="lm-title">No search index published yet</div><div class="lm-muted">'
             'The administrator must publish an index (Phase 2 · Corpus and judgments) before searches are possible.</div>')


# ------------------------------------------------------------------ search
def _run(role, ctx, raw, test_cls):
    cfg, sidx, docs, cmap = ctx["cfg"], ctx["sidx"], ctx["docs"], ctx["cmap"]
    t0 = time.perf_counter()
    prep = sidx.prepare_query(raw, cfg["max_terms"], cfg["overflow"])
    res = {"raw": raw, "prep": prep, "results": [], "test": test_cls, "entry": None, "ms": 0.0}
    if not prep["error"]:
        model = "bow" if cfg["matching"] == "boolean" else cfg["model"]
        ranking = sidx.rank(prep["terms"], model, cfg["matching"], cfg["bool_mode"])
        res["total"] = len(ranking)
        for r, (d, s) in enumerate(ranking[:cfg["k"]], 1):
            nid = sidx.labels[d]
            rel = bool(test_cls and test_cls in cmap.get(nid, []))
            res["results"].append({"rank": r, "newid": nid, "score": None if cfg["matching"] == "boolean" else round(s, 4),
                                   "relevant": rel})
    res["ms"] = (time.perf_counter() - t0) * 1000
    m, f = _label(cfg)
    res["params"] = {"model": m, "matching": f, "K": cfg["k"], "index": cfg.get("index", "")}
    if role == "user" and not prep["error"]:
        res["entry"] = history.add_query(S.user, raw, prep["terms"], res["params"], res["results"], round(res["ms"], 1), test_cls)
    S.res = res


def _mark(eid, nid, key, ctx):
    S.res["results"] = [dict(r, relevant=bool(S[key])) if r["newid"] == nid else r for r in S.res["results"]]
    history.mark_relevant(S.user, eid, nid, S[key], ctx["cmap"])

def _pick(ctx):
    v = S.q_test
    if v == "Free query":
        S.q_text = ""                      # retour au mode libre : zone vide et modifiable
    else:
        cls, form = v.split(" / ")
        S.q_text = _test_text(cls, "nom" if form == "Q-nom" else "desc")
        S.q_run = cls                      # lance tout de suite la requête de test


def _search(role):
    ctx = _ctx()
    C.header("LUMEN / PHASE 2", "Find the facts that matter." if role == "user" else "Clear sources. Brighter questions.",
             "Mark relevant results, save this search, or download a clear record." if role == "user"
             else "Search the Reuters research collection. No account needed to explore.")
    if ctx is None:
        _need_index()
        return
    cfg = ctx["cfg"]
    classes = cfg.get("classes") or p2store.DEFAULT_CLASSES
    opts = ["Free query"] + [f"{c} / {f}" for c in classes for f in ("Q-nom", "Q-desc")]
    with st.container(key="card-search"):
        is_test = S.get("q_test", "Free query") != "Free query"
        st.text_input("Your research question", key="q_text", placeholder="Try “OPEC oil prices”",
              disabled=is_test,
              help="Locked while a test query is selected. Choose “Free query” to type your own question."
              if is_test else None)
        a, b, _ = st.columns([1, 2, 2])
        go = a.button("Search", type="primary", key="q_go", width="stretch")
        b.selectbox("Test queries", opts, key="q_test", on_change=_pick, args=(ctx,), label_visibility="collapsed",
                    help="Run one of the evaluation queries: relevance comes from the Reuters TOPICS.")
        m, f = _label(cfg)
        C.md(f'<div class="lm-muted">Maximum {cfg["max_terms"]} terms after preprocessing · {m} / {f} / Top {cfg["k"]}</div>')
    run = S.pop("q_run", None)
    if go and S.q_text.strip():
     t = S.q_test
     run = "__free__" if t == "Free query" else t.split(" / ")[0]
    if run and S.q_text.strip():
     _run(role, ctx, S.q_text.strip(), None if run == "__free__" else run)
    if run and S.q_text.strip():
        _run(role, ctx, S.q_text.strip(), None if run == "__free__" else run)
    res = S.get("res")
    if not res:
        if role == "guest":
            C.md('<div class="lm-info" style="margin-top:12px">Guest mode: no personal history, relevance marking, saving or '
                 'downloads. Sign in or create an account to keep your research.</div>')
        return
    _show(role, ctx, res)


def _show(role, ctx, res):
    prep, sidx, docs = res["prep"], ctx["sidx"], ctx["docs"]
    if prep["error"]:
        st.error(prep["error"])
        return
    bits = [f"Processed query: {' · '.join(prep['terms'])}", f"{len(prep['terms'])} / {ctx['cfg']['max_terms']} terms"]
    if role == "user":
        bits.append("Your relevance marks are recorded in history." if not res["test"] else "Test judgments are automatic and read-only.")
    C.md(f'<div class="lm-info">{" &nbsp;|&nbsp; ".join(bits)}</div>')
    if prep["oov"]:
        st.warning("Ignored (not in the collection vocabulary): " + ", ".join(prep["oov"]))
    if prep["truncated"]:
        st.warning(f"The query was truncated to its first {ctx['cfg']['max_terms']} processed terms.")
    p = res["params"]
    n = len(res["results"])
    C.md(f'<div class="lm-title" style="margin-top:14px">{n} results · {p["model"]} · {p["matching"]} · Top {p["K"]} · {res["ms"]:.0f} ms</div>'
         '<div class="lm-muted">Highest score first; ties use NEWID ascending. Boolean results are unranked (NEWID ascending).</div>')
    if res["test"]:
        hits = sum(r["relevant"] for r in res["results"])
        C.md(f'<div class="lm-ok">Ground truth: {C.esc(res["test"])} ∈ TOPICS. Green = class-relevant. '
             f'P@{p["K"]} = {hits} / {p["K"]} = {hits / max(1, p["K"]):.2f}. Test judgments are automatic and read-only.</div>')
    if not res["results"]:
        st.info("No document matches this query.")
        return
    eid = res.get("entry")
    if role == "user" and eid:
        e = history.entry(S.user, eid)
        c1, c2, c3, _ = st.columns([1, 1.2, 1.2, 2])
        c1.button("Save search", key="s_save", type="primary", disabled=bool(e and e["saved"]), width="stretch",
                  on_click=history.save_search, args=(S.user, eid))
        for col, fmt, mime, data in ((c2, "csv", "text/csv", history.to_csv(e)),
                                     (c3, "json", "application/json", history.to_json(e, S.user))):
            col.download_button(f"Download {fmt.upper()}", data, file_name=history.file_name(e, fmt), mime=mime,
                                key=f"s_dl_{fmt}", width="stretch", on_click=history.log_download,
                                args=(S.user, eid, fmt, history.file_name(e, fmt)))
        if e and e["saved"]:
            C.md('<div class="lm-muted">Saved. Open it from “My searches”.</div>')
    for r in res["results"]:
        d = docs.get(r["newid"], {})
        tops = " · ".join(ctx["cmap"].get(r["newid"], d.get("topics", [])))
        kind = "resrel" if r["relevant"] else "resnorm"
        score = "—" if r["score"] is None else f'{r["score"]:.4f}'
        with st.container(key=f'{kind}-{r["rank"]}'):
            C.md(f'<div class="lm-res-meta"><b>{r["rank"]:02d}</b><span>NEWID {C.esc(r["newid"])}</span>'
                 f'<span>{C.esc(tops)}</span><span>{p["matching"]} {score}</span></div>'
                 f'<div class="lm-res-title">{C.esc(d.get("title", r["newid"]))}</div>'
                 f'<div style="font-size:13.5px">{excerpt_html(d.get("text", ""), sidx.pipeline, prep["terms"]) if d.get("text") else ""}</div>')
            x, y = st.columns([1.4, 4], vertical_alignment="center")
            if role == "user" and eid and not res["test"]:
                key = f'rel_{eid}_{r["newid"]}'
                S.setdefault(key, r["relevant"])
                x.checkbox("Mark as relevant", key=key, on_change=_mark, args=(eid, r["newid"], key, ctx))
            elif r["relevant"]:
                x.markdown('<span class="lm-pos">Relevant · class match</span>', unsafe_allow_html=True)
            with y.expander("View document"):
                st.write(d.get("text", "(text not stored in this package)"))
                st.caption(f'Source: {d.get("file", "")} · classes: {", ".join(d.get("topics", [])) or "none"}')
    if role == "guest":
        C.md('<div class="lm-info">Guest mode: no personal history, relevance marking, saving or downloads. '
             'Sign in or create an account to keep your research.</div>')
    elif role == "user":
        C.md('<div class="lm-note">Saved searches keep the raw query, processed terms, parameters, date, ranks, NEWIDs, '
             'scores and relevance marks. Downloads are available as CSV and JSON.</div>')


# ------------------------------------------------------------------ my searches
def _snapshot_table(e):
    rows = "".join(f'<tr><td>{r["rank"]}</td><td>{C.esc(r["newid"])}</td><td>{"—" if r["score"] is None else format(r["score"], ".4f")}</td>'
                   f'<td>{"Yes" if r["relevant"] else "No"}</td></tr>' for r in e["results"])
    return f'<table class="lm-table"><tr><th>Rank</th><th>NEWID</th><th>Score</th><th>Relevant</th></tr>{rows}</table>'


def _open(eid):
    S.snap = eid


def _delete(eid):
    history.delete_saved(S.user, eid)
    S.pop("snap", None)


def _downloads(e, prefix):
    c1, c2, c3, _ = st.columns([1, 1, 1.4, 2])
    for col, fmt, mime, data in ((c1, "csv", "text/csv", history.to_csv(e)), (c2, "json", "application/json", history.to_json(e, S.user))):
        col.download_button(f"Download {fmt.upper()}", data, file_name=history.file_name(e, fmt), mime=mime, key=f"{prefix}_{fmt}",
                            width="stretch", type="primary" if fmt == "csv" else "secondary", on_click=history.log_download,
                            args=(S.user, e["id"], fmt, history.file_name(e, fmt)))
    return c3


def _saved(role):
    C.header("LUMEN / PHASE 2", "Good questions, kept close.", "Reopen saved results exactly as they were, without recalculating.")
    obj = history.load(S.user)
    saved = sorted((e for e in obj["history"] if e["saved"]), key=lambda e: e["saved_date"], reverse=True)
    f1, f2, f3 = st.columns([2, 1.4, 1.4], vertical_alignment="bottom")
    text = f1.text_input("Filter saved queries", key="sv_filter").strip().lower()
    span = f2.selectbox("Date", ["All time", "Today", "Last 7 days"], key="sv_date")
    f3.markdown(C.chip(f"{len(saved)} saved searches", "blue"), unsafe_allow_html=True)
    now = datetime.now()
    saved = [e for e in saved if text in e["query_raw"].lower() and (
        span == "All time" or (now - datetime.fromisoformat(e["saved_date"])).days < (1 if span == "Today" else 7))]
    if not saved:
        C.md('<div class="lm-muted" style="margin-top:12px">No saved search yet. Run a search and press “Save search”.</div>')
        return
    for e in saved:
        p = e["params"]
        with st.container(key=f"card-sv-{e['id']}"):
            a, b, c, d = st.columns([3, 3, 1.6, 2.4], vertical_alignment="center")
            a.markdown(f"**{e['query_raw']}**  \n<span class='lm-muted'>{_fmt(e['saved_date'])}</span>", unsafe_allow_html=True)
            b.markdown(f"{p['model']} / {p['matching']} / K={p['K']}")
            c.markdown(f"{len(e['results'])} · {sum(r['relevant'] for r in e['results'])} marked")
            d.button("Open snapshot", key=f"op_{e['id']}", on_click=_open, args=(e["id"],), type="tertiary")
            d.button("Delete", key=f"del_{e['id']}", on_click=_delete, args=(e["id"],), type="tertiary")
    cur = next((e for e in saved if e["id"] == S.get("snap")), None)
    if cur:
        p = cur["params"]
        with st.container(key="card-snap"):
            C.md(f'<div class="lm-h2">{C.esc(cur["query_raw"])}</div>'
                 f'<div style="color:var(--blue);font-size:12px">Saved snapshot · {_fmt(cur["saved_date"])} · No recalculation</div>'
                 f'<div class="lm-muted" style="margin:8px 0">Raw query: {C.esc(cur["query_raw"])}<br>'
                 f'Processed terms: {" · ".join(cur["query_terms"])}<br>Parameters: {p["model"]} · {p["matching"]} · K={p["K"]} · Index {p.get("index", "")}</div>')
            C.md(_snapshot_table(cur))
            c3 = _downloads(cur, "sn")
            c3.button("Delete saved snapshot", key="sn_del", on_click=_delete, args=(cur["id"],))
            C.md('<div class="lm-muted">Downloads retain query metadata, rank, NEWID, score and relevance. Every download is recorded in your history.</div>')


# ------------------------------------------------------------------ history
def _history(role):
    C.header("LUMEN / PHASE 2", "Every step, in focus.", "Queries, relevance judgments, saves, and downloads in one persistent timeline.")
    obj = history.load(S.user)
    ev = history.timeline(obj)
    a, b, c = st.columns(3)
    kind = a.selectbox("Event type", sorted({"All events", *(t for _, t, _ in ev)}, key=lambda x: (x != "All events", x)), key="h_kind")
    span = b.selectbox("Date", ["All time", "Today", "Last 7 days"], key="h_date")
    text = c.text_input("Search your history", key="h_text").strip().lower()
    now = datetime.now()
    ev = [x for x in ev if (kind == "All events" or x[1] == kind) and text in (x[1] + x[2]).lower() and (
        span == "All time" or (now - datetime.fromisoformat(x[0])).days < (1 if span == "Today" else 7))]
    with st.container(key="card-timeline"):
        if not ev:
            C.md('<div class="lm-muted">No event yet.</div>')
        day = None
        for ts, typ, detail in ev:
            d = datetime.fromisoformat(ts)
            if d.date() != day:
                day = d.date()
                C.md(f'<div class="lm-day">{"Today · " if day == now.date() else ""}{d.strftime("%d %B %Y")}</div>')
            C.md(f'<div class="lm-tl"><div class="t">{d.strftime("%H:%M")}</div><div><b>{C.esc(typ)}</b><span>{C.esc(detail)}</span></div></div>')
    with st.container(key="card-record"):
        C.md('<div class="lm-title">A complete record, scoped to your account.</div><div class="lm-muted">Each query stores its timestamp, '
             'raw and processed query, model / matching / K, ranked results and relevance, saved status and download events.</div>')
        if obj["history"]:
            labels = {e["id"]: f"{e['query_raw']} · {_fmt(e['date'])}" for e in reversed(obj["history"])}
            sel = st.selectbox("Open a query record", list(labels), format_func=labels.get, key="h_rec")
            e = next(x for x in obj["history"] if x["id"] == sel)
            C.md(f'<div class="lm-muted">Processed: {" · ".join(e["query_terms"])} · {e["params"]["model"]} / {e["params"]["matching"]} / '
                 f'K={e["params"]["K"]} · saved: {"yes" if e["saved"] else "no"} · downloads: {len(e["downloads"])}</div>')
            C.md(_snapshot_table(e))


# ------------------------------------------------------------------ profile
def _profile(role):
    C.header("LUMEN / PHASE 2", "A portrait of your research.", "Your history builds this profile. It does not personalize results in Phase 2.")
    ctx = _ctx()
    obj = history.refresh_profile(S.user, ctx["cmap"] if ctx else {})
    pr, hs = obj["profile"], obj["history"]
    n_dl = sum(len(e["downloads"]) for e in hs)
    with st.container(key="card-prof"):
        C.md(f'<div class="lm-h2">{C.esc(S.user)}</div><div>Your private research profile · {len(hs)} queries · '
             f'{sum(e["saved"] for e in hs)} saved searches · {n_dl} downloads</div>'
             '<div class="lm-muted">Built from your own query history and relevance judgments. No reranking or query expansion is applied in Phase 2.</div>')
    a, b = st.columns(2, gap="medium")
    with a, st.container(key="card-terms"):
        C.md('<div class="lm-title">Terms you return to</div>')
        tw = list(pr["term_weights"].items())[:8]
        mx = max((v for _, v in tw), default=1)
        C.md("".join(f'<div style="display:flex;gap:12px;align-items:center;font-size:13px"><span style="width:90px">{C.esc(t)} {v:.1f}</span>'
                     f'<div class="lm-bar" style="flex:1"><div class="a" style="width:{v / mx * 100:.0f}%"></div></div></div>' for t, v in tw)
             or '<div class="lm-muted">No query yet.</div>')
    with b, st.container(key="card-class"):
        C.md('<div class="lm-title">Class interests</div>')
        C.md("".join(f'<div style="font-family:Newsreader,serif;font-size:24px">{C.esc(c)} &nbsp; {v:.2f}</div>' for c, v in pr["class_interest"].items())
             or '<div class="lm-muted">Mark documents as relevant to build class interests.</div>')
        C.md('<div class="lm-muted">Normalized profile weights. The saved profile is displayed, not used to change Phase 2 rankings.</div>')
    with st.container(key="card-reldocs"):
        C.md('<div class="lm-title">Documents you marked relevant</div>')
        src = {}
        for e in hs:
            for r in e["results"]:
                if r["relevant"] and not e.get("test_class"):
                    src.setdefault(r["newid"], e["query_raw"])
        docs = ctx["docs"] if ctx else {}
        rows = "".join(f'<tr><td>{C.esc(n)}</td><td>{C.esc(docs.get(n, {}).get("title", ""))}</td><td>{C.esc(q)}</td></tr>' for n, q in src.items())
        C.md(f'<table class="lm-table"><tr><th>NEWID</th><th>Title</th><th>Source query</th></tr>{rows}</table>' if rows
             else '<div class="lm-muted">Nothing marked yet.</div>')
    st.button("View full research history", type="primary", on_click=_goto, args=("History",), key="p_hist")
