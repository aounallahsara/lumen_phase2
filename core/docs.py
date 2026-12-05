"""Document metadata read from a raw Reuters record: title, readable text, TOPICS classes."""
from .nlp import _finish, extract_body, extract_section


def topics_of(raw):
    """Classes listed in <TOPICS><D>grain</D><D>wheat</D></TOPICS> (lowercase, in order)."""
    sec = extract_section(raw, "TOPICS")
    if not sec:
        return []
    up, pos, out = sec.upper(), 0, []
    while True:
        i = up.find("<D>", pos)
        if i == -1:
            break
        j = up.find("</D>", i)
        if j == -1:
            break
        t = sec[i + 3:j].strip().lower()
        if t and t not in out:
            out.append(t)
        pos = j + 4
    return out


def doc_record(raw):
    """{'title','text','topics'} of one record (used for result display and classes.json)."""
    text = " ".join(extract_body(raw).split())
    title = extract_section(raw, "TITLE")
    title = " ".join(_finish(title).split()) if title else ""
    if not title:
        title = text[:70] + ("…" if len(text) > 70 else "")
    return {"title": title, "text": text, "topics": topics_of(raw)}
