"""Porter stemming algorithm (1980) implemented from scratch - no NLTK."""

_STEP2 = [("ational", "ate"), ("tional", "tion"), ("enci", "ence"), ("anci", "ance"),
          ("izer", "ize"), ("abli", "able"), ("alli", "al"), ("entli", "ent"), ("eli", "e"),
          ("ousli", "ous"), ("ization", "ize"), ("ation", "ate"), ("ator", "ate"),
          ("alism", "al"), ("iveness", "ive"), ("fulness", "ful"), ("ousness", "ous"),
          ("aliti", "al"), ("iviti", "ive"), ("biliti", "ble")]
_STEP3 = [("icate", "ic"), ("ative", ""), ("alize", "al"), ("iciti", "ic"),
          ("ical", "ic"), ("ful", ""), ("ness", "")]
_STEP4 = ["ement", "ment", "ent", "ance", "ence", "able", "ible", "ant", "ism", "ate",
          "iti", "ous", "ive", "ize", "ion", "al", "er", "ic", "ou"]

_STEP2.sort(key=lambda p: -len(p[0]))
_STEP3.sort(key=lambda p: -len(p[0]))
_STEP4.sort(key=len, reverse=True)


class PorterStemmer:
    # ---- helpers -------------------------------------------------------
    def _cons(self, w, i):
        c = w[i]
        if c in "aeiou":
            return False
        if c == "y":
            return i == 0 or not self._cons(w, i - 1)
        return True

    def _m(self, stem):
        """Measure: number of VC sequences in [C](VC)^m[V]."""
        n, i, L = 0, 0, len(stem)
        while i < L and self._cons(stem, i):
            i += 1
        while i < L:
            while i < L and not self._cons(stem, i):
                i += 1
            if i >= L:
                break
            n += 1
            while i < L and self._cons(stem, i):
                i += 1
        return n

    def _has_vowel(self, stem):
        return any(not self._cons(stem, i) for i in range(len(stem)))

    def _doublec(self, w):
        return len(w) >= 2 and w[-1] == w[-2] and self._cons(w, len(w) - 1)

    def _cvc(self, w):
        n = len(w)
        return (n >= 3 and self._cons(w, n - 3) and not self._cons(w, n - 2)
                and self._cons(w, n - 1) and w[-1] not in "wxy")

    # ---- steps ---------------------------------------------------------
    def _step1a(self, w):
        if w.endswith("sses"):
            return w[:-2]
        if w.endswith("ies"):
            return w[:-2]
        if w.endswith("ss"):
            return w
        if w.endswith("s"):
            return w[:-1]
        return w

    def _step1b(self, w):
        if w.endswith("eed"):
            return w[:-1] if self._m(w[:-3]) > 0 else w
        for suf in ("ed", "ing"):
            if w.endswith(suf):
                stem = w[: -len(suf)]
                if not self._has_vowel(stem):
                    return w
                w = stem
                if w.endswith(("at", "bl", "iz")):
                    return w + "e"
                if self._doublec(w) and w[-1] not in "lsz":
                    return w[:-1]
                if self._m(w) == 1 and self._cvc(w):
                    return w + "e"
                return w
        return w

    def _step1c(self, w):
        if w.endswith("y") and self._has_vowel(w[:-1]):
            return w[:-1] + "i"
        return w

    def _map_step(self, w, table, min_m):
        for suf, rep in table:
            if w.endswith(suf):
                stem = w[: -len(suf)]
                return stem + rep if self._m(stem) > min_m else w
        return w

    def _step4(self, w):
        for suf in _STEP4:
            if w.endswith(suf):
                stem = w[: -len(suf)]
                if suf == "ion" and not stem.endswith(("s", "t")):
                    return w
                return stem if self._m(stem) > 1 else w
        return w

    def _step5(self, w):
        if w.endswith("e"):
            stem = w[:-1]
            m = self._m(stem)
            if m > 1 or (m == 1 and not self._cvc(stem)):
                w = stem
        if self._m(w) > 1 and self._doublec(w) and w.endswith("l"):
            w = w[:-1]
        return w

    def stem(self, word):
        if len(word) <= 2:
            return word
        w = self._step1a(word)
        w = self._step1b(w)
        w = self._step1c(w)
        w = self._map_step(w, _STEP2, 0)
        w = self._map_step(w, _STEP3, 0)
        w = self._step4(w)
        return self._step5(w)
