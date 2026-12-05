"""Saving indexes to disk (ZIP package of JSON / text / binary files) and reloading them.

Phase 2 can call `load_package(zip_bytes)` to get vocabulary, documents,
pipeline configuration and every saved artifact without recomputing anything.
"""
import io
import json
import struct
import sys
import zipfile
from array import array

from .indexer import MODELS, MODEL_INFO, REPS, Matrix

FORMATS = ["Binary", "Text", "JSON"]
EXT = {"Binary": "bin", "Text": "txt", "JSON": "json"}
REP_FILE = {"td": "document-term", "dt": "term-document", "inv": "inverted"}
MODEL_DIR = {"bow": "bow", "f": "f", "tf": "tf", "tfidf": "tfidf"}
MAGIC = b"LUMN"


def _is_float(model):
    return MODEL_INFO[model]["code"] == "d"


def _num(model, x):
    return repr(x) if _is_float(model) else str(x)


# --------------------------------------------------------------------------
# JSON
# --------------------------------------------------------------------------
def _json_bytes(obj):
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _to_json(ix, model, rep):
    art = ix.artifacts[(model, rep)]
    head = {"model": model, "representation": REP_FILE[rep]}
    if rep == "inv":
        head.update(binary_postings=(model == "bow"),
                    postings={t: p for t, p in art.items()})
    else:
        head.update(
            axes={"rows": "words" if rep == "dt" else "documents",
                  "cols": "documents" if rep == "dt" else "words"},
            shape=[art.nrows, art.ncols], dtype=MODEL_INFO[model]["code"],
            data=[art.row(r).tolist() for r in range(art.nrows)])
    return _json_bytes(head)


# --------------------------------------------------------------------------
# Text
# --------------------------------------------------------------------------
def _to_text(ix, model, rep):
    art = ix.artifacts[(model, rep)]
    lines = [f"# lumen {model} {REP_FILE[rep]}"]
    if rep == "inv":
        lines.append("# term<TAB>doc:weight,doc:weight ...   (BoW: doc,doc ...)")
        for t, post in art.items():
            if model == "bow":
                body = ",".join(ix.doc_labels[d] for d in post)
            else:
                body = ",".join(f"{ix.doc_labels[d]}:{_num(model, w)}" for d, w in post)
            lines.append(f"{t}\t{body}")
    else:
        lines.append(f"# shape {art.nrows} x {art.ncols}")
        lines.append("\t".join(["label"] + list(art.cols)))
        for r in range(art.nrows):
            lines.append("\t".join([art.rows[r]] + [_num(model, x) for x in art.row(r)]))
    return ("\n".join(lines) + "\n").encode("utf-8")


# --------------------------------------------------------------------------
# Binary
# --------------------------------------------------------------------------
def _to_binary(ix, model, rep):
    art = ix.artifacts[(model, rep)]
    code = MODEL_INFO[model]["code"]
    if rep == "inv":
        head = _json_bytes({"model": model, "kind": "inv", "terms": len(ix.vocab)})
        out = bytearray(MAGIC + b"\x01" + struct.pack("<I", len(head)) + head)
        for t in ix.vocab:
            post = art[t]
            out += struct.pack("<I", len(post))
            if model == "bow":
                out += struct.pack(f"<{len(post)}I", *post)
            else:
                fmt = "<I" + ("d" if code == "d" else "I")
                for d, w in post:
                    out += struct.pack(fmt, d, w)
        return bytes(out)
    head = _json_bytes({"model": model, "kind": "matrix", "rep": rep, "dtype": code,
                        "shape": [art.nrows, art.ncols]})
    data = array(code, art.data)
    if sys.byteorder == "big":
        data.byteswap()
    return MAGIC + b"\x00" + struct.pack("<I", len(head)) + head + data.tobytes()


def serialize_artifact(ix, model, rep, fmt):
    return {"JSON": _to_json, "Text": _to_text, "Binary": _to_binary}[fmt](ix, model, rep)


# --------------------------------------------------------------------------
# Package
# --------------------------------------------------------------------------
def _metadata(ix):
    vocab = _json_bytes({"terms": ix.vocab, "df": ix.df, "idf": ix.idf,
                         "idf_convention": "log2(N/df)", "N": ix.n_docs})
    metas = getattr(ix, "doc_meta", None) or [{} for _ in ix.doc_labels]
    docs = _json_bytes({"documents": [{"index": i, "id": lab, "file": f, **m}
                                      for i, (lab, f, m) in enumerate(zip(ix.doc_labels, ix.doc_files, metas))]})
    pipe = _json_bytes(ix.pipeline_cfg)
    return {"metadata/vocabulary.json": vocab, "metadata/documents.json": docs,
            "metadata/pipeline.json": pipe}


def package_root(ix, fmt):
    return f"lumen_{ix.run_id}_{fmt.lower()}"


