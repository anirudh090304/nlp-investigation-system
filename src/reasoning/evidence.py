"""Evidence report (Req. E): supported facts, conflicting evidence, inferences, missing information, uncertainty.

Everything is rule-based and traceable to a source sentence:
 * SUPPORTED FACTS  sentences of the retrieved evidence that cover the question terms (IDF-weighted coverage).
 * CONFLICTS        pairs of sentences about the same topic with different numbers for the same unit. A rule layer
                    first checks whether the pair differs in PERIOD (years/months), SCOPE (terminology such as
                    'sea trade' vs 'maritime trade volume', route, vessel type) or is a RESTATEMENT inside one
                    source. Only when none of these explains the difference is it a candidate GENUINE contradiction,
                    which the NLI model must then confirm.
 * INFERENCES       arithmetic over two supported numbers (percentage change, difference, year gap), with the formula
                    and both inputs shown. Never mixed with the supported facts.
 * MISSING          sub-questions or query terms for which the evidence has nothing.
"""
import re
from itertools import combinations
from .textutil import (sentences, content_stems, stem, tokens, STOP, fact_numbers, years, months, close, entities,
                       norm_key)

FACT_MIN_COVERAGE = 0.34
SCOPE_TERMS = ["sea trade", "maritime trade", "seaborne", "global trade", "world trade", "container", "bulk",
               "tanker", "one way", "one-way", "round trip", "round-trip", "per ship", "per day", "per year",
               "annual", "daily", "median", "average", "nautical", "pre-war", "per cent of", "share of",
               "red sea", "suez", "bab", "cape", "panama", "shenzhen", "rotterdam", "northbound", "southbound"]
ACTIONS = ("open", "found", "began", "begin", "start", "clos", "launch", "establish", "creat", "complet", "built", "construct", "merg", "acquir")
PERIOD_WORDS = ["as of", "by february", "by january", "pre-war", "since", "until", "previous year", "quarter"]


def idf_weight(engine, tok):
    return max(engine.bm25.idf(tok), 0.1)


def coverage(engine, query, text, source=""):
    """IDF-weighted fraction of the query's content terms that appear in `text` (after light stemming)."""
    qt = [t for t in tokens(query) if t not in STOP]
    if not qt:
        return 0.0
    have = content_stems(text)
    w = {t: idf_weight(engine, t) for t in qt}
    c = sum(w[t] for t in qt if stem(t) in have) / sum(w.values())
    ents = [norm_key(e) for e in entities(query) if len(norm_key(e)) > 2]
    if ents and not any(e in norm_key(text + " " + source) for e in ents):   # page title counts ('It is the largest...' on the MSC page)
        c *= 0.75                       # a sentence that names none of the question's entities is weaker evidence
    return c


def _sentence_pool(retrieval):
    out, seen = [], set()
    for r in retrieval["merged"]:
        for s in sentences(r["text"]):
            if norm_key(s) in seen:                      # overlapping chunks repeat sentences
                continue
            seen.add(norm_key(s))
            out.append(dict(text=s, source=r["source"], location=r["location"], chunk_id=r["chunk_id"],
                            sub=r.get("from_sub", 0)))
    return out


def _scope(text):
    low = text.lower()
    return {t for t in SCOPE_TERMS if t in low}


def classify_pair(a, b, nli=None, tau_c=0.5):
    """Rule layer: why do two sentences carry different numbers? Returns (label, explanation, nli_contradiction)."""
    ya, yb = set(years(a["text"])), set(years(b["text"]))
    ma, mb = set(months(a["text"])), set(months(b["text"]))
    sa, sb = _scope(a["text"]), _scope(b["text"])
    pa = any(w in a["text"].lower() for w in PERIOD_WORDS) != any(w in b["text"].lower() for w in PERIOD_WORDS)
    c = None
    if a["source"] == b["source"] and a["chunk_id"] != b["chunk_id"] and not (ya ^ yb) and not (sa ^ sb):
        label, why = "restated_within_source", "same source gives two values (restated or updated over time)"
    elif (ya and yb and ya != yb) or (ma and mb and ma != mb) or pa:
        label, why = "period_difference", f"different reporting period (years {sorted(ya)} vs {sorted(yb)}, cut-off wording differs)"
    elif sa ^ sb:
        label, why = "scope_difference", f"different scope/terminology: {sorted(sa ^ sb)}"
    else:
        label, why = "possible_contradiction", "same unit, period and scope but different values"
        if nli is not None:
            p1 = nli.probs([(a["text"], b["text"])])[0]["contradiction"]
            p2 = nli.probs([(b["text"], a["text"])])[0]["contradiction"]
            c = max(p1, p2)
            label = "genuine_contradiction" if c >= tau_c else "unresolved"
            why += f"; NLI contradiction probability {c:.2f}"
    return label, why, c


