"""Generation: runs the real indexing with live progress and an activity log."""
import time
from datetime import datetime

import streamlit as st

from core.indexer import IndexTooLarge, build_index
from core.nlp import STEP_LABELS, Pipeline
from ui import components as C
from ui.state import S, get_corpus, goto

STAGES = [("pre", "Preprocessing"), ("bow", "BoW · Binary presence"), ("f", "F · Raw counts"),
          ("tf", "TF · Normalized frequency"), ("tfidf", "TF-IDF · Weighted frequency")]
TITLES = {"pre": "Preprocessing documents", "bow": "Building BoW representations", "f": "Building F representations",
          "tf": "Building TF representations", "tfidf": "Building TF-IDF representations"}


def _mmss(sec):
    return f"{int(sec // 60):02d}:{int(sec % 60):02d}"


def _new_state(n_docs):
    return {"stages": {k: {"status": "queued", "done": 0, "total": n_docs, "reps": 0} for k, _ in STAGES},
            "current": "pre", "log": [], "t0": time.time(), "n": n_docs}


def _apply(gs, ev):
    st_ = gs["stages"][ev["stage"]]
    st_["status"] = ev["status"]
    st_["done"], st_["total"] = ev.get("done", st_["done"]), ev.get("total", st_["total"])
    if "reps" in ev:
        st_["reps"] = ev["reps"]
    if ev["status"] == "running":
        gs["current"] = ev["stage"]
    if ev.get("log"):
        gs["log"].append((time.time() - gs["t0"], ev["log"]))


def _pct(gs):
    p = 0.0
    for i, (k, _) in enumerate(STAGES):
        s = gs["stages"][k]
        w = 20.0
        if s["status"] == "done":
            p += w
        elif s["status"] == "running":
            frac = s["done"] / max(1, s["total"])
            p += w * ((s["reps"] + frac) / 3 if k != "pre" else frac)
    return min(100.0, p)


def _card_html(gs, final=False):
    pct = 100 if final else _pct(gs)
    cur = gs["current"]
    s = gs["stages"][cur]
    built = sum(gs["stages"][k]["reps"] if gs["stages"][k]["status"] != "done" else 3 for k, _ in STAGES if k != "pre")
    elapsed = _mmss(time.time() - gs["t0"]) if not final else _mmss(gs.get("elapsed", 0))
    status = "Completed" if final else "Processing"
    title = "Index generation complete" if final else TITLES[cur]
    rows = []
    for k, name in STAGES:
        t = gs["stages"][k]
        unit = f'{t["done"]} / {t["total"]} documents' if k == "pre" else f'{t["reps"] if t["status"] != "done" else 3} / 3 representations'
        if t["status"] == "done":
            ic, chip, word = "✓", C.chip("Done", "green"), "complete"
        elif t["status"] == "running":
            ic, chip, word = '<span class="lm-spin"></span>', C.chip("Running", "blue"), "running"
        else:
            ic, chip, word = "◷", C.chip("Queued"), "queued"
        ic_style = "color:#9AA3AE" if t["status"] == "queued" else ""
        rows.append(f'<div class="lm-stage"><span class="ic" style="{ic_style}">{ic}</span>'
                    f'<div class="tx">{name}<small>{unit} · {word}</small></div>{chip}</div>')
    return C.h(f"""<div>{C.chip(status, 'blue')}<span class="lm-muted">{gs['run_id']} · {gs['date']}</span></div>
    <div style="display:flex;justify-content:space-between;align-items:flex-end;margin-top:6px">
      <div><div class="lm-title" style="font-size:24px;margin:0">{title}</div>
      <div class="lm-muted">{s['done']} of {s['total']} documents in the current stage</div></div>
      <div class="lm-big" style="color:#2350D5;font-size:46px">{pct:.0f}%</div></div>
    <div class="lm-prog"><div style="width:{pct:.1f}%"></div></div>
    <div style="display:flex;justify-content:space-between" class="lm-muted"><span>Elapsed {elapsed}</span><span>{built} / 12 artifacts built</span></div>
    <div style="margin-top:10px">{''.join(rows)}</div>""")


def _log_html(gs):
    lines = gs["log"][-7:]
    body = "<br>".join(f"{_mmss(t)}&nbsp;&nbsp;{C.esc(m)}" for t, m in lines) or "Waiting for the first event…"
    return C.h(f'<div class="lm-title" style="font-size:21px">Activity log</div><div class="lm-log">{body}</div>'
               '<div class="lm-muted" style="font-size:11px;margin-top:8px">Log of the real indexing process.</div>')


def _cancel():
    S.gen_run = False
    S.cancelled = True
    S.page = "pipeline"


