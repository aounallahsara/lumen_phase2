"""Phase 2 persistence shared by the administrator and the user sessions (plain files in data/search/)."""
import io
import json
import os
import zipfile

from .indexer import MODELS
from .search import SearchIndex
from .storage import build_package, load_package

DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "search")
DEFAULT_CLASSES = ["earn", "acq", "money-fx", "grain", "crude", "trade", "interest", "ship", "wheat", "corn"]
DEFAULT_DESC = {
    "earn": "company earnings profit financial results", "acq": "acquisition merger takeover stake",
    "money-fx": "foreign exchange currency market rates", "grain": "grain production export market",
    "crude": "oil petroleum production prices", "trade": "international trade imports exports",
    "interest": "interest rates monetary policy", "ship": "shipping freight cargo vessels",
    "wheat": "wheat harvest production exports", "corn": "corn maize harvest exports"}
DEFAULT_CONFIG = {"model": "tfidf", "matching": "cosine", "bool_mode": "AND", "max_terms": 12,
                  "overflow": "reject", "k": 5}


def _p(name):
    return os.path.join(DIR, name)


def write_json(name, obj):
    os.makedirs(DIR, exist_ok=True)
    tmp = _p(name) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
    os.replace(tmp, _p(name))


def read_json(name, default=None):
    if not os.path.exists(_p(name)):
        return default
    with open(_p(name), encoding="utf-8") as f:
        return json.load(f)


def write_text(name, text):
    os.makedirs(os.path.dirname(_p(name)), exist_ok=True)
    with open(_p(name), "w", encoding="utf-8") as f:
        f.write(text)


def read_text(name):
    return open(_p(name), encoding="utf-8").read() if os.path.exists(_p(name)) else None


def stamp():
    """Modification time of the published index (cache key for readers)."""
    return os.path.getmtime(_p("index.zip")) if os.path.exists(_p("index.zip")) else None


def docs_from_package(pkg):
    """{NEWID: {title, text, topics, file}} stored in metadata/documents.json of a saved package."""
    return {d["id"]: {"title": d.get("title", d["id"]), "text": d.get("text", ""),
                      "topics": d.get("topics", []), "file": d.get("file", "")}
            for d in pkg["documents"]["documents"]}


def _slim(zip_bytes):
    """Keep only what search needs: inverted lists, metadata and manifest (drop the dense matrices)."""
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as src, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as dst:
        for n in src.namelist():
            if "/inverted." in n or "/metadata/" in n or n.endswith("manifest.json"):
                dst.writestr(n, src.read(n))
    return out.getvalue()


def publish_package(zip_bytes, classes=None):
    """Publish a saved Phase 1 package (generated now or uploaded) for the search module."""
    data = _slim(zip_bytes)
    pkg = load_package(data)
    if not any(r == "inv" for _, r in pkg["artifacts"]):
        raise ValueError("The package has no inverted lists: save at least the four 'Inverted posting list' artifacts.")
    docs = docs_from_package(pkg)
    os.makedirs(DIR, exist_ok=True)
    with open(_p("index.zip"), "wb") as f:
        f.write(data)
    write_json("docs.json", docs)
    cfg = read_json("config.json", dict(DEFAULT_CONFIG))
    classes = list(classes or cfg.get("classes") or DEFAULT_CLASSES)
    cfg.update(index=pkg.get("manifest", {}).get("run", "uploaded"), n_docs=len(docs), classes=classes)
    write_json("config.json", cfg)
    write_json("classes.json", classes_map(docs, classes))
    return len(data)


def publish_index(ix, classes):
    """Publish the index just generated in Phase 1 (inverted lists of the 4 models + metadata)."""
    return publish_package(build_package(ix, {(m, "inv") for m in MODELS}, "JSON", True)[0], classes)


def classes_map(docs, classes):
    """classes.json: {NEWID: [classes among the selected ones]}."""
    keep = set(classes)
    return {lab: [c for c in d["topics"] if c in keep] for lab, d in docs.items()}


def load_search_index():
    """(SearchIndex, docs) from the published files, or (None, None)."""
    if stamp() is None:
        return None, None
    with open(_p("index.zip"), "rb") as f:
        pkg = load_package(f.read())
    return SearchIndex.from_package(pkg), read_json("docs.json", {})


def config():
    c = dict(DEFAULT_CONFIG)
    c.update(read_json("config.json", {}) or {})
    return c


def zip_files(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()
