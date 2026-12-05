"""Save indexes: choose artifacts, format, and download a ZIP package."""
import streamlit as st

from core.indexer import MODELS, MODEL_INFO, REPS
from core.storage import EXT, FORMATS, MODEL_DIR, REP_FILE, package_root
from ui import components as C
from ui.state import S, get_package, goto

DESC = {"Binary": "Binary: compact local format.", "Text": "Text: human-readable values and labels.",
        "JSON": "JSON: readable structured data."}


def _sync_from_children():
    for m in MODELS:
        for r in REPS:
            S.save_sel[(m, r)] = S[f"sv_{m}_{r}"]
    for m in MODELS:
        S[f"svh_{m}"] = all(S.save_sel[(m, r)] for r in REPS)
    S["svall"] = all(S.save_sel.values())


def _toggle_model(m):
    v = S[f"svh_{m}"]
    for r in REPS:
        S[f"sv_{m}_{r}"] = v
    _sync_from_children()


def _toggle_all():
    v = S["svall"]
    for m in MODELS:
        S[f"svh_{m}"] = v
        for r in REPS:
            S[f"sv_{m}_{r}"] = v
    _sync_from_children()


def _seed():
    for m in MODELS:
        for r in REPS:
            S.setdefault(f"sv_{m}_{r}", S.save_sel[(m, r)])
        S.setdefault(f"svh_{m}", all(S.save_sel[(m, r)] for r in REPS))
    S.setdefault("svall", all(S.save_sel.values()))


def render():
    C.topbar("Save indexes")
    ix = S.index
    C.header("DYNAMIC INDEXING / REUTERS-21578", "Keep the work. Reuse the insight.",
             "Save local index files with the vocabulary and pipeline that make them reproducible.")
    if ix is None:
        C.need_index(goto)
        return
    _seed()
    left, right = st.columns([1, 1.45], gap="large")
    with left, st.container(key="card-choose"):
        C.md('<div class="lm-title" style="font-size:21px">Choose generated artifacts</div>')
        n_sel = sum(S.save_sel.values())
        st.checkbox(f"All artifacts · {n_sel} selected", key="svall", on_change=_toggle_all)
        C.md('<div class="lm-muted" style="font-size:11px">Uncheck any representation to download a subset. Companion metadata stays included.</div>')
        for m in MODELS:
            k = sum(S.save_sel[(m, r)] for r in REPS)
            st.checkbox(f"{MODEL_INFO[m]['label']} · {k} of 3", key=f"svh_{m}", on_change=_toggle_model, args=(m,))
            for r, label in zip(REPS, ("Document–Term", "Term–Document", "Inverted posting list")):
                c0, c1 = st.columns([0.12, 1])
                c1.checkbox(label, key=f"sv_{m}_{r}", on_change=_sync_from_children)
        C.md('<div class="lm-info">Document–Term: documents × words. Term–Document: words × documents.</div>')

    with right:
        with st.container(key="card-format"):
            C.md('<div class="lm-title" style="font-size:21px">Format &amp; destination</div>')
            with st.container(key="seg-format"):
                fmt = st.radio("Format", FORMATS, index=FORMATS.index(S.save_fmt), horizontal=True,
                               key="w_save_fmt", label_visibility="collapsed")
            S.save_fmt = fmt
            C.md(f'<div class="lm-muted" style="font-size:11px">{DESC[fmt]}</div>')
            default_name = f"{package_root(ix, fmt)}.zip"
            if "pkg_name" not in S or S.get("_pkg_default") != default_name and S.get("pkg_name") == S.get("_pkg_default"):
                S["pkg_name"] = default_name
            S["_pkg_default"] = default_name
            name = st.text_input("Package name", key="pkg_name")
            st.selectbox("Destination", ["Browser download · choose location on download"], key="dest")
            C.md('<div class="lm-muted" style="font-size:11px">The browser controls the destination. Lumen does not write to an arbitrary local path.</div>')
            S.save_meta = st.checkbox("Include vocabulary, document mapping & pipeline config", value=S.save_meta, key="w_save_meta")
            C.md('<div class="lm-muted" style="font-size:11px">Required companions remain checked for consistent Phase 2 query preprocessing.</div>')

        sel = [k for k, v in S.save_sel.items() if v]
        if sel:
            with st.spinner("Preparing the package…"):
                zbytes, entries, art, metab = get_package(ix, sel, fmt, S.save_meta)
            root = package_root(ix, fmt)
            lines = [f"{root}/"]
            for m in MODELS:
                ext = EXT[fmt]
                files = [f"{REP_FILE[r]}.{ext}" for r in REPS if (m, r) in sel]
                if files:
                    lines.append(f"{MODEL_DIR[m]}/".ljust(10) + " · ".join(files))
            if S.save_meta:
                lines.append("metadata/".ljust(10) + "vocabulary.json · documents.json · pipeline.json")
            lines.append("manifest.json  / run, format, axes, idf convention")
            with st.container(key="card-manifest"):
                C.md('<div class="lm-kicker">Preview / package built in memory</div><div class="lm-title" style="font-size:22px">Package manifest</div>')
                C.md(C.chip(f"{len(sel)} artifacts · {art / 1048576:.2f} MB", "blue") + C.chip(f"Metadata · {metab / 1048576:.2f} MB"))
                C.md('<div class="lm-tree">' + C.esc("\n".join(lines)) + "</div>")
                C.md(f'<div class="lm-muted" style="font-size:11px">Serialized size {(art + metab) / 1048576:.2f} MB, ZIP {len(zbytes) / 1048576:.2f} MB. RAM footprint is {sum(ix.ram.values()) / 1048576:.2f} MB; it is not the download size.</div>')
        else:
            zbytes, art, metab = b"", 0, 0
            C.md('<div class="lm-note">Select at least one artifact to build a package.</div>')
        C.md('<div class="lm-note">Ready for Phase 2: load a saved model and reuse the exact vocabulary mapping and ordered preprocessing configuration. No rebuilding required.</div>')
        b1, b2 = st.columns([1, 1.3])
        b1.button("Back to results", key="back_results", on_click=goto, args=("results",))
        fname = name if name.endswith(".zip") else name + ".zip"
        with b2:
            st.download_button(f"Download {len(sel)} artifacts  ⤓", data=zbytes, file_name=fname, mime="application/zip",
                               type="primary", disabled=not sel, key="dl_pkg")
        C.md('<div class="lm-muted" style="font-size:11px">A ZIP package is prepared for local download.</div>')
    C.footer()
