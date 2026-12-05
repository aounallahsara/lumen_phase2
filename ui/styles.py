"""Global CSS: Lumen design tokens (serif headings, yellow/blue accents, white cards)."""
import streamlit as st

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400;6..72,500&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap');
:root{
  --bg:#F9F9F7; --ink:#1C2733; --muted:#6B7684; --line:#E6E7E4; --blue:#2350D5; --blue-soft:#EAF0FF;
  --yellow:#FEF6D3; --yellow-line:#F2E7A6; --green:#1F7A3D; --green-soft:#E3F4E8; --teal:#5BAAB5;
}
html, body, .stApp, .stApp p, .stApp label, .stApp li, .stApp td, .stApp th, .stApp input, .stApp textarea,
.stApp button, .stApp [data-baseweb] { font-family:'Inter', system-ui, sans-serif; }
/* never override the icon font (otherwise icons show as words like "upload") */
[data-testid="stIconMaterial"], .material-symbols-rounded, [class*="material-symbols"] {
  font-family:"Material Symbols Rounded", "Material Symbols Outlined" !important; }
.stApp { background:var(--bg); color:var(--ink); }
header[data-testid="stHeader"] { background:transparent !important; }
[data-testid="stDecoration"], [data-testid="stAppDeployButton"], [data-testid="stMainMenu"], [data-testid="stToolbarActions"], footer { display:none !important; }
.block-container { max-width:1240px; padding:1.4rem 2.6rem 3rem !important; }
[data-testid="stVerticalBlock"] { gap:.8rem; }
.serif, .lm-h1, .lm-h2, .lm-big { font-family:'Newsreader', Georgia, serif !important; font-weight:400; }

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] { background:#fff; border-right:1px solid #EDEDEA; }
[data-testid="stSidebar"][aria-expanded="true"] { width:250px !important; min-width:250px !important; }
[data-testid="stSidebar"] [data-testid="stSidebarContent"] { padding:1rem .9rem; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap:.15rem; }
.lm-logo { display:flex; align-items:center; gap:8px; font-family:'Newsreader',Georgia,serif; font-size:30px; color:var(--ink); margin:2px 0 18px; }
.lm-side-label { font-size:10px; letter-spacing:.09em; color:var(--muted); text-transform:uppercase; margin:16px 0 12px; font-weight:500; }
.lm-side-ws { font-weight:600; font-size:13px; margin-bottom:6px; }
.lm-side-foot { font-size:11px; color:var(--muted); line-height:1.7; border-top:1px solid #EDEDEA; padding-top:14px; margin-top:22px; }
[data-testid="stSidebar"] button { justify-content:flex-start !important; text-align:left; border:none !important; box-shadow:none !important; background:transparent !important;
  color:#3E4A58 !important; font-size:12.5px !important; font-weight:500 !important; padding:.45rem .7rem !important; min-height:0 !important; border-radius:8px !important; width:100%; }
[data-testid="stSidebar"] button > div, [data-testid="stSidebar"] button [data-testid="stMarkdownContainer"] { justify-content:flex-start !important; text-align:left !important; width:100%; }
[data-testid="stSidebar"] button:hover { background:#F4F5F3 !important; }
[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] { background:var(--blue-soft) !important; color:var(--blue) !important; font-weight:600 !important; }
[data-testid="stSidebar"] button[data-testid="stBaseButton-tertiary"] { color:#6B7684 !important; font-size:12px !important; padding:.3rem .7rem !important; }

/* ---------- page header ---------- */
.lm-topbar { display:flex; justify-content:space-between; align-items:center; padding-bottom:14px; border-bottom:1px solid var(--line); margin-bottom:22px;
  font-size:10.5px; letter-spacing:.06em; color:var(--muted); text-transform:uppercase; }
.lm-topbar .cur { text-transform:none; letter-spacing:0; }
.lm-badge { background:#ECEDEA; color:#3E4A58; border-radius:5px; padding:4px 9px; font-size:10.5px; text-transform:none; letter-spacing:0; }
.lm-eyebrow { display:flex; align-items:center; gap:8px; font-size:9.5px; letter-spacing:.08em; color:#4B5665; text-transform:uppercase; margin-bottom:4px; }
.lm-eyebrow:before { content:""; width:28px; height:4px; background:#F6E27A; display:inline-block; border-radius:2px; }
.lm-h1 { font-size:46px; line-height:1.08; letter-spacing:-.012em; margin:0 0 8px; color:var(--ink); }
.lm-sub { color:var(--muted); font-size:13px; margin-bottom:18px; }
.lm-h2 { font-size:30px; line-height:1.15; margin:4px 0 10px; }
.lm-h3 { font-size:18px; font-weight:600; margin:0 0 4px; }
.lm-kicker { font-size:9.5px; letter-spacing:.08em; text-transform:uppercase; color:#4B5665; font-weight:500; margin-bottom:6px; }
.lm-muted { color:var(--muted); font-size:12px; line-height:1.55; }
.lm-title { font-size:19px; font-weight:600; margin:2px 0 6px; }
.lm-section { font-size:20px; font-weight:600; margin:20px 0 4px; }
.lm-foot { display:flex; justify-content:space-between; font-size:10.5px; color:var(--muted); border-top:1px solid var(--line); padding-top:14px; margin-top:34px; }

/* ---------- cards ---------- */
div[class*="st-key-card-"] { background:#fff; border:1px solid var(--line); border-radius:10px; padding:22px 24px; }
.lm-cardbox { background:#fff; border:1px solid var(--line); border-radius:10px; padding:22px 24px; margin-bottom:.8rem; }
div[class*="st-key-ytint-"] { background:var(--yellow); border-radius:12px; padding:28px 32px; }
div[class*="st-key-ynote-"] { background:#FFF7D6; border:1px solid var(--yellow-line); border-radius:10px; padding:18px 22px; }
div[class*="st-key-drop-"] { background:var(--blue-soft); border:1.5px dashed #86A3EE; border-radius:12px; padding:30px 24px; align-items:center; text-align:center; }
div[class*="st-key-steprow-"] { background:#fff; border:1px solid var(--line); border-radius:8px; padding:6px 10px; }
div[class*="st-key-steprowsel-"] { background:#fff; border:1.5px solid var(--blue); border-radius:8px; padding:6px 10px; box-shadow:0 0 0 3px rgba(35,80,213,.08); }
div[class*="st-key-seg-"] { background:#ECEDEA; border-radius:8px; padding:4px; }

/* ---------- buttons ---------- */
button[data-testid="stBaseButton-primary"], [data-testid="stDownloadButton"] button { background:var(--blue) !important; color:#fff !important; border:1px solid var(--blue) !important;
  border-radius:6px !important; font-weight:600 !important; font-size:13px !important; padding:.5rem 1.1rem !important; }
button[data-testid="stBaseButton-primary"]:hover, [data-testid="stDownloadButton"] button:hover { background:#1B41B0 !important; }
button[data-testid="stBaseButton-primary"]:disabled { opacity:.45; }
button[data-testid="stBaseButton-secondary"] { background:#fff !important; color:var(--ink) !important; border:1px solid #D9DCE0 !important; border-radius:6px !important;
  font-weight:600 !important; font-size:13px !important; padding:.5rem 1.1rem !important; }
button[data-testid="stBaseButton-tertiary"] { color:var(--blue) !important; font-size:12px !important; font-weight:500 !important; padding:.1rem .2rem !important; min-height:0 !important; }
div[class*="st-key-grey-"] button[data-testid="stBaseButton-tertiary"] { color:var(--muted) !important; }

/* ---------- inputs ---------- */
[data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"], .stNumberInput input, textarea { background:#fff !important; border-radius:6px !important; border-color:#DADDE1 !important; font-size:13px !important; }
textarea { font-family:'JetBrains Mono', monospace !important; font-size:12px !important; line-height:1.7 !important; }
[data-testid="stWidgetLabel"] p, label p { font-size:12px !important; font-weight:600 !important; color:#2B3644; }
[data-testid="stCheckbox"] label p { font-weight:500 !important; font-size:13px !important; }

/* ---------- uploader ---------- */
div[class*="st-key-drop-"] [data-testid="stFileUploaderDropzone"] { background:transparent; border:none; justify-content:center; padding:0; }
div[class*="st-key-drop-"] [data-testid="stFileUploaderDropzoneInstructions"] { display:none; }
div[class*="st-key-drop-"] [data-testid="stFileUploaderDropzone"] button { font-size:0 !important; background:var(--blue) !important; border:none !important; border-radius:6px; padding:.55rem 1.2rem; }
div[class*="st-key-drop-"] [data-testid="stFileUploaderDropzone"] button > * { display:none !important; }
div[class*="st-key-drop-"] [data-testid="stFileUploaderDropzone"] button::after { content:"Choose local files"; font-size:13px; color:#fff; font-weight:600; }
div[class*="st-key-drop-"] [data-testid="stFileUploaderFile"], div[class*="st-key-drop-"] [data-testid="stFileUploaderPagination"] { display:none; }

/* ---------- html building blocks ---------- */
.chip { display:inline-block; border-radius:5px; padding:3px 9px; font-size:10.5px; font-weight:600; margin-right:6px; }
.chip-grey { background:#ECEDEA; color:#3E4A58; } .chip-blue { background:var(--blue-soft); color:var(--blue); }
.chip-yellow { background:#FFF2B8; color:#6A5600; } .chip-green { background:var(--green-soft); color:var(--green); }
.lm-note { background:#FFF7D6; border:1px solid var(--yellow-line); border-radius:8px; padding:12px 14px; font-size:12px; color:#4B4318; line-height:1.55; }
.lm-info { background:var(--blue-soft); border-radius:8px; padding:11px 14px; font-size:12px; color:#2A3A5E; }
.lm-ok { background:var(--green-soft); border-radius:8px; padding:11px 14px; font-size:12px; color:#1D5F34; }
div.code { background:#EFEFEC; border-radius:8px; padding:14px 16px; font-family:'JetBrains Mono',monospace; font-size:12px; line-height:1.7; white-space:pre-wrap; word-break:break-word; margin:8px 0; color:#1C2733; display:block; }
div.tokens { background:var(--blue-soft); color:#1E3FA0; }
.lm-check { display:flex; gap:10px; align-items:center; font-size:12.5px; padding:5px 0; }
.lm-check i { width:16px; height:16px; border-radius:50%; background:var(--green); color:#fff; font-size:10px; display:inline-flex; align-items:center; justify-content:center; font-style:normal; flex:none; }
.lm-step-n { font-family:'Newsreader',Georgia,serif; font-size:30px; color:var(--blue); margin:6px 0 10px; }
.lm-file { border-bottom:1px solid var(--line); padding:6px 0 2px; font-size:12px; }
.lm-file b { font-size:13px; } .lm-file span { color:var(--muted); font-size:11px; }
.lm-big { font-size:38px; line-height:1; color:var(--ink); margin:6px 0 4px; }
.lm-metric-l { font-size:11px; color:var(--muted); } .lm-metric-s { font-size:11px; color:var(--muted); margin-top:4px; }
.lm-bar { height:8px; background:#ECEDEA; border-radius:4px; overflow:hidden; display:flex; margin:6px 0 14px; }
.lm-bar .a { background:var(--blue); } .lm-bar .b { background:var(--teal); }
.lm-prog { height:8px; background:#E3E6EA; border-radius:4px; overflow:hidden; margin:10px 0 8px; }
.lm-prog div { height:100%; background:var(--blue); border-radius:4px; }
table.lm-table { width:100%; border-collapse:collapse; font-size:13px; }
table.lm-table th { background:#F1F2EF; text-align:left; padding:11px 14px; font-size:12px; font-weight:600; color:#2B3644; }
table.lm-table td { padding:15px 14px; border-bottom:1px solid #EEF0EC; }
table.lm-table tr.total td { background:var(--blue-soft); color:var(--blue); font-weight:600; border-bottom:none; }
table.lm-table td.nz { color:var(--blue); font-weight:500; } table.lm-table td.w { font-weight:500; }
table.lm-table th a { color:var(--blue); text-decoration:none; font-weight:500; }
.lm-stage { display:flex; align-items:center; gap:12px; padding:11px 0; border-top:1px solid #EEF0EC; }
.lm-stage .ic { width:18px; text-align:center; font-size:13px; color:var(--green); flex:none; }
.lm-stage .tx { flex:1; font-size:13px; } .lm-stage .tx small { display:block; color:var(--muted); font-size:11px; margin-top:2px; }
.lm-spin { width:13px; height:13px; border:2px solid #C9D5F7; border-top-color:var(--blue); border-radius:50%; animation:lmspin 1s linear infinite; display:inline-block; }
@keyframes lmspin { to { transform:rotate(360deg); } }
.lm-log { background:#EFEFEC; border-radius:8px; padding:14px 16px; font-family:'JetBrains Mono',monospace; font-size:11.5px; line-height:1.9; color:#3A4654; }
.lm-tree { background:#EFEFEC; border-radius:8px; padding:14px 16px; font-family:'JetBrains Mono',monospace; font-size:11.5px; line-height:1.9; white-space:pre-wrap; }
@media (max-width: 900px){ .lm-h1{font-size:34px} }
"""

CSS_P2 = """
div[class*="st-key-resrel-"]{background:#D4EDDA;border:1px solid #B9DEC3;border-radius:10px;padding:16px 22px;}
div[class*="st-key-resnorm-"]{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px 22px;}
.lm-res-meta{font-size:11.5px;color:var(--muted);display:flex;gap:14px;flex-wrap:wrap}
.lm-res-title{font-family:'Newsreader',Georgia,serif;font-size:22px;margin:4px 0 2px}
.lm-hl{color:var(--blue);font-weight:600}
.lm-tl{display:flex;gap:18px;padding:9px 0;border-top:1px solid #EEF0EC}
.lm-tl .t{width:48px;color:var(--muted);font-size:12px;flex:none}
.lm-tl b{font-size:14px;display:block}.lm-tl span{font-size:12px;color:var(--muted)}
.lm-day{font-family:'Newsreader',Georgia,serif;font-size:24px;margin:14px 0 4px}
.lm-pos{color:#1D5F34;font-weight:600}
@media (max-width: 900px){ .block-container{padding:1rem 1rem 2rem !important} }
"""

LOGIN_CSS = "[data-testid='stSidebar']{display:none !important;} .block-container{max-width:460px !important; padding-top:6vh !important;}"


def inject(login=False):
    st.markdown(f"<style>{CSS}{CSS_P2}{LOGIN_CSS if login else ''}</style>", unsafe_allow_html=True)