def find_conflicts(engine, query, pool, nli=None, tau_c=0.5, max_pairs=5):
    cand = [s for s in pool if fact_numbers(s["text"])]
    pairs = []
    for a, b in combinations(cand, 2):
        if a["chunk_id"] == b["chunk_id"] and a["text"] == b["text"]:
            continue
        shared = content_stems(a["text"]) & content_stems(b["text"]) - {stem(str(i)) for i in range(3000)}
        union = content_stems(a["text"]) | content_stems(b["text"])
        topic = len(shared) / max(len(union), 1)
        if len(shared) < 3 or topic < 0.12:
            continue
        ea = {norm_key(e) for e in entities(a["text"]) if len(norm_key(e)) > 2}
        eb = {norm_key(e) for e in entities(b["text"]) if len(norm_key(e)) > 2}
        ea |= {e for e in eb if e in norm_key(a["source"])}      # entity named only by the page title
        eb |= {e for e in ea if e in norm_key(b["source"])}
        if not (ea & eb):                                # the two sentences must name a common entity
            continue
        # relevance to the question: both sentences must cover part of it
        if min(coverage(engine, query, a["text"], a["source"]), coverage(engine, query, b["text"], b["source"])) < 0.2:
            continue
        for fa in fact_numbers(a["text"]):
            for fb in fact_numbers(b["text"]):
                if fa["unit"] == fb["unit"] and fa["unit"] != "num" and _role(a["text"], fa) == _role(b["text"], fb):
                    pairs.append((topic, a, b, fa, fb))
    pairs.sort(key=lambda x: -x[0])
    out, used = [], set()
    for topic, a, b, fa, fb in pairs:
        key = (a["text"], b["text"])
        if key in used or len(out) >= max_pairs:
            continue
        used.add(key)
        if close(fa["value"], fb["value"], 0.03):
            out.append(dict(label="consistent", why="same value in both sources", a=a, b=b, va=fa["raw"], vb=fb["raw"], nli=None))
        else:
            label, why, c = classify_pair(a, b, nli, tau_c)
            out.append(dict(label=label, why=why, a=a, b=b, va=fa["raw"], vb=fb["raw"], nli=c))
    return out


# ---------------------------------------------------------------- inferences
OLD = re.compile(r"(?:from|down from|up from|compared with|versus)\s+(?:about |around |roughly |approximately |some )?\$?\s*$", re.I)
NEW = re.compile(r"(?:to|declined to|fell to|dropped to|rose to|reached)\s+(?:about |around |roughly |approximately |some )?\$?\s*$", re.I)


def _role(sentence, f):
    before = sentence[max(0, f["start"] - 40): f["start"]]
    if OLD.search(before):
        return "old"
    if NEW.search(before):
        return "new"
    return None


def _nearest_year(sentence, anchors):
    best, bd = None, 10 ** 9
    low = sentence.lower()
    pos = [m.start() for a in anchors for m in re.finditer(re.escape(a), low)]
    for m in re.finditer(r"\b(1[89]\d\d|20\d\d)\b", sentence):
        d = min([abs(m.start() - p) for p in pos] or [0])
        if d < bd:
            best, bd = int(m.group()), d
    return best


def _best_for(engine, text, pool):
    ranked = sorted(pool, key=lambda s: -coverage(engine, text, s["text"], s["source"]))
    return ranked[0] if ranked else None