def _finish_ok(ix, corpus):
    cfg = S.cfg
    enabled = [STEP_LABELS[k] for k in cfg["order"] if cfg["enabled"].get(k)]
    S.meta = {"run_id": ix.run_id, "date": ix.created.strftime("%d %b %Y, %H:%M"), "files": len(corpus.files),
              "detected": corpus.detected, "selected": corpus.selected, "indexed": ix.n_docs,
              "outside": corpus.outside, "rejected": corpus.rejected, "steps": enabled}
    S.index = ix
    S.pop("_pkg_sig", None)
    S.page = "explorer"


def render():
    corpus = get_corpus()
    docs = corpus.docs if corpus else []
    C.topbar("Generation")
    C.header("DYNAMIC INDEXING / REUTERS-21578", "From source to structure.",
             "03 / Real indexing of your documents: progress is measured, not simulated.")
    if not docs:
        C.need_corpus(corpus, goto)
        return
    cfg = S.cfg
    enabled = [STEP_LABELS[k] for k in cfg["order"] if cfg["enabled"].get(k)]
    run_id = f"LUM-{S.run_no + 1:03d}"
    left, right = st.columns([1.75, 1], gap="large")

    with right:
        with st.container(key="card-preflight"):
            chain = " → ".join(f"{i + 1} {n}" for i, n in enumerate(enabled)) or "none"
            C.md(f"""<div class="lm-kicker">Accepted configuration</div>
            <div class="lm-title" style="font-size:22px">Preflight summary</div>
            <div style="font-size:13px">{len(corpus.files)} local files · {corpus.readable:,} selected documents</div>
            <div class="lm-muted">Validation passed · {corpus.rejected} selected records rejected</div>
            <hr style="border:none;border-top:1px solid #E6E7E4;margin:12px 0">
            <div class="lm-kicker" style="text-transform:none;font-size:11px;color:#2B3644;font-weight:600">Enabled operations, in order</div>
            <div class="lm-muted">{C.esc(chain)}</div>
            <div class="lm-kicker" style="text-transform:none;font-size:11px;color:#2B3644;font-weight:600;margin-top:12px">Always generated</div>
            <div class="lm-muted">BoW, F, TF, TF-IDF. Each includes Document–Term, Term–Document, and inverted posting list.</div>
            <div style="margin-top:10px">{C.chip('4 models × 3 = 12 artifacts')}</div>""")
        C.md('<div class="lm-note">RAM measurements are shown after generation completes. Serialized disk sizes are calculated separately when saving.</div>')
        st.button("Cancel generation", key="cancel_gen", on_click=_cancel, disabled=not S.gen_run)
        C.md('<div class="lm-muted" style="font-size:11px">Cancel discards partial artifacts, not your source selection or pipeline settings.</div>')

    with left:
        main_ph = st.empty()
        log_ph = st.empty()

    gs = _new_state(len(docs))
    gs["run_id"], gs["date"] = run_id, datetime.now().strftime("%d %b %Y")

    if S.gen_run:
        S.gen_run = False                      # a rerun caused by "Cancel" must not restart the job
        last = [0.0]

        def cb(**ev):
            _apply(gs, ev)
            now = time.time()
            if ev["status"] == "done" or now - last[0] > 0.12:
                last[0] = now
                main_ph.markdown(f'<div class="lm-cardbox">{_card_html(gs)}</div>', unsafe_allow_html=True)
                log_ph.markdown(f'<div class="lm-cardbox">{_log_html(gs)}</div>', unsafe_allow_html=True)

        try:
            ix = build_index(docs, Pipeline(cfg), cb, run_id=run_id)
        except (IndexTooLarge, ValueError) as exc:
            st.error(str(exc))
            C.footer()
            return
        S.run_no += 1
        gs["elapsed"] = ix.duration
        _finish_ok(ix, corpus)
        st.rerun()
        return

    # idle view (no job running)
    with main_ph.container(key="card-gen-idle"):
        if S.index is not None and S.meta:
            for k, _ in STAGES:
                gs["stages"][k].update(status="done", done=len(docs), reps=3)
            gs["current"], gs["elapsed"] = "tfidf", S.index.duration
            gs["run_id"], gs["date"] = S.meta["run_id"], S.meta["date"]
            C.md(_card_html(gs, final=True))
        else:
            C.md(f"""<div>{C.chip('Ready')}<span class="lm-muted">{run_id}</span></div>
            <div class="lm-title" style="font-size:24px;margin:6px 0 4px">Nothing is running yet</div>
            <div class="lm-muted">Start from the NLP pipeline page, or launch the generation now with the current settings.</div>""")
            st.button("Generate indexes  →", type="primary", key="gen_here", on_click=lambda: S.update(gen_run=True))
    if S.pop("cancelled", False):
        st.toast("Generation cancelled. Your source selection and pipeline settings are kept.")
    C.footer()
