"""Rule-based query decomposition (Req. D). No LLM: every rule is a regular expression that can be inspected.

decompose(query) -> dict(
    base       : the question with agreement / operation clauses removed
    subqueries : list of {text, bridge}   (bridge=True: contains a pronoun resolved from earlier evidence)
    ops        : arithmetic operations requested ('pct_change', 'year_diff', 'difference', 'compare')
    agree      : True if the user asks whether sources agree (-> retrieve evidence from several sources)
    rules      : names of the rules that fired (for the report / UI)
)
Rules, in order: agreement clause -> operation cues -> 'larger/smaller than' -> 'between A and B'
                 -> 'X or Y' entity comparison -> conjunction of two questions -> fallback (single query).
"""
import re
from .textutil import entities

WH = r"(?:which|what|who|whom|whose|how(?:\s+many|\s+much)?|when|where|why)"
AUX = r"(?:does|do|did|is|are|was|were|has|have|had|can|could|will|would)"
CMP = r"(?:larger|smaller|bigger|higher|lower|greater|more|less)"
PRON = re.compile(r"\b(it|its|they|their|them)\b", re.I)


def _clean(s):
    return re.sub(r"\s+", " ", s).strip(" ,;?") + "?"


def decompose(query):
    q = query.strip()
    plan = dict(base=q, subqueries=[], ops=[], agree=False, rules=[])

    # 1. "... and do the sources agree (on ...)?"  /  "Do the sources agree on X?"
    m = re.search(r",?\s*(?:and\s+)?do (?:the )?(?:sources|reports|documents|pages) (?:agree|differ|disagree)(?: on [^?]*)?\??$", q, re.I)
    m2 = re.match(r"^do (?:the )?(?:sources|reports|documents|pages) (?:agree|differ|disagree) on (.*)$", q, re.I)
    if m2:
        q, plan["agree"] = m2.group(1), True
        plan["rules"].append("agreement")
    elif m:
        q, plan["agree"] = q[: m.start()], True
        plan["rules"].append("agreement")

    # 2. operation cues (these request arithmetic on the evidence; they are not sub-questions)
    ops = []
    if re.search(r"\bby what percent(?:age)?\b|\bpercent(?:age)? (?:change|fall|drop|decrease|increase|decline)\b", q, re.I):
        ops.append("pct_change")
    if re.search(r"\bhow many years\b", q, re.I):
        ops.append("year_diff")
    if re.search(r"\bby how (?:many|much)\b|\bwhat is the difference\b", q, re.I):
        ops.append("difference")
        q = re.sub(r",\s*(?:and\s+)?by how (?:many|much)[^?]*", "", q, flags=re.I)   # only the trailing clause form
    plan["ops"] = ops
    q = q.strip().rstrip("? ")

    subs = []
    # 3. "A larger or smaller than B"
    m = re.match(rf"^(?:is|are|was|were|does|do|did)?\s*(.+?)\s+{CMP}(?: or {CMP})? than\s+(.+?)\??$", q, re.I)
    if m:
        subs, _ = [m.group(1), m.group(2)], plan["rules"].append("compare_than")
        plan["ops"].append("compare")
    # 4. "between A and B"
    if not subs:
        m = re.search(r"\bbetween (?:the )?(.+?) and (?:the )?(.+?)\??$", q, re.I)
        dated = m and re.search(r"\b\d{4}\b", m.group(0))      # 'between October 2023 and June 2024' is a date range
        if m and not dated and len(m.group(1).split()) >= 2 and len(m.group(2).split()) >= 2:
            subs = [m.group(1), m.group(2)]
            plan["rules"].append("between_A_and_B")
    # 5. "Maersk or MSC"  (two capitalised entities compared on one topic)
    if not subs:
        ent = r"([A-Z][\w\-]*(?:\s[A-Z][\w\-]*)*)"
        m = re.search(rf"\b{ent} or {ent}\b", q)
        if m:
            topic = (q[: m.start()] + q[m.end():]).strip(" ,")
            subs = [f"{topic} {m.group(1)}", f"{topic} {m.group(2)}"]
            plan["rules"].append("entity_or_entity")
            plan["ops"].append("compare") if "compare" not in plan["ops"] else None
    # 6. two questions joined by "and <wh-word>"
    if not subs:
        parts = re.split(rf",?\s+and\s+(?={WH}\b)", q, flags=re.I)
        if len(parts) > 1:
            tail = re.search(rf"\b{AUX}\b.*$", parts[-1], re.I)
            fixed = []
            for p in parts:
                if tail and len(p.split()) <= 5 and not re.search(rf"\b{AUX}\b", p, re.I):   # short fragment only
                    p = p + " " + tail.group(0)       # 'How many extra days' borrows 'does a ship ... incur ...?'
                fixed.append(p)
            subs = fixed
            plan["rules"].append("conjunction")
    if not subs:
        subs = [q]

    sub_objs = []
    for i, s in enumerate(subs):
        s = _clean(s)
        sub_objs.append(dict(text=s, bridge=bool(i > 0 and PRON.search(s))))
    plan["subqueries"] = sub_objs
    plan["base"] = _clean(q)
    return plan


def bridge_terms(prev_query_text, prev_top_sentence):
    """Entities for resolving a pronoun in the NEXT sub-question: those named in the previous question plus the
    first entity in the previous evidence that the question did not mention (the 'bridge' between the two hops)."""
    asked = {e.lower() for e in entities(prev_query_text)}
    new = [e for e in entities(prev_top_sentence) if e.lower() not in asked and e.lower() not in prev_query_text.lower()]
    return list(entities(prev_query_text))[:2] + new[:2]
