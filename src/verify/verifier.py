"""Claim verifier (Req. F). A claim is checked against evidence by FOUR independent mechanisms, not by asking an LLM:
  1. NLI      the fine-tuned cross-encoder scores (evidence window -> claim): entailment / contradiction.
  2. NUMERIC  every number in the claim (with unit) must occur in the evidence (tolerance 3%); every year must occur.
  3. ENTITY   every named entity of the claim must occur in the evidence (punctuation-insensitive).
  4. LEXICAL  share of the claim's content words found in the best evidence window.
Decision:  contradicted | supported | unsupported.
Answer-level: answerability() measures whether the evidence covers the question at all (abstention), and
verify_inference() re-checks arithmetic that the evidence builder computed (inputs must be in the evidence, result recomputed).
The thresholds are tuned on the DEV split only (src/eval/run_verifier_eval.py)."""
import json
import os
import re

from difflib import get_close_matches
from ..reasoning.textutil import (sentences, content_stems, numbers, fact_numbers, years, entities, entity_spans, norm_key,
                                  close, tokens, STOP, stem)

THRESH_PATH = os.path.join(os.path.dirname(__file__), "thresholds.json")
THRESH_PATH_V2 = os.path.join(os.path.dirname(__file__), "thresholds_v2.json")
DEFAULTS = dict(tau_e=0.5, tau_c=0.5, lex=0.6, tau_a=0.5)


def thresh_path(version="v2"):
    return THRESH_PATH_V2 if version == "v2" else THRESH_PATH


def load_thresholds(version="v2"):
    t = dict(DEFAULTS)
    if os.path.exists(thresh_path(version)):
        t.update(json.load(open(thresh_path(version))))
    return t


def windows(texts, size=3):
    out = []
    for t in texts:
        ss = sentences(t) or [t]
        for i in range(len(ss)):
            out.append(" ".join(ss[max(0, i - 1): i + 2]) if size == 3 else ss[i])
    return out


def lexical(claim, window):
    c = content_stems(claim)
    return len(c & content_stems(window)) / max(len(c), 1)


def check_numbers(claim, evidence):
    """Returns (ok, list of claim numbers that are not in the evidence). Bare integers < 100 without unit are ignored
    (dates, counts) - a documented blind spot that the NLI model has to cover."""
    ev = [f for f in fact_numbers(evidence)]
    ev_years, miss = set(years(evidence)), []
    for f in fact_numbers(claim):
        if f["unit"] == "num" and f["value"] < 100 and "." not in f["raw"]:
            continue
        if not any(close(f["value"], g["value"], 0.03) and (f["unit"] == g["unit"] or "num" in (f["unit"], g["unit"])) for g in ev):
            miss.append(f["raw"])
    for y in years(claim):
        if y not in ev_years:
            miss.append(y)
    return not miss, miss


def claim_entities(claim):
    """Named entities of a claim. A plain capitalised FIRST word ('Daily', 'Because') is skipped because it is usually
    not a name; but names with a hyphen, digit or inner capital ('Hapag-Lloyd', 'MSC', 'Al-Jasrah') are always kept.
    Blind spot (documented): a swapped plain first-word entity ('Maersk' -> 'Zim') is left to the NLI model."""
    first = claim.split()[0].strip(",.;:'\"") if claim.split() else ""
    plain_first = bool(re.fullmatch(r"[A-Z][a-z]+(?:'s)?", first))
    return [e for e in entities(claim) if not (plain_first and e.split()[0] == first.replace("'s", "") and " " not in e)]


def _present(entity, ev_key, ev_words):
    """Entity occurs in the evidence: exact (punctuation-insensitive), or every word of it has a close match
    (plural 'Houthis'/'Houthi', spelling 'Mandeb'/'Mandab')."""
    k = norm_key(entity)
    if k in ev_key or (k.endswith("s") and len(k) > 4 and k[:-1] in ev_key):
        return True
    toks = [t for t in tokens(entity) if len(t) >= 3]
    if not toks:
        return False
    for t in toks:
        t0 = t[:-1] if t.endswith("s") and len(t) > 4 else t
        if t0 not in ev_words and not get_close_matches(t0, ev_words, n=1, cutoff=0.8):
            return False
    return True


def check_entities(claim, evidence):
    key, words = norm_key(evidence), set(tokens(evidence))
    miss = [e for e in claim_entities(claim) if len(norm_key(e)) > 2 and not _present(e, key, words)]
    return not miss, miss


CUE = re.compile(r"\b(owned by|operated by|founded by|created by|launched by|claimed by|controlled by)\s+"
                 r"((?:[A-Z][\w.&\-]*)(?:\s+[A-Z][\w.&\-]*)*)")


