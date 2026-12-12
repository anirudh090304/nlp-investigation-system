"""Diagnose one query: python -m src.eval.debug_query T11
Shows the decomposition, the ranking of every sub-question, the whole-question ranking and the merged evidence, and marks
(**GOLD**) every chunk that contains gold evidence. Use it to explain why multi-step lost or won on a query."""
import sys
from .common import load_engine, read_jsonl
from .match import chunk_matches
from ..reasoning.multistep import MultiStep

qid = sys.argv[1]
q = next(x for x in read_jsonl("data/eval/queries.jsonl") if x["id"] == qid)
eng = load_engine(); ms = MultiStep(eng)
flag = lambda r: "**GOLD** " if any(chunk_matches(r, g) for g in q["gold_groups"]) else ""
show = lambda rs, n=6: [print(f"   {i+1}. {flag(r)}{r['source']} ({r['location']}): {r['text'][:110]}...") for i, r in enumerate(rs[:n])]
ret = ms.retrieve(q["query"], 5)
print(f"{qid}: {q['query']}\nplan rules: {ret['plan']['rules']} ops: {ret['plan']['ops']} agree: {ret['plan']['agree']}")
for s in ret["subs"]:
    print(f"\nSUB-QUESTION  '{s['text']}'\n  searched as: '{s['searched']}'"); show(s["results"])
print("\nWHOLE QUESTION (single pass)"); show(eng.search(q["query"], 10, "auto")[1])
print(f"\nMERGED (k={len(ret['merged'])})"); show(ret["merged"], 10)
print("\ngold evidence:", [[g['phrase'] for g in grp] for grp in q["gold_groups"]])
