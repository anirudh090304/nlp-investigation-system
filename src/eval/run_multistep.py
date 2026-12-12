"""Requirement D evidence: does multi-step retrieval help, and does the answer need COMBINED evidence?
Usage: python -m src.eval.run_multistep [--split test] [--no-dense]
Reports (answerable queries):
  1. AllHit@k / Recall@k, single-pass vs multi-step, at the SAME evidence budget (k = chunks returned by multi-step).
  2. 'single-passage sufficiency': share of multi-hop queries for which ONE chunk of the corpus contains all gold evidence.
  3. Inference correctness on queries with a gold calculation (queries.jsonl field 'calc')."""
import argparse, csv, os, re
from collections import defaultdict
from .common import load_engine, read_jsonl
from .match import chunk_matches
from ..reasoning.multistep import MultiStep
from ..reasoning.evidence import build_report
from ..reasoning.decompose import decompose


def allhit(res, q):
    return all(any(chunk_matches(r, g) for r in res) for g in q["gold_groups"])


def recall(res, q):
    return sum(any(chunk_matches(r, g) for r in res) for g in q["gold_groups"]) / len(q["gold_groups"])


def gold_value(calc):
    v = eval(calc, {"__builtins__": {}}, {})          # calc strings are plain arithmetic written by the author
    return v


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--split", default="test"); ap.add_argument("--no-dense", action="store_true")
    ap.add_argument("--k", type=int, default=5); a = ap.parse_args()
    eng = load_engine(not a.no_dense); ms = MultiStep(eng)
    qs = [q for q in read_jsonl("data/eval/queries.jsonl") if q["type"] != "unanswerable" and (a.split == "all" or q["split"] == a.split)]
    rows, by = [], defaultdict(list)
    for q in qs:
        plan = decompose(q["query"]); dec = len(plan["subqueries"]) > 1 or plan["agree"]
        multi = ms.retrieve(q["query"], a.k)["merged"]
        single = ms.single_pass(q["query"], len(multi))                      # equal evidence budget
        r = dict(id=q["id"], type=q["type"], decomposed=int(dec), k=len(multi), single_allhit=int(allhit(single, q)),
                 multi_allhit=int(allhit(multi, q)), single_recall=recall(single, q), multi_recall=recall(multi, q))
        rows.append(r); by[("decomposed" if dec else "not decomposed")].append(r); by["all"].append(r)
    print(f"\n=== multi-step vs single-pass, split={a.split}, equal evidence budget ===")
    print("| group | n | single AllHit | multi AllHit | single Recall | multi Recall |\n|---|---|---|---|---|---|")
    for g, rs in by.items():
        m = lambda k: sum(x[k] for x in rs) / len(rs)
        print(f"| {g} | {len(rs)} | {m('single_allhit'):.3f} | {m('multi_allhit'):.3f} | {m('single_recall'):.3f} | {m('multi_recall'):.3f} |")
    mh = [q for q in qs if q["type"] == "multihop" and len(q["gold_groups"]) > 1]
    single_ok = sum(any(all(chunk_matches(m, g) for g in q["gold_groups"]) for m in eng.meta.values()) for q in mh)
    print(f"\nmulti-hop queries needing >1 chunk (no single chunk holds all gold evidence): {len(mh) - single_ok}/{len(mh)}")
    print("\n=== inference correctness (queries with a gold calculation) ===")
    ok = wrong = none = 0
    for q in [q for q in qs if q.get("calc")]:
        rep = build_report(eng, q["query"], ms.retrieve(q["query"], a.k))
        exp = gold_value(q["calc"]); vals = [i["value"] for i in rep["inferences"]]
        good = any(abs(v - exp) <= 0.02 * abs(exp) or abs(v - exp * 100) <= 0.02 * abs(exp * 100) for v in vals)
        ok += good; wrong += (bool(vals) and not good); none += (not vals)
        print(f"  {q['id']}: gold {exp:g} | system {vals or 'no inference (reported as missing)'} -> {'OK' if good else 'WRONG' if vals else 'abstained'}")
    print(f"  correct {ok}, wrong {wrong}, no inference {none}")
    os.makedirs("results", exist_ok=True)
    with open(f"results/multistep_{a.split}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