def _same_entity(a, b):
    ka, kb = norm_key(a), norm_key(b)
    return bool(ka and kb) and (ka in kb or kb in ka or bool(get_close_matches(ka, [kb], n=1, cutoff=0.85)))


def relation_binding(claim, evidence):
    """'X is owned by Y': if the evidence says who owns X, Y must be that entity. Catches owner/operator swaps where
    both names occur in the evidence (e.g. Shoei Kisen Kaisha owns, Evergreen operates)."""
    fails = []
    for m in CUE.finditer(claim):
        cue = m.group(1).lower()
        ev = [x.group(2) for x in CUE.finditer(evidence) if x.group(1).lower() == cue]
        if ev and not any(_same_entity(m.group(2), o) for o in ev):
            fails.append(f"{cue} {m.group(2)} (evidence: {cue} {ev[0]})")
    return not fails, fails


def _bind(text, max_gap):
    """[(value, entity)] : each number bound to the nearest PRECEDING entity within max_gap characters."""
    spans = entity_spans(text)
    out = []
    for f in fact_numbers(text):
        prev = [sp for sp in spans if sp[1] <= f["start"] and f["start"] - sp[1] <= max_gap]
        if prev:
            out.append((f["value"], prev[-1][2]))
    return out


def swap_binding(claim, evidence):
    """Catches role swaps among numbers: claim says 'Maersk 40%, Hapag-Lloyd 60%' while the evidence binds 60% to Maersk
    and 40% to Hapag-Lloyd. Both numbers and both names are present, so presence checks pass; only the binding differs."""
    cb = _bind(claim, 60)
    if len({e.lower() for _, e in cb}) < 2:
        return True, []
    eb = _bind(evidence, 80)
    swapped = []
    for v, e in cb:
        bound = [x for w, x in eb if close(v, w, 0.03)]
        others = [o for _, o in cb if not _same_entity(o, e)]
        if bound and not any(_same_entity(e, x) for x in bound) and any(_same_entity(o, x) for o in others for x in bound):
            swapped.append(f"{e}~{v:g}")
    return len(swapped) < 2, swapped


def union_premise(claim, texts, max_words=170, top=6):
    """The sentences that best overlap the claim, in document order: lets a claim that joins two passages be judged
    against BOTH facts at once (a single 3-sentence window holds only one of them)."""
    ss = []
    for t in texts:
        ss += [x for x in (sentences(t) or [t])]
    ss = list(dict.fromkeys(ss))
    scored = sorted(range(len(ss)), key=lambda i: -lexical(claim, ss[i]))[:top]
    out, n = [], 0
    for i in sorted(scored):
        w = len(ss[i].split())
        if n + w > max_words:
            continue
        out.append(ss[i]); n += w
    return " ".join(out)


def strip_missing_years(claim, premise):
    """Years of the claim that the premise lacks are removed for ONE extra NLI pass (the year may only be in a heading);
    check_numbers still demands that the year occurs somewhere in the evidence context."""
    ys = [y for y in years(claim) if y not in premise]
    if not ys:
        return None
    out = claim
    for y in ys:
        out = re.sub(rf"\s*\b{y}\b", "", out)
    return re.sub(r"\s+([,.])", r"\1", out)


