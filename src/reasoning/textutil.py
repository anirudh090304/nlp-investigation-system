"""Small text utilities shared by decomposition, evidence building and verification.
Everything here is plain Python/regex so it can be explained line by line in the examination."""
import re

STOP = set("""a an the of and or to in on for is are was were be been by with as at that this it its from which what who whom
whose how many much when where why do does did has have had can could will would not no than then there their they them
his her he she we you your our us also about into over after before during between per each any all more most less
some such these those but if so up out""".split())
WORD_NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
            "ten": 10, "eleven": 11, "twelve": 12, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50}
NUM_RE = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?!\w)")
YEAR_RE = re.compile(r"\b(1[89]\d\d|20\d\d)\b")
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december"]
CAP_STOP = {"The", "A", "An", "In", "On", "At", "By", "For", "From", "To", "Of", "And", "But", "As", "It", "Its",
            "This", "That", "These", "Those", "After", "Before", "During", "Since", "While", "When", "Which",
            "What", "Who", "How", "Why", "Where", "Is", "Are", "Was", "Were", "Do", "Does", "Did", "According",
            "However", "Although", "Following", "Between", "Both", "With", "Without", "Some", "Many", "Most", "Roughly", "Approximately", "About", "Around", "Overall", "Why", "Name", "Give", "List"}


def sentences(text, min_words=3):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"(])", text.replace("\n", " "))
    return [p.strip() for p in parts if len(p.split()) >= min_words]


def stem(w):
    """Very light suffix stripping so 'announce' matches 'announced' (not a full Porter stemmer)."""
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def content_stems(text):
    return {stem(t) for t in tokens(text) if t not in STOP}


def norm_key(s):
    """'Hapag-Lloyd', 'Hapag Lloyd', 'hapag lloyd' -> 'hapaglloyd' (entity matching ignores punctuation)."""
    return re.sub(r"[^a-z0-9]", "", s.lower())


def entities(text):
    """Capitalised word sequences (e.g. 'Red Sea', 'Hapag-Lloyd', 'Al-Jasrah'); sentence-initial function words skipped."""
    out = []
    for m in re.finditer(r"\b[A-Z][\w]*(?:[-\s][A-Z][\w]*)*", text):
        words = [w for w in re.split(r"\s+", m.group()) if w not in CAP_STOP]
        if words:
            out.append(" ".join(words))
    return out


def years(text):
    return YEAR_RE.findall(text)


def months(text):
    low = text.lower()
    return [m for m in MONTHS if re.search(rf"\b{m}\b", low)]


UNIT_PATTERNS = [("pct", r"^\s*(%|per\s?cent|percent|percentage)"), ("nm", r"^\s*(nautical\s+miles?|nm\b)"),
                 ("km", r"^\s*(km\b|kilomet)"), ("day", r"^\s*(extra\s+|additional\s+)?(days?)\b"),
                 ("teu", r"^\s*(teu|twenty-foot)"), ("ship", r"^\s*(\w+\s+)?(ships?|vessels?|transits?|attacks?)\b"),
                 ("yr", r"^\s*(years?)\b")]
SCALE = [(r"^\s*(billion|bn)\b", 1e9), (r"^\s*(million|m)\b", 1e6), (r"^\s*(thousand|k)\b", 1e3)]


def numbers(text):
    """All numeric facts in a sentence: dict(value, unit, raw, start, end, kind).
    kind='year' for bare 4-digit years (kept out of the fact comparison, used as period information)."""
    facts = []
    t = text
    for m in NUM_RE.finditer(t):
        raw = m.group(1)
        v = float(raw.replace(",", ""))
        after, before = t[m.end(): m.end() + 30], t[max(0, m.start() - 4): m.start()].lower()
        scale = 1.0
        for pat, s in SCALE:
            sm = re.match(pat, after, re.I)
            if sm:
                scale, after = s, after[sm.end():]
                break
        unit = "num"
        if "$" in before or re.match(r"^\s*(us\s?dollars?|dollars?|usd)", after, re.I):
            unit = "usd"
        else:
            for u, pat in UNIT_PATTERNS:
                if re.match(pat, after, re.I):
                    unit = u
                    break
        kind = "year" if (unit == "num" and scale == 1.0 and YEAR_RE.fullmatch(raw)) else "fact"
        facts.append(dict(value=v * scale, unit=unit, raw=raw, start=m.start(), end=m.end(), kind=kind))
    for m in re.finditer(r"\b(" + "|".join(WORD_NUM) + r")\b(?=\s+(?:\w+\s+)?(days?|ships?|vessels?|years?|per\s?cent))", t, re.I):
        after = t[m.end():]
        unit = "num"
        for u, pat in UNIT_PATTERNS:
            if re.match(pat, after, re.I):
                unit = u
                break
        facts.append(dict(value=float(WORD_NUM[m.group(1).lower()]), unit=unit, raw=m.group(1), start=m.start(),
                          end=m.end(), kind="fact"))
    return facts


def fact_numbers(text):
    return [f for f in numbers(text) if f["kind"] == "fact"]


def close(a, b, rel=0.02):
    return abs(a - b) <= rel * max(abs(a), abs(b), 1e-9)


def entity_spans(text):
    """Like entities() but returns (start, end, text) so that numbers can be bound to the nearest entity."""
    out = []
    for m in re.finditer(r"\b[A-Z][\w]*(?:[-\s][A-Z][\w]*)*", text):
        words = m.group().split()
        while words and words[0] in CAP_STOP:
            words = words[1:]
        if words:
            start = m.start() + m.group().index(words[0])
            out.append((start, m.end(), " ".join(words)))
    return out