def infer(engine, plan, pool):
    """Arithmetic over supported numbers. Each inference lists its inputs so it can be re-checked by the verifier."""
    out, missing = [], []
    subs = [s["text"] for s in plan["subqueries"]]
    for op in plan["ops"]:
        if op == "pct_change":
            olds, news = [], []
            for s in pool:
                for f in fact_numbers(s["text"]):
                    r = _role(s["text"], f)
                    (olds if r == "old" else news if r == "new" else []).append((f, s)) if r else None
            done = False
            for (fo, so) in olds:
                for (fn, sn) in news:
                    if fo["unit"] == fn["unit"] and fo["value"] > 0:
                        pct = (fo["value"] - fn["value"]) / fo["value"] * 100
                        out.append(dict(op=op, statement=f"change from {fo['raw']} to {fn['raw']} = {pct:.1f}% ({'fall' if pct > 0 else 'rise'})",
                                        formula="(old - new) / old * 100", value=round(abs(pct), 1),
                                        inputs=[(fo["value"], fo["unit"], so), (fn["value"], fn["unit"], sn)]))
                        done = True
                        break
                if done:
                    break
            if not done:
                missing.append("could not compute the percentage change: no 'from X' and 'to Y' pair of numbers found in the evidence")
        elif op == "year_diff" and len(subs) >= 2:
            ys = []
            for t in subs[:2]:
                acts = [stem(x) for x in tokens(t) if any(x.startswith(a) for a in ACTIONS)]
                pick = None
                if acts:                                   # the year must sit next to the ACTION word (opening, founded...)
                    ents = [norm_key(e) for e in entities(t) if len(norm_key(e)) > 2]
                    ok_pool = [x for x in pool if years(x["text"]) and
                               (not ents or any(e in norm_key(x["text"] + " " + x["source"]) for e in ents))]
                    for sent in sorted(ok_pool, key=lambda x: -coverage(engine, t, x["text"], x["source"])):
                        low, best, bd = sent["text"].lower(), None, 10 ** 9
                        for m in re.finditer(r"\b(1[89]\d\d|20\d\d)\b", sent["text"]):
                            for a in acts:
                                for am in re.finditer(re.escape(a), low):
                                    gap = m.start() - am.end()           # year AFTER the action word ('opened ... in 1914') wins
                                    d = gap if 0 <= gap <= 40 else 100 + abs(gap)
                                    if d < bd:
                                        best, bd = int(m.group()), d
                        if best is not None and bd <= 140:
                            pick = (best, sent)
                            break
                ys.append(pick or (None, None))
            if all(y for y, _ in ys) and ys[0][1]["text"] == ys[1][1]["text"]:
                missing.append("could not compute the year gap: both sub-answers resolved to the same sentence")
            elif all(y for y, _ in ys):
                d = abs(ys[0][0] - ys[1][0])
                out.append(dict(op=op, statement=f"{max(ys[0][0], ys[1][0])} - {min(ys[0][0], ys[1][0])} = {d} years",
                                formula="later year - earlier year", value=d,
                                inputs=[(float(y), "year", s) for y, s in ys]))
            else:
                missing.append("could not compute the year gap: no year next to the action word (opening, founding...) in one of the sub-answers")
        elif op in ("difference", "compare") and len(subs) >= 2:
            vals = []
            for t in subs[:2]:
                s = _best_for(engine, t, pool)
                nums = [f for f in fact_numbers(s["text"])] if s else []
                pct = [f for f in nums if f["unit"] == "pct"]
                cands = pct or nums
                ents = [e.lower() for e in entities(t)]
                pos = [m.start() for e in ents for m in re.finditer(re.escape(e), s["text"].lower())] if s else []
                if cands and pos:
                    cands = sorted(cands, key=lambda f: min(abs(f["start"] - p) for p in pos))
                vals.append((cands[0] if cands else None, s))
            if all(v for v, _ in vals) and vals[0][1]["text"] == vals[1][1]["text"]:
                missing.append("both sub-questions resolved to the same sentence, so the two quantities could not be separated")
            elif all(v for v, _ in vals) and vals[0][0]["unit"] == vals[1][0]["unit"]:
                a, b = vals[0][0], vals[1][0]
                out.append(dict(op=op, statement=f"{a['raw']} vs {b['raw']}: difference {abs(a['value'] - b['value']):g} ({a['unit']})",
                                formula="|a - b|", value=round(abs(a["value"] - b["value"]), 3),
                                inputs=[(a["value"], a["unit"], vals[0][1]), (b["value"], b["unit"], vals[1][1])]))
            elif op == "difference":
                missing.append("could not compute the difference: the two sub-answers have no comparable numbers")
    return out, missing


