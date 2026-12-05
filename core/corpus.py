"""Reading local Reuters-21578 files (tagged SGML/XML, untagged text or CSV)."""
import csv
import sys
from dataclasses import dataclass, field

from .docs import topics_of
from .nlp import extract_body

SOURCE_MODES = [
    "Auto-detect tagged / untagged",
    "Tagged (SGML / XML)",
    "Untagged (blank-line separated)",
    "Untagged (one document per line)",
    "CSV table (text column)",
]


@dataclass
class Record:
    source_id: str
    file: str
    raw: str
    empty: bool


@dataclass
class ParsedFile:
    name: str
    kind: str
    size: int
    records: list = field(default_factory=list)


@dataclass
class Doc:
    label: str
    file: str
    raw: str


@dataclass
class Corpus:
    files: list
    detected: int
    selected: int
    readable: int
    empty: int
    outside: int
    rejected: int
    docs: list
    unlabeled: int = 0


def decode(data):
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def _attr(head, name):
    key = name.upper() + '="'
    i = head.upper().find(key)
    if i == -1:
        return ""
    j = head.find('"', i + len(key))
    return head[i + len(key):j] if j != -1 else ""


def _parse_tagged(text, name):
    up, pos, recs = text.upper(), 0, []
    while True:
        s = up.find("<REUTERS", pos)
        if s == -1:
            break
        e = up.find("</REUTERS>", s)
        end = e + len("</REUTERS>") if e != -1 else len(text)
        block = text[s:end]
        head = block[: block.find(">") + 1]
        recs.append(Record(_attr(head, "NEWID"), name, block, not extract_body(block).strip()))
        pos = end
    return recs


def _parse_blank_lines(text, name):
    recs, buf = [], []
    for line in text.splitlines():
        if line.strip():
            buf.append(line.strip())
        elif buf:
            raw = " ".join(buf)
            recs.append(Record("", name, raw, False))
            buf = []
    if buf:
        recs.append(Record("", name, " ".join(buf), False))
    return recs


def _parse_per_line(text, name):
    return [Record("", name, ln.strip(), False) for ln in text.splitlines() if ln.strip()]


def _pick_text_column(header, rows):
    names = [h.strip().lower() for h in header]
    for pref in ("text", "body", "content", "article", "news", "document"):
        if pref in names:
            return names.index(pref)
    best, best_len = 0, -1.0
    sample = rows[:200]
    for c in range(len(header)):
        vals = [len(r[c]) for r in sample if c < len(r)]
        avg = sum(vals) / len(vals) if vals else 0
        if avg > best_len:
            best, best_len = c, avg
    return best


def _parse_csv(text, name):
    try:
        csv.field_size_limit(min(sys.maxsize, 2**31 - 1))
    except OverflowError:
        pass
    rows = list(csv.reader(text.splitlines(keepends=True)))
    if len(rows) < 2:
        return []
    header, body = rows[0], rows[1:]
    col = _pick_text_column(header, body)
    names = [h.strip().lower() for h in header]
    idcol = next((names.index(k) for k in ("newid", "new_id", "id") if k in names), None)
    tcol = next((names.index(k) for k in ("topics", "topic", "labels", "label", "categories", "category", "classes", "class")
                 if k in names and names.index(k) != col), None)
    ticol = names.index("title") if "title" in names and names.index("title") != col else None
    recs = []
    for r in body:
        if col >= len(r):
            continue
        sid = r[idcol].strip() if idcol is not None and idcol < len(r) else ""
        raw = r[col]
        topics = _split_topics(r[tcol]) if tcol is not None and tcol < len(r) else []
        if topics or (ticol is not None and ticol < len(r) and r[ticol].strip()):
            # keep the class labels (and the title) so Phase 2 can use them: same shape as a tagged record
            title = r[ticol].strip() if ticol is not None and ticol < len(r) else ""
            tags = "".join(f"<D>{t}</D>" for t in topics)
            raw = f"<TITLE>{title}</TITLE><BODY>{r[col]}</BODY><TOPICS>{tags}</TOPICS>"
        recs.append(Record(sid, name, raw, not r[col].strip()))
    return recs


def _split_topics(cell):
    """'earn', "['earn', 'acq']", 'earn|acq', 'earn;acq' ... -> ['earn', 'acq'] (lowercase, no duplicates)."""
    for ch in "[]()'\"|;,":
        cell = cell.replace(ch, " ")
    out = []
    for t in cell.lower().split():
        if t not in out:
            out.append(t)
    return out


def parse_file(name, data, mode):
    """Return a ParsedFile for one local file."""
    text = decode(data)
    lower = name.lower()
    if mode == SOURCE_MODES[4] or (mode == SOURCE_MODES[0] and lower.endswith(".csv")):
        return ParsedFile(name, "CSV", len(data), _parse_csv(text, name))
    tagged = mode == SOURCE_MODES[1] or (mode == SOURCE_MODES[0] and "<REUTERS" in text[:200000].upper())
    if tagged:
        return ParsedFile(name, "SGML", len(data), _parse_tagged(text, name))
    per_line = mode == SOURCE_MODES[3]
    if mode == SOURCE_MODES[0]:
        blocks = _parse_blank_lines(text, name)
        if len(blocks) <= 1 and text.count("\n") > 1:
            per_line = True
        else:
            return ParsedFile(name, "Untagged", len(data), blocks)
    recs = _parse_per_line(text, name) if per_line else _parse_blank_lines(text, name)
    return ParsedFile(name, "Untagged", len(data), recs)


def select(parsed_files, start, limit, classes=None):
    """Apply 'start at record' / 'maximum documents' over the concatenated files.

    classes (Phase 2): keep only records labelled with at least one of these TOPICS; the others are
    excluded before the subset window is applied (records without a selected class never enter the corpus).
    """
    flat = []
    for pf in parsed_files:
        for r in pf.records:
            flat.append(r)
    detected = len(flat)
    if classes:
        keep = set(classes)
        flat = [r for r in flat if keep & set(topics_of(r.raw))]
    s = max(1, int(start)) - 1
    chosen = list(enumerate(flat, start=1))[s:s + max(0, int(limit))]
    docs, seen, empty = [], set(), 0
    for ordinal, r in chosen:
        if r.empty:
            empty += 1
            continue
        sid = r.source_id.strip()
        label = sid.zfill(4) if sid.isdigit() else f"{ordinal:04d}"
        if label in seen:
            label = f"{label}-{ordinal}"
        seen.add(label)
        docs.append(Doc(label, r.file, r.raw))
    return Corpus(
        files=list(parsed_files), detected=detected, selected=len(chosen),
        readable=len(docs), empty=empty, outside=detected - len(chosen), unlabeled=detected - len(flat),
        rejected=empty, docs=docs,
    )
