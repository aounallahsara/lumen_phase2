"""NLP pipeline written from scratch.

No NLTK / spaCy / `re`: everything is plain string scanning, dictionaries and sets.
The pipeline order is dynamic: every step receives either a string or a token
list and converts it on demand, so the administrator can reorder freely.
"""
from . import lexicon
from .porter import PorterStemmer

STEP_IDS = ["tag_cleaning", "normalization", "stopwords", "stemming", "lemmatization"]
STEP_LABELS = {
    "tag_cleaning": "Tag cleaning",
    "normalization": "Normalization",
    "stopwords": "Stopwords removal",
    "stemming": "Stemming",
    "lemmatization": "Lemmatization",
}
DEFAULT_ORDER = list(STEP_IDS)


# --------------------------------------------------------------------------
# 1. Tag cleaning (SGML / XML)
# --------------------------------------------------------------------------
def strip_numeric_entities(text):
    """Remove control entities such as '&#3;' that Reuters-21578 contains."""
    out, pos = [], 0
    while True:
        i = text.find("&#", pos)
        if i == -1:
            out.append(text[pos:])
            break
        j = text.find(";", i, i + 8)
        if j == -1:
            out.append(text[pos:i + 2])
            pos = i + 2
        else:
            out.append(text[pos:i])
            out.append(" ")
            pos = j + 1
    return "".join(out)


def strip_tags(text):
    """Replace every <...> markup element by a space (manual scan, no regex)."""
    out, pos, n = [], 0, len(text)
    while pos < n:
        i = text.find("<", pos)
        if i == -1:
            out.append(text[pos:])
            break
        nxt = text[i + 1:i + 2]
        j = text.find(">", i, i + 400)
        if j != -1 and (nxt.isalpha() or nxt in ("/", "!", "?")):
            out.append(text[pos:i])
            out.append(" ")
            pos = j + 1
        else:
            out.append(text[pos:i + 1])
            pos = i + 1
    return "".join(out)


def decode_entities(text):
    for ent, ch in (("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&apos;", "'"), ("&amp;", "&")):
        text = text.replace(ent, ch)
    return text


def extract_section(text, tag):
    """Inner text of the first <TAG ...>...</TAG> (case-insensitive) or None."""
    up = text.upper()
    tag = tag.upper()
    s = up.find("<" + tag)
    if s == -1:
        return None
    gt = text.find(">", s)
    if gt == -1:
        return None
    e = up.find("</" + tag + ">", gt)
    return text[gt + 1:] if e == -1 else text[gt + 1:e]


def _finish(s):
    return decode_entities(strip_tags(strip_numeric_entities(s)))


def extract_body(raw):
    """Readable body of a record: <BODY>, else <TEXT>, else the whole string."""
    body = extract_section(raw, "BODY")
    if body is None:
        body = extract_section(raw, "TEXT")
    if body is None:
        body = raw
    return _finish(body)


def tag_clean(text, mode):
    if mode == lexicon.TAG_MODES[0]:
        return extract_body(text)
    if mode == lexicon.TAG_MODES[1]:
        title = extract_section(text, "TITLE")
        body = extract_body(text)
        return (_finish(title) + " . " + body) if title else body
    return _finish(text)


# --------------------------------------------------------------------------
# 2. Normalization
# --------------------------------------------------------------------------
_PUNCT_CACHE = {}


def normalize(text, lowercase=True, strip_punct=True):
    if lowercase:
        text = text.lower()
    if not strip_punct:
        return text
    out = []
    cache = _PUNCT_CACHE
    for ch in text:
        r = cache.get(ch)
        if r is None:
            if ch.isalnum():
                r = ch
            elif ch in "'’`":
                r = ""          # don't -> dont, company's -> companys
            else:
                r = " "         # hyphens, dots, commas ... separate tokens
            cache[ch] = r
        out.append(r)
    return "".join(out)


# --------------------------------------------------------------------------
# 3-5. Token level operations
# --------------------------------------------------------------------------
class BasicStemmer:
    """Hand-made suffix stripper driven by an editable rule list."""

    def __init__(self, rules_text, min_stem=3):
        self.rules = lexicon.parse_rules(rules_text)
        self.min_stem = max(1, int(min_stem))

    @staticmethod
    def _has_vowel(s):
        return any(c in "aeiouy" for c in s)

    def stem(self, word):
        if not (word.isalpha() and word.islower()):
            return word
        for suf, rep in self.rules:
            if not word.endswith(suf):
                continue
            cand = word[: len(word) - len(suf)] + rep
            if cand == word:                       # protective rule (x => x)
                return word
            if len(cand) < self.min_stem or not self._has_vowel(cand):
                continue
            if suf in ("ing", "ed", "edly") and len(cand) > 2 \
                    and cand[-1] == cand[-2] and cand[-1] not in "aeioulsz":
                cand = cand[:-1]                   # running -> runn -> run
            return cand
        return word


class Lemmatizer:
    """Dictionary lookup (irregular forms) + optional plural rules."""

    def __init__(self, map_text, use_rules=False):
        self.map = dict(lexicon.parse_rules(map_text))
        self.use_rules = use_rules

    def lemma(self, token):
        low = token.lower()
        hit = self.map.get(low)
        if hit is not None:
            return hit
        if not (self.use_rules and token.isalpha() and token.islower()):
            return token
        n = len(token)
        if n > 4 and token.endswith("ies"):
            return token[:-3] + "y"
        if n > 4 and token.endswith(("sses", "ches", "shes", "xes", "zes")):
            return token[:-2]
        if n > 3 and token.endswith("s") and not token.endswith(("ss", "us", "is")):
            return token[:-1]
        return token


class Pipeline:
    """Executes the enabled steps in the configured order."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.steps = [s for s in cfg["order"] if cfg["enabled"].get(s, False)]
        self.stopwords = set(lexicon.parse_word_list(cfg["stop_words"]))
        self.stop_ci = cfg["stop_matching"] == lexicon.STOP_MATCHING[1]
        if cfg["stem_algo"] == lexicon.STEM_ALGOS[1]:
            self._stem = PorterStemmer().stem
        else:
            self._stem = BasicStemmer(cfg["suffix_rules"], cfg.get("min_stem", 3)).stem
        self._lem = Lemmatizer(cfg["lemma_map"], cfg["lemma_algo"] == lexicon.LEMMA_ALGOS[1]).lemma

    @staticmethod
    def _text(state):
        return state if isinstance(state, str) else " ".join(state)

    @staticmethod
    def _tokens(state):
        return state.split() if isinstance(state, str) else state

    def run(self, raw):
        cfg, state = self.cfg, raw
        for step in self.steps:
            if step == "tag_cleaning":
                state = tag_clean(self._text(state), cfg["tag_mode"])
            elif step == "normalization":
                state = normalize(self._text(state), cfg["lowercase"], cfg["strip_punct"])
            elif step == "stopwords":
                toks = self._tokens(state)
                if self.stop_ci:
                    state = [t for t in toks if t.lower() not in self.stopwords]
                else:
                    state = [t for t in toks if t not in self.stopwords]
            elif step == "stemming":
                state = [s for s in (self._stem(t) for t in self._tokens(state)) if s]
            elif step == "lemmatization":
                state = [s for s in (self._lem(t) for t in self._tokens(state)) if s]
        return self._tokens(state)

    def baseline_token_count(self, raw):
        """Word tokens of the readable body before any token-level filtering."""
        return len(normalize(tag_clean(raw, self.cfg["tag_mode"]), True, True).split())
