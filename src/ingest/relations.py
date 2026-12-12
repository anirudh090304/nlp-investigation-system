"""Rule-based relation extraction (Req. A/C). Typed relations from surface patterns:
owned_by, operated_by, founded_by, acquired, created_from (merger of A and B), backed_by.
Generic subjects ('The ship is owned by...') resolve to the page entity (the page title). Baseline: co-occurrence."""
import re
from ..reasoning.textutil import entity_spans, sentences, MONTHS

NAT = "Italian|Danish|German|Chinese|Taiwanese|Japanese|American|British|French|Egyptian|Israeli|Yemeni|Iranian|Liberian|Swiss|Dutch|Greek"
CAPS = r"[A-Z][\w.&\-]*(?:\s+[A-Z][\w.&\-]*)*"
OBJ = rf"(?:(?:(?:{NAT})\s+)?(?:[a-z][\w\-]*\s+){{0,6}})(?P<o>{CAPS})"
GENERIC = re.compile(r"^\W*(?:the|this|that)\s+(?:ship|vessel|company|firm|carrier|canal|strait|port|group|organi[sz]ation)\b|^\W*(?:it|they)\b", re.I)
CUES = [("owned_by", rf"\bowned by\s+{OBJ}"), ("operated_by", rf"\boperated by\s+{OBJ}"), ("founded_by", rf"\bfounded by\s+{OBJ}"),
        ("acquired", rf"\bacquired\s+(?:(?:an?|the|\d+(?:\.\d+)?%|[a-z]+)\s+){{0,6}}(?P<o>{CAPS})"),
        ("backed_by", rf"(?P<o>{CAPS})\s*-\s*backed\b")]


ABBR = re.compile(r"\b(?:A\.P|Pte|Ltd|Inc|Co|Corp|U\.S|U\.K|St|Mr|Dr|vs|No)\.")


def rel_sentences(text):
    """Sentence split that does not cut after abbreviations such as 'A.P.', 'Pte.', 'Ltd.' (used for relations only)."""
    t = ABBR.sub(lambda m: m.group().replace(".", "\u2024"), text)
    return [x.replace("\u2024", ".") for x in sentences(t)]


def _spans(sentence):
    return [sp for sp in entity_spans(sentence) if sp[2].lower() not in MONTHS]


def page_entity(source):
    return re.sub(r"[_]+", " ", re.sub(r"^wiki_|\.(html|pdf|csv|txt)$|_table\d+", "", source)).strip()


def extract_relations(sentence, page=None):
    spans = _spans(sentence)
    out = []
    first_subject = None
    for rel, pat in CUES:
        for m in re.finditer(pat, sentence):
            obj = m.group("o").strip(" .,")
            cue_pos = m.start()
            before = [s for s in spans if s[1] <= cue_pos and cue_pos - s[1] <= 90]
            if rel == "backed_by":
                subj = next((s[2] for s in spans if s[0] < m.start("o")), page)
            else:
                subj = None
                if before and not GENERIC.match(sentence[: before[0][0]] if before[0][0] else sentence) and not (
                        ")" in sentence[before[-1][1]:cue_pos] or re.search(r"\band (?:is|was|are|were)\b", sentence[before[-1][1]:cue_pos])):
                    subj = before[-1][2]
                if subj is None:
                    subj = first_subject or (page if (GENERIC.match(sentence) or not before or ")" in sentence[before[-1][1]:cue_pos]
                                                      or re.search(r"\band (?:is|was|are|were)\b", sentence[before[-1][1]:cue_pos])) else None)
            if subj and obj and subj.lower() != obj.lower():
                out.append((subj, rel, obj)); first_subject = first_subject or subj
    for m in re.finditer(rf"\bmerger of\s+(?:the\s+)?(?P<a>{CAPS})\s*(?:,[^,]{{0,60}},)?\s*and\s+(?:the\s+)?(?P<b>{CAPS})", sentence):
        subj = page if (GENERIC.match(sentence) or not spans or spans[0][0] > m.start()) else spans[0][2]
        if subj:
            out += [(subj, "created_from", m.group("a").strip(" .,")), (subj, "created_from", m.group("b").strip(" .,"))]
    return out


def cooccurrence(sentence):
    sp = [s[2] for s in _spans(sentence)]
    return [(a, "related_to", b) for i, a in enumerate(sp) for b in sp[i + 1:]]
