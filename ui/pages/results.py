"""Results & memory: post-indexing metrics (vocabulary, documents, RAM)."""
import streamlit as st

from core.indexer import MODELS, MODEL_INFO, REPS
from core.memory import to_mb
from ui import components as C
from ui.state import S, get_package, goto


def _duration(sec):
    return f"{sec:.0f} s" if sec < 90 else f"{int(sec // 60)} min {int(sec % 60)} s"


def render():
    C.topbar("Results & memory")
    ix, meta = S.index, S.meta
    C.header("DYNAMIC INDEXING / REUTERS-21578", "A corpus, illuminated.",
             f"Completed run {ix.run_id} · Measurements taken on this machine." if ix else "Run the generation to see the measurements.")
    if ix is None:
        C.need_index(goto)
        return
    t1, t2, t3 = st.columns([3, 1, 1.1], vertical_alignment="center")
    t1.markdown(C.chip("Completed", "green") + C.chip("12 / 12 artifacts", "yellow"), unsafe_allow_html=True)
    t2.button("Explore indexes  ▦", key="to_explorer", on_click=goto, args=("explorer",))
    t3.button("Save indexes  ⤓", key="to_save", type="primary", on_click=goto, args=("save",))

    ram = {k: to_mb(v) for k, v in ix.ram.items()}
    total = sum(ram.values())
    cards = [("Indexed documents", f"{ix.n_docs:,}", f"{meta['selected']:,} selected · {meta['rejected']} rejected"),
             ("Vocabulary dimension", f"{len(ix.vocab):,}", "Unique terms after NLP"),
             ("Total RAM footprint", f"{total:.2f} MB", "All 12 representations"),
             ("Generation duration", _duration(ix.duration), "Measured wall-clock time")]
    for col, (label, val, sub) in zip(st.columns(4, gap="medium"), cards):
        with col, st.container(key=f"card-metric-{label[:4]}"):
            C.md(f'<div class="lm-metric-l">{label}</div><div class="lm-big">{val}</div><div class="lm-metric-s">{sub}</div>')

    with st.container(key="card-memtable"):
        C.md('<div class="lm-kicker">RAM footprint / MB</div><div class="lm-title" style="font-size:22px">Memory by model &amp; representation</div>'
             '<div class="lm-muted">Every cell represents one generated artifact. All four models are built in the same run.</div>')
        rows = ""
        for m in MODELS:
            vals = [ram[(m, r)] for r in REPS]
            rows += (f'<tr><td class="w">{MODEL_INFO[m]["label"]}</td>' + "".join(f"<td>{v:.2f}</td>" for v in vals)
                     + f"<td><b>{sum(vals):.2f}</b></td></tr>")
        sums = [sum(ram[(m, r)] for m in MODELS) for r in REPS]
        rows += '<tr class="total"><td>All models</td>' + "".join(f"<td>{v:.2f}</td>" for v in sums) + f"<td>{total:.2f} MB</td></tr>"
        C.md(f"""<table class="lm-table"><tr><th>Model</th><th>Document–Term</th><th>Term–Document</th><th>Inverted list</th><th>Total RAM</th></tr>{rows}</table>
        <div class="lm-muted" style="font-size:11px;margin-top:10px">Document–Term: rows = documents, columns = words. Term–Document: rows = words, columns = documents.</div>""")

    a, b = st.columns(2, gap="medium")
    with a, st.container(key="card-where"):
        C.md('<div class="lm-title" style="font-size:22px">Where memory goes</div><div class="lm-muted">Combined matrix RAM vs. inverted-list RAM · MB</div>')
        mx = max(ram[(m, "dt")] + ram[(m, "td")] + ram[(m, "inv")] for m in MODELS) or 1
        html = ""
        for m in MODELS:
            mat, inv = ram[(m, "dt")] + ram[(m, "td")], ram[(m, "inv")]
            html += (f'<div style="display:flex;justify-content:space-between;font-size:12px;margin-top:12px"><b>{MODEL_INFO[m]["label"]}</b>'
                     f'<span class="lm-muted">{mat:.2f} + {inv:.2f} = {mat + inv:.2f}</span></div>'
                     f'<div class="lm-bar"><div class="a" style="width:{mat / mx * 100:.1f}%"></div><div class="b" style="width:{inv / mx * 100:.1f}%"></div></div>')
        C.md(html + '<div class="lm-muted" style="font-size:11px"><span style="color:#2350D5">■</span> Blue: both matrices. <span style="color:#5BAAB5">■</span> Teal: inverted list.</div>')
    with b, st.container(key="card-record"):
        cells = len(ix.vocab) * ix.n_docs
        if cells <= 3_000_000:
            with st.spinner("Estimating the JSON package…"):
                _, _, art, metab = get_package(ix, [(m, r) for m in MODELS for r in REPS], "JSON", True)
            estimate = f"JSON package estimate: {(art + metab) / 1048576:.2f} MB including companion metadata."
        else:
            estimate = "The exact package size is computed on the Save indexes page."
        steps = " → ".join(meta["steps"]) or "none"
        n_en = len(meta["steps"])
        C.md(f"""<div class="lm-title" style="font-size:22px">Run record</div>
        <div style="font-size:13px;margin:8px 0">{ix.run_id} · {meta['date']}</div>
        <div class="lm-muted">{meta['files']} files · {meta['detected']:,} detected → {meta['selected']:,} selected → {meta['indexed']:,} indexed<br>
        {meta['outside']:,} outside selection · {meta['rejected']} rejected</div>
        <hr style="border:none;border-top:1px solid #E6E7E4;margin:12px 0">
        <div class="lm-muted" style="color:#1C2733">Pipeline v1 · {'All 5 operations enabled' if n_en == 5 else f'{n_en} of 5 operations enabled'}<br>{C.esc(steps)}</div>
        <div class="lm-note" style="margin-top:12px">RAM is the in-memory footprint, not download size. {estimate}</div>""")
    C.footer()
