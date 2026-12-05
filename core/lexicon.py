"""Editable linguistic resources used by the NLP pipeline (all hand-written)."""

TAG_MODES = [
    "Extract BODY; strip SGML/XML",
    "Extract TITLE + BODY; strip SGML/XML",
    "Strip SGML/XML tags only",
]

STOP_DICTS = ["English · custom", "English · extended", "Empty dictionary"]
STOP_MATCHING = ["Whole token", "Whole token · case-insensitive"]
STEM_ALGOS = ["Basic suffix rules · English", "Porter algorithm · English"]
LEMMA_ALGOS = ["Manual lemma map · English", "Lemma map + plural rules · English"]

DEFAULT_STOPWORDS = (
    "a, an, and, are, as, at, be, by, for, from,\n"
    "in, is, it, of, on, or, that, the, to, was, with"
)

EXTENDED_STOPWORDS = (
    "a, about, above, after, again, against, all, also, am, an, and, any, are, as, at,\n"
    "be, because, been, before, being, below, between, both, but, by, can, could, did, do,\n"
    "does, doing, down, during, each, few, for, from, further, had, has, have, having, he,\n"
    "her, here, hers, him, his, how, i, if, in, into, is, it, its, itself, just, me, more,\n"
    "most, my, no, nor, not, now, of, off, on, once, only, or, other, our, out, over, own,\n"
    "same, she, should, so, some, such, than, that, the, their, them, then, there, these,\n"
    "they, this, those, through, to, too, under, until, up, very, was, we, were, what, when,\n"
    "where, which, while, who, whom, why, will, with, would, you, your, said, says, reuters"
)

# "suffix => replacement"   (rules are tried from top to bottom, first valid one wins)
DEFAULT_SUFFIX_RULES = (
    "# suffix => replacement   (empty replacement = delete the suffix)\n"
    "# 'x => x' rules protect a word from the rules that follow.\n"
    "sses => ss\n"
    "ies => y\n"
    "ss => ss\n"
    "us => us\n"
    "is => is\n"
    "s =>\n"
    "ational => ate\n"
    "ments =>\n"
    "ment =>\n"
    "ing =>\n"
    "edly =>\n"
    "ed =>\n"
    "ly =>\n"
)

# "inflected form => lemma"   (irregular forms; regular plurals are handled by rules)
DEFAULT_LEMMA_MAP = (
    "# inflected form => lemma\n"
    "is => be\nare => be\nwas => be\nwere => be\nbeen => be\nbeing => be\nam => be\n"
    "has => have\nhad => have\nhaving => have\n"
    "does => do\ndid => do\ndone => do\ndoing => do\n"
    "went => go\ngone => go\ngoes => go\ngoing => go\n"
    "said => say\nsays => say\nsaid => say\n"
    "made => make\nmaking => make\ntook => take\ntaken => take\ntaking => take\n"
    "got => get\ngotten => get\ngave => give\ngiven => give\ngiving => give\n"
    "saw => see\nseen => see\ncame => come\ncoming => come\nknew => know\nknown => know\n"
    "thought => think\nbought => buy\nsold => sell\npaid => pay\nheld => hold\nled => lead\n"
    "told => tell\nbegan => begin\nbegun => begin\nrose => rise\nrisen => rise\n"
    "fell => fall\nfallen => fall\ngrew => grow\ngrown => grow\nbrought => bring\n"
    "built => build\nlost => lose\nmet => meet\nkept => keep\nleft => leave\nran => run\n"
    "won => win\nspent => spend\nsent => send\nwrote => write\nwritten => write\n"
    "men => man\nwomen => woman\nchildren => child\npeople => person\nmice => mouse\n"
    "feet => foot\nteeth => tooth\nlives => life\nwives => wife\nknives => knife\n"
    "halves => half\nshelves => shelf\nwolves => wolf\n"
    "analyses => analysis\ncrises => crisis\nindices => index\ncriteria => criterion\n"
    "phenomena => phenomenon\nbetter => good\nbest => good\nworse => bad\nworst => bad\n"
)


def parse_word_list(text):
    """Comma/newline separated list -> ordered list of unique lowercase entries."""
    seen, out = set(), []
    for chunk in text.replace("\n", ",").split(","):
        w = chunk.strip().lower()
        if w and w not in seen:
            seen.add(w)
            out.append(w)
    return out


def parse_rules(text):
    """'a => b' lines -> list of (a, b); '#' starts a comment."""
    rules = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=>" not in line:
            continue
        left, right = line.split("=>", 1)
        left, right = left.strip().lower(), right.strip().lower()
        if left:
            rules.append((left, right))
    return rules