class Verifier:
    def __init__(self, nli=None, thresholds=None, checks=("nli", "numeric", "entity", "binding"), version="v2"):
        self.nli, self.checks, self.version = nli, tuple(checks), version
        self.t = thresholds or load_thresholds(version)

    def scores(self, claim, evidence_texts, context="", top=3):
        """All raw scores for one claim. `context` = extra text (page names, section headings) used only for the
        number / year / entity checks, never as NLI premise."""
        if self.version == "v1":
            return self._scores_v1(claim, evidence_texts, top)
        ev = " ".join(evidence_texts)
        evc = ev + " " + context
        num_ok, num_miss = check_numbers(claim, evc)
        ent_ok, ent_miss = check_entities(claim, evc)
        rel_ok, rel_f = relation_binding(claim, ev)
        sw_ok, sw_f = swap_binding(claim, ev)
        ws = windows(evidence_texts)
        ranked = sorted(ws, key=lambda w: -lexical(claim, w))[:top] if ws else []
        uni = union_premise(claim, evidence_texts)
        cands = ranked + ([uni] if uni else [])
        e = c = 0.0
        best = uni or (ranked[0] if ranked else "")
        if self.nli is not None and "nli" in self.checks and cands:
            pairs = []
            for p in cands:
                pairs.append((p, claim))
                alt = strip_missing_years(claim, p)
                if alt:
                    pairs.append((p, alt))
            ps = self.nli.probs(pairs)
            e = max(x["entailment"] for x in ps)
            uni_ps = [x for (p, _), x in zip(pairs, ps) if p == uni] or ps
            c = max(uni_ps, key=lambda x: x["entailment"])["contradiction"]     # contradiction judged on the union premise
            best = pairs[max(range(len(ps)), key=lambda i: ps[i]["entailment"])][0]
        return dict(entail=e, contra=c, lex=lexical(claim, best) if best else 0.0, numeric_ok=num_ok,
                    missing_numbers=num_miss, entity_ok=ent_ok, missing_entities=ent_miss,
                    binding_ok=rel_ok and sw_ok, binding_fail=rel_f + sw_f, premise=best)

    def _scores_v1(self, claim, evidence_texts, top=3):
        ws = windows(evidence_texts)
        ranked = sorted(ws, key=lambda w: -lexical(claim, w))[:top] if ws else []
        ev = " ".join(evidence_texts)
        num_ok, num_miss = check_numbers(claim, ev)
        ent_ok, ent_miss = check_entities(claim, ev)
        e = c = 0.0
        best = ranked[0] if ranked else ""
        if self.nli is not None and "nli" in self.checks and ranked:
            ps = self.nli.probs([(w, claim) for w in ranked])
            e, c = max(p["entailment"] for p in ps), max(p["contradiction"] for p in ps)
            best = ranked[max(range(len(ps)), key=lambda i: ps[i]["entailment"])]
        return dict(entail=e, contra=c, lex=lexical(claim, best) if ranked else 0.0, numeric_ok=num_ok,
                    missing_numbers=num_miss, entity_ok=ent_ok, missing_entities=ent_miss, binding_ok=True,
                    binding_fail=[], premise=best)

    def decide(self, s):
        t, ch = self.t, self.checks
        rules_ok = ((s["numeric_ok"] or "numeric" not in ch) and (s["entity_ok"] or "entity" not in ch)
                    and (s.get("binding_ok", True) or "binding" not in ch))
        if "nli" in ch:
            if s["contra"] >= t["tau_c"] and s["entail"] < t["tau_e"]:
                return "contradicted"
            if s["entail"] >= t["tau_e"] and rules_ok:
                return "supported"
            return "unsupported"
        # rules-only ablation: lexical overlap decides whether the evidence is about the claim
        if s["lex"] >= t["lex"]:
            return "supported" if rules_ok else "contradicted"
        return "unsupported"

    def verify(self, claim, evidence_texts, context=""):
        s = self.scores(claim, evidence_texts, context)
        return dict(claim=claim, label=self.decide(s), **s)

    def verify_inference(self, inf, evidence_texts):
        """Arithmetic inference: every input number must be in the evidence AND the result must recompute."""
        ev = " ".join(evidence_texts)
        ok_in = all(any(close(v, g["value"], 0.03) for g in numbers(ev)) or (u == "year" and str(int(v)) in ev)
                    for v, u, _ in inf["inputs"])
        vals = [v for v, _, _ in inf["inputs"]]
        re_ok = True
        if inf["op"] == "pct_change":
            re_ok = close(abs(vals[0] - vals[1]) / vals[0] * 100, inf["value"], 0.02)
        elif inf["op"] == "year_diff":
            re_ok = abs(vals[0] - vals[1]) == inf["value"]
        elif inf["op"] in ("difference", "compare"):
            re_ok = close(abs(vals[0] - vals[1]), inf["value"], 0.02)
        return dict(claim=inf["statement"], label="supported" if (ok_in and re_ok) else "unsupported",
                    inputs_in_evidence=ok_in, recomputes=re_ok)


ASKS_QUANTITY = re.compile(r"\bhow (?:many|much)\b|\bwhat (?:percentage|share|rate|toll|price|cost|profit|revenue)\b", re.I)


def answerability(engine, query, evidence_texts):
    """Abstention signal: IDF-weighted share of the question's content words that occur together in the BEST 3-sentence
    window of the retrieved evidence. If the question asks for a quantity ('how many', 'what rate'), a window without
    any number is penalised (x0.7): the words may exist while the requested quantity does not.
    Computed on the top-k passages only, so retrieving deeper cannot raise the score by chance."""
    from ..reasoning.evidence import coverage
    ws = windows(evidence_texts)
    asks = bool(ASKS_QUANTITY.search(query))
    best = 0.0
    for w in ws:
        c = coverage(engine, query, w)
        if asks and not fact_numbers(w):
            c *= 0.7
        best = max(best, c)
    return best