# ---------------------------------------------------------------- report
def build_report(engine, query, retrieval, nli=None, tau_c=0.5):
    plan, pool = retrieval["plan"], _sentence_pool(retrieval)
    facts, missing = [], []
    for i, sq in enumerate(plan["subqueries"]):
        ranked = sorted(((coverage(engine, sq["text"], s["text"], s["source"]), s) for s in pool), key=lambda x: -x[0])
        picked = [(c, s) for c, s in ranked[:2] if c >= FACT_MIN_COVERAGE]
        if not picked:
            missing.append(f"nothing in the retrieved evidence addresses: \"{sq['text']}\"")
        for c, s in picked:
            if not any(f["text"] == s["text"] for f in facts):
                facts.append(dict(text=s["text"], source=s["source"], location=s["location"], sub=i, coverage=round(c, 2)))
    if plan["agree"]:                                            # one best sentence per distinct source
        seen = {f["source"] for f in facts}
        for c, s in sorted(((coverage(engine, plan["base"], s["text"], s["source"]), s) for s in pool), key=lambda x: -x[0]):
            if c >= FACT_MIN_COVERAGE and s["source"] not in seen and len(seen) < 3:
                seen.add(s["source"])
                facts.append(dict(text=s["text"], source=s["source"], location=s["location"], sub=0, coverage=round(c, 2)))
    conflicts = find_conflicts(engine, plan["base"], pool, nli, tau_c) if (plan["agree"] or len(plan["subqueries"]) == 1) else []
    inferences, m2 = infer(engine, plan, pool)
    missing += m2
    all_text = " ".join(s["text"] + " " + s["source"] for s in pool)
    for e in entities(plan["base"]):
        if norm_key(e) and norm_key(e) not in norm_key(all_text):
            missing.append(f"term not found in any retrieved passage: {e}")
    for y in years(plan["base"]):
        if y not in all_text:
            missing.append(f"year not found in any retrieved passage: {y}")
    if plan["agree"] and len({f["source"] for f in facts}) < 2:
        missing.append("only one source supports this question, so agreement between sources cannot be assessed")
    covs = [f["coverage"] for f in facts] or [0.0]
    conf = sum(covs) / len(covs) * (0.6 if missing else 1.0)
    return dict(query=query, plan=plan, facts=facts, conflicts=conflicts, inferences=inferences, missing=missing,
                confidence=round(conf, 2), confidence_label="high" if conf >= 0.7 else "medium" if conf >= 0.45 else "low")


def render(rep):
    L = [f"### Question\n{rep['query']}"]
    if len(rep["plan"]["subqueries"]) > 1:
        L.append("**Decomposed into:** " + " | ".join(s["text"] for s in rep["plan"]["subqueries"]))
    L.append("\n### Supported facts")
    L += [f"- {f['text']}  _[{f['source']}, {f['location']}]_" for f in rep["facts"]] or ["- (none)"]
    L.append("\n### Conflicting / comparable evidence")
    for c in rep["conflicts"]:
        L.append(f"- **{c['label']}**: {c['va']} vs {c['vb']} - {c['why']}\n    - A: {c['a']['text'][:200]} _[{c['a']['source']}]_\n    - B: {c['b']['text'][:200]} _[{c['b']['source']}]_")
    if not rep["conflicts"]:
        L.append("- none detected")
    L.append("\n### Inferences (computed, not stated in a source)")
    L += [f"- {i['statement']}  _(formula: {i['formula']})_" for i in rep["inferences"]] or ["- none"]
    L.append("\n### Missing information")
    L += [f"- {m}" for m in rep["missing"]] or ["- none identified"]
    L.append(f"\n### Uncertainty\nconfidence {rep['confidence']} ({rep['confidence_label']}) - heuristic: evidence coverage, reduced when information is missing")
    return "\n".join(L)
