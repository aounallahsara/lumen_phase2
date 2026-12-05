"""Per-user persistent history and profile (data/history/<user>.json), scoped to the signed-in user.

Structure (assignment 2.3):
  {"user": ..., "history": [{"id","date","query_raw","query_terms","params","results":[{rank,newid,score,relevant}],
                              "saved","downloads":[{format,file,date}], "events":[...]}],
   "profile": {"term_weights","relevant_docs","class_interest"}}
"""
import json
import os
import uuid
from datetime import datetime

from .auth import valid_username

DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "history")


def _path(user):
    if not valid_username(user):
        raise ValueError("invalid user name")
    return os.path.join(DIR, user + ".json")


def _now():
    return datetime.now().isoformat(timespec="seconds")


def load(user):
    p = _path(user)
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return {"user": user, "history": [], "profile": {"term_weights": {}, "relevant_docs": [], "class_interest": {}}}


def save(user, obj):
    os.makedirs(DIR, exist_ok=True)
    tmp = _path(user) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
    os.replace(tmp, _path(user))


def _find(obj, entry_id):
    return next((e for e in obj["history"] if e["id"] == entry_id), None)


def add_query(user, raw, terms, params, results, elapsed_ms, test_class=None):
    """results: [{'rank','newid','score','relevant'}]. Returns the new entry id."""
    obj = load(user)
    eid = uuid.uuid4().hex[:10]
    ts = _now()
    obj["history"].append({
        "id": eid, "date": ts, "query_raw": raw, "query_terms": terms, "params": params,
        "results": results, "elapsed_ms": elapsed_ms, "test_class": test_class, "saved": False,
        "saved_date": None, "downloads": [],
        "events": [{"ts": ts, "type": "Query searched", "detail": f"Raw: {raw} → {' · '.join(terms)} · {elapsed_ms:.0f} ms"}]})
    save(user, obj)
    return eid


def entry(user, entry_id):
    return _find(load(user), entry_id)


def mark_relevant(user, entry_id, newid, flag, topics_by_id=None):
    obj = load(user)
    e = _find(obj, entry_id)
    if not e:
        return
    for r in e["results"]:
        if r["newid"] == newid:
            r["relevant"] = bool(flag)
    marked = [r["newid"] for r in e["results"] if r["relevant"]]
    e["events"].append({"ts": _now(), "type": "Relevance updated",
                        "detail": f"{len(marked)} marked relevant ({', '.join(marked[:6])}) · {e['query_raw']}"})
    obj["profile"] = build_profile(obj, topics_by_id or {})
    save(user, obj)


def save_search(user, entry_id):
    obj = load(user)
    e = _find(obj, entry_id)
    if e:
        e["saved"], e["saved_date"] = True, _now()
        p = e["params"]
        e["events"].append({"ts": _now(), "type": "Search saved",
                            "detail": f"{len(e['results'])} results · {p['model']} / {p['matching']} / K={p['K']}"})
        save(user, obj)


def delete_saved(user, entry_id):
    obj = load(user)
    e = _find(obj, entry_id)
    if e:
        e["saved"], e["saved_date"] = False, None
        e["events"].append({"ts": _now(), "type": "Saved search deleted", "detail": e["query_raw"]})
        save(user, obj)


def log_download(user, entry_id, fmt, filename):
    obj = load(user)
    e = _find(obj, entry_id)
    if e:
        e["downloads"].append({"format": fmt, "file": filename, "date": _now()})
        e["events"].append({"ts": _now(), "type": f"Downloaded {fmt.upper()}", "detail": f"{filename} · {e['query_raw']}"})
        save(user, obj)


def timeline(obj):
    """All events, newest first: [(ts, type, detail)]."""
    ev = [(x["ts"], x["type"], x["detail"]) for e in obj["history"] for x in e["events"]]
    return sorted(ev, reverse=True)


def build_profile(obj, topics_by_id):
    """Term weights (query term counts), relevant documents and normalized class interests."""
    tw, rel, cls = {}, [], {}
    for e in obj["history"]:
        for t in e["query_terms"]:
            tw[t] = tw.get(t, 0.0) + 1.0
        for r in e["results"]:
            if r["relevant"] and r["newid"] not in rel and not e.get("test_class"):
                rel.append(r["newid"])
    for n in rel:
        for c in topics_by_id.get(n, []):
            cls[c] = cls.get(c, 0.0) + 1.0
    tot = sum(cls.values())
    return {"term_weights": dict(sorted(tw.items(), key=lambda x: (-x[1], x[0]))), "relevant_docs": rel,
            "class_interest": {c: round(v / tot, 2) for c, v in sorted(cls.items(), key=lambda x: (-x[1], x[0]))}
            if tot else {}}


def refresh_profile(user, topics_by_id):
    obj = load(user)
    obj["profile"] = build_profile(obj, topics_by_id)
    save(user, obj)
    return obj


# ---------------------------------------------------------------- exports (CSV / JSON)
def to_csv(e):
    import csv
    import io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["date", "query_raw", "query_terms", "model", "matching", "K", "rank", "newid", "score", "relevant"])
    p = e["params"]
    for r in e["results"]:
        w.writerow([e["date"], e["query_raw"], " ".join(e["query_terms"]), p["model"], p["matching"], p["K"],
                    r["rank"], r["newid"], r["score"], int(r["relevant"])])
    return buf.getvalue()


def to_json(e, user):
    keep = {k: e[k] for k in ("date", "query_raw", "query_terms", "params", "results", "saved")}
    return json.dumps({"user": user, **keep}, indent=2, ensure_ascii=False)


def file_name(e, ext):
    slug = "_".join(e["query_terms"][:3]) or "query"
    return f"lumen_{slug}_{e['date'][:10].replace('-', '')}.{ext}"