def build_package(ix, selection, fmt, include_meta=True):
    """selection: iterable of (model, rep).  Returns (zip_bytes, entries, art_bytes, meta_bytes)."""
    root = package_root(ix, fmt)
    files, art_total = {}, 0
    for model in MODELS:
        for rep in REPS:
            if (model, rep) in selection:
                name = f"{MODEL_DIR[model]}/{REP_FILE[rep]}.{EXT[fmt]}"
                files[name] = serialize_artifact(ix, model, rep, fmt)
                art_total += len(files[name])
    meta = _metadata(ix) if include_meta else {}
    meta_total = sum(len(b) for b in meta.values())
    manifest = _json_bytes({
        "run": ix.run_id, "created": ix.created.isoformat(timespec="seconds"), "format": fmt,
        "axes": {"document-term": "rows=documents, cols=words", "term-document": "rows=words, cols=documents"},
        "idf_convention": "log2(N/df)", "weights": {"tf": "f/max_f", "tfidf": "tf*idf"},
        "artifacts": sorted(files), "metadata": sorted(meta),
    })
    allfiles = {**files, **meta, "manifest.json": manifest}
    meta_total += len(manifest)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in allfiles.items():
            zf.writestr(f"{root}/{name}", data)
    return buf.getvalue(), sorted(files), art_total, meta_total


# --------------------------------------------------------------------------
# Loading (for Phase 2)
# --------------------------------------------------------------------------
def _load_json(raw):
    o = json.loads(raw.decode("utf-8"))
    if "postings" in o:
        return o["postings"]
    code = o["dtype"]
    nr, nc = o["shape"]
    arr = array(code)
    for row in o["data"]:
        arr.extend(row)
    return {"shape": (nr, nc), "data": arr}


def _load_binary(raw):
    assert raw[:4] == MAGIC, "not a Lumen binary file"
    kind = raw[4]
    (hl,) = struct.unpack_from("<I", raw, 5)
    head = json.loads(raw[9:9 + hl].decode("utf-8"))
    pos = 9 + hl
    if kind == 0:
        arr = array(head["dtype"])
        arr.frombytes(raw[pos:])
        if sys.byteorder == "big":
            arr.byteswap()
        return {"shape": tuple(head["shape"]), "data": arr}
    return {"_binary_inverted": raw[pos:], "model": head["model"]}


def _decode_binary_inverted(blob, model, vocab):
    post, pos = {}, 0
    w_fmt = "<Id" if MODEL_INFO[model]["code"] == "d" else "<II"
    w_size = struct.calcsize(w_fmt)
    for term in vocab:
        (n,) = struct.unpack_from("<I", blob, pos)
        pos += 4
        if model == "bow":
            post[term] = list(struct.unpack_from(f"<{n}I", blob, pos))
            pos += 4 * n
        else:
            lst = []
            for _ in range(n):
                lst.append(struct.unpack_from(w_fmt, blob, pos))
                pos += w_size
            post[term] = lst
    return post


def _load_text(raw):
    return {"_text": raw.decode("utf-8")}


def _decode_text(text, model, rep, label_index):
    lines = [ln for ln in text.splitlines() if not ln.startswith("#")]
    if rep == "inv":
        post = {}
        for ln in lines:
            term, body = ln.split("\t", 1)
            if model == "bow":
                post[term] = [label_index[x] for x in body.split(",") if x]
            else:
                conv = float if MODEL_INFO[model]["code"] == "d" else int
                post[term] = [(label_index[a], conv(b)) for a, b in
                              (x.rsplit(":", 1) for x in body.split(",") if x)]
        return post
    conv = float if MODEL_INFO[model]["code"] == "d" else int
    arr = array(MODEL_INFO[model]["code"])
    n_rows = 0
    for ln in lines[1:]:
        arr.extend(conv(x) for x in ln.split("\t")[1:])
        n_rows += 1
    return {"shape": (n_rows, len(arr) // max(1, n_rows)), "data": arr}


def load_package(zip_bytes):
    """Return {'vocabulary','documents','pipeline','manifest','artifacts':{(model, rep): obj}}."""
    inv_rep = {v: k for k, v in REP_FILE.items()}
    out = {"artifacts": {}}
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        for name in zf.namelist():
            rel = name.split("/", 1)[1] if "/" in name else name
            raw = zf.read(name)
            if rel == "manifest.json":
                out["manifest"] = json.loads(raw)
            elif rel.startswith("metadata/"):
                out[rel.split("/")[1].split(".")[0]] = json.loads(raw)
            else:
                model, fname = rel.split("/")
                stem, ext = fname.rsplit(".", 1)
                loader = {"json": _load_json, "bin": _load_binary, "txt": _load_text}[ext]
                out["artifacts"][(model, inv_rep[stem])] = loader(raw)
    vocab = out.get("vocabulary", {}).get("terms", [])
    labels = {d["id"]: d["index"] for d in out.get("documents", {}).get("documents", [])}
    for (model, rep), art in list(out["artifacts"].items()):
        if "_binary_inverted" in art:
            out["artifacts"][(model, rep)] = _decode_binary_inverted(art["_binary_inverted"], model, vocab)
        elif "_text" in art:
            out["artifacts"][(model, rep)] = _decode_text(art["_text"], model, rep, labels)
    return out
