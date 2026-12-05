"""Small synthetic Reuters-style corpus for the 'Explore demo run' button.

It mirrors the Figma example: 2 files, 148 records (96 tagged + 52 untagged).
The text is invented and is NOT real news.
"""
import random

_SUBJECTS = ["Oil prices", "Wheat exports", "The central bank", "Gold futures", "Coffee producers",
             "Trade talks", "Bank lending", "Copper supply", "The dollar", "Corn harvest",
             "Takeover bid", "Company earnings", "Tanker rates", "Cocoa traders", "Rubber demand"]
_VERBS = ["rose", "fell", "remained steady", "climbed", "slipped", "surged", "declined"]
_TAILS = ["as the market reports showed strong demand.",
          "after officials announced new trade measures.",
          "while analysts expect higher prices next quarter.",
          "following a rise in supply from several producers.",
          "as traders watched the latest price data.",
          "despite weaker exports to Asian buyers."]
_EXTRA = ["The report said imports of grain increased in March.",
          "Supply and price pressures were reported by two banks.",
          "Dealers said trade volumes were lower than last week.",
          "The ministry will publish a new market report on Friday."]


_TOPIC = {"Oil prices": "crude", "Wheat exports": "wheat", "The central bank": "interest", "Gold futures": "money-fx",
          "Coffee producers": "trade", "Trade talks": "trade", "Bank lending": "interest", "Copper supply": "trade",
          "The dollar": "money-fx", "Corn harvest": "corn", "Takeover bid": "acq", "Company earnings": "earn",
          "Tanker rates": "ship", "Cocoa traders": "trade", "Rubber demand": "trade"}


def _body(rng, n):
    if n == 42:                       # same example document as the Figma design
        return "The market reports and the market report."
    s = f"{rng.choice(_SUBJECTS)} {rng.choice(_VERBS)} {rng.choice(_TAILS)}"
    return s + " " + " ".join(rng.sample(_EXTRA, rng.randint(1, 2)))


def build_sample_files():
    rng = random.Random(21578)
    blocks = []
    for n in range(1, 97):
        title = _SUBJECTS[n % len(_SUBJECTS)].upper()
        blocks.append(
            f'<REUTERS TOPICS="YES" LEWISSPLIT="TRAIN" NEWID="{n}">\n'
            f"<DATE>26-FEB-1987 15:01:01.79</DATE>\n<TOPICS><D>{_TOPIC[_SUBJECTS[n % len(_SUBJECTS)]]}</D></TOPICS>\n"
            f"<TEXT>\n<TITLE>{title} UPDATE</TITLE>\n<BODY>{_body(rng, n)}</BODY>\n</TEXT>\n</REUTERS>"
        )
    sgm = "<!DOCTYPE lewis SYSTEM \"lewis.dtd\">\n" + "\n".join(blocks) + "\n"
    plain = "\n\n".join(_body(rng, 1000 + k) for k in range(52)) + "\n"
    return [("reut-demo-a.sgm", sgm.encode("utf-8")), ("reut-demo-b.txt", plain.encode("utf-8"))]


# --------------------------------------------------------------------------------------
# Phase 2 demo corpus: ~1,100 invented multi-label documents over the 10 suggested classes.
# --------------------------------------------------------------------------------------
_CLASS_WORDS = {
    "earn": "company earnings profit quarterly dividend revenue shareholders net income results",
    "acq": "acquisition merger takeover stake bid shares offer buyout acquire board",
    "money-fx": "foreign exchange currency dollar yen rates central bank intervention market",
    "grain": "grain harvest export crop tonnes stocks shipment production farmers market",
    "crude": "oil petroleum crude barrel production opec prices refinery output supply",
    "trade": "trade imports exports tariffs deficit surplus talks agreement quotas customs",
    "interest": "interest rates monetary policy lending prime discount borrowing credit bank",
    "ship": "shipping freight cargo vessels tanker port charter fleet harbour dock",
    "wheat": "wheat harvest yield bushels flour export crop winter spring planting prices",
    "corn": "corn maize harvest yield bushels feed export crop planting prices",
}
_FILLER = "said report officials market week analysts expected yesterday sources company government level".split()


def build_phase2_demo_files(per_class=110, seed=21578):
    """Tagged SGML file with TOPICS: wheat and corn documents are also labelled grain (multi-label)."""
    rng = random.Random(seed)
    blocks, n = [], 0
    for cls, words in _CLASS_WORDS.items():
        w = words.split()
        for _ in range(per_class):
            n += 1
            topics = [cls] + (["grain"] if cls in ("wheat", "corn") else [])
            if rng.random() < 0.12:
                topics.append(rng.choice([c for c in _CLASS_WORDS if c not in topics]))
            pool = list(w)
            for t in topics[1:]:
                pool += _CLASS_WORDS[t].split()[:5]
            sents = [" ".join(rng.sample(pool, 3) + rng.sample(_FILLER, 2)) for _ in range(3)]
            title = " ".join(rng.sample(w, 2)).upper()
            tags = "".join(f"<D>{t}</D>" for t in topics)
            blocks.append(f'<REUTERS TOPICS="YES" LEWISSPLIT="TRAIN" NEWID="{n}">\n<TOPICS>{tags}</TOPICS>\n'
                          f"<TEXT>\n<TITLE>{title}</TITLE>\n<BODY>{'. '.join(sents)}.</BODY>\n</TEXT>\n</REUTERS>")
    return [("phase2-demo.sgm", ("\n".join(blocks) + "\n").encode("utf-8"))]
