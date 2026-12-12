"""Lists retrieval failures of the final system on a split, for the failure analysis (>=10 real failures, categorised by hand).
Usage: python -m src.eval.failures [--split test] [--mode auto]  ->  results/failure_candidates.md"""
import argparse, json
from .run_eval import load
from .match import chunk_matches, norm
from ..ingest.store import Store
from ..retrieval.hybrid import SearchEngine

ap = argparse.ArgumentParser(); ap.add_argument("--split", default="test"); ap.add_argument("--mode", default="auto")
a = ap.parse_args()
eng = SearchEngine(Store("data/store.db"), use_dense=True)
out = [f"# Retrieval failure candidates ({a.split}, mode={a.mode})\n"]
n = 0
for q in load(a.split):
    if q["type"] == "unanswerable":
        continue
    _, res = eng.search(q["query"], 5, a.mode)
    missing = [g for g in q["gold_groups"] if not any(chunk_matches(r, g) for r in res)]
    if not missing:
        continue
    n += 1
    out.append(f"## {q['id']} ({q['type']}): {q['query']}\n- reference answer: {q['answer']}\n- gold evidence NOT in top-5: "
               + "; ".join(f"`{g[0]['phrase']}` [{g[0]['doc']}]" for g in missing))
    for i, r in enumerate(res[:3], 1):
        out.append(f"- top{i}: {r['source'].split(chr(92))[-1]} ({r['location']}): {r['text'][:200]}...")
    out.append("- CATEGORY (fill in by hand): \n")
open("results/failure_candidates.md", "w", encoding="utf-8").write("\n".join(out))
print(n, "failing queries written to results/failure_candidates.md")
