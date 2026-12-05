"""Result excerpts with the query terms highlighted (manual scan, no regex).

A word is highlighted when its processed form (same pipeline as the index) is a query term,
so "prices" is highlighted for the query "price".
"""
from html import escape


def excerpt_html(text, pipeline, terms, width=230):
    qs, cache = set(terms), {}
    toks, i, n = [], 0, len(text)
    while i < n:                                   # split into alphanumeric words, keep positions
        if text[i].isalnum():
            j = i
            while j < n and text[j].isalnum():
                j += 1
            w = text[i:j]
            if w not in cache:
                cache[w] = any(t in qs for t in pipeline.run(w))
            toks.append((i, j, cache[w]))
            i = j
        else:
            i += 1
    first = next((s for s, _, hit in toks if hit), 0)
    start = max(0, first - width // 4)
    while start > 0 and text[start - 1].isalnum():
        start -= 1
    end = min(n, start + width)
    while end < n and text[end].isalnum():
        end += 1
    out, pos = [], start
    for s, e, hit in toks:
        if e <= start or s >= end:
            continue
        out.append(escape(text[pos:s]))
        out.append(f'<span class="lm-hl">{escape(text[s:e])}</span>' if hit else escape(text[s:e]))
        pos = e
    out.append(escape(text[pos:end]))
    return ("… " if start > 0 else "") + "".join(out).strip() + (" …" if end < n else "")
