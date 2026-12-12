"""Retrieval evaluation against data/eval/queries.jsonl.

Usage:  python -m src.eval.run_eval [--split test|dev|all] [--k 10] [--no-dense]

A chunk is RELEVANT if it contains a gold phrase (src/eval/match.py).
Metrics (answerable queries only; 'unanswerable' queries are scored later by the verifier/abstention):
  Recall@k   fraction of gold evidence GROUPS that have >=1 relevant chunk in the top-k
  AllHit@k   1 if EVERY gold group is covered in the top-k (the multi-hop criterion)
  MRR        1/rank of the first relevant chunk (0 if none in top-k)
  nDCG@10    binary-relevance nDCG; ideal ranking = all relevant chunks of the corpus (max 10)
  latency    mean wall-clock ms per query
"""
import argparse, json, math, time, csv, os
from collections import defaultdict
from .match import chunk_matches
from ..ingest.store import Store
from ..retrieval.hybrid import SearchEngine

MODES = ["bm25", "dense", "temporal", "hybrid", "auto"]


def load(split):
    qs = [json.loads(l) for l in open("data/eval/queries.jsonl", encoding="utf-8")]
    return [q for q in qs if split == "all" or q["split"] == split]


def evaluate(eng, queries, mode, K=10):
    rows = []
    n_rel_corpus = {}
    for q in queries:
        if q["type"] == "unanswerable":
            continue
        groups = q["gold_groups"]
        n_rel_corpus[q["id"]] = sum(any(chunk_matches(m, g) for g in groups) for m in eng.meta.values())
        t0 = time.perf_counter()
        qtype, res = eng.search(q["query"], K, mode)
        ms = (time.perf_counter() - t0) * 1000
        hit_groups_at = lambda k: sum(any(chunk_matches(r, g) for r in res[:k]) for g in groups)
        rel = [int(any(chunk_matches(r, g) for g in groups)) for r in res]
        first = next((i + 1 for i, x in enumerate(rel) if x), None)
        dcg = sum(x / math.log2(i + 2) for i, x in enumerate(rel[:10]))
        ideal = sum(1 / math.log2(i + 2) for i in range(min(K, max(n_rel_corpus[q["id"]], 1))))
        row = dict(id=q["id"], type=q["type"], split=q["split"], routed_as=qtype, mrr=1 / first if first else 0.0,
                   ndcg=dcg / ideal if ideal else 0.0, ms=ms, first_rank=first or 0)
        for k in (1, 3, 5, 10, 20):
            row[f"recall@{k}"] = hit_groups_at(k) / len(groups)
            row[f"allhit@{k}"] = int(hit_groups_at(k) == len(groups))
        rows.append(row)
    return rows


def mean(rows, key):
    return sum(r[key] for r in rows) / len(rows) if rows else 0.0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test")
    ap.add_argument("--k", type=int, default=20)
    ap.add_argument("--no-dense", action="store_true")
    a = ap.parse_args()
    eng = SearchEngine(Store("data/store.db"), use_dense=not a.no_dense)
    queries = load(a.split)
    modes = [m for m in MODES if not (a.no_dense and m == "dense")]
    os.makedirs("results", exist_ok=True)
    summary, by_type = [], []
    for m in modes:
        rows = evaluate(eng, queries, m, a.k)
        with open(f"results/per_query_{a.split}_{m}.jsonl", "w") as f:
            for r in rows: f.write(json.dumps(r) + "\n")
        summary.append(dict(mode=m, n=len(rows), **{k: round(mean(rows, k), 3) for k in
                   ("recall@1", "recall@3", "recall@5", "recall@10", "allhit@5", "mrr", "ndcg", "ms")}))
        groups = defaultdict(list)
        for r in rows: groups[r["type"]].append(r)
        for t, rs in groups.items():
            by_type.append(dict(mode=m, type=t, n=len(rs), **{k: round(mean(rs, k), 3) for k in ("recall@5", "mrr", "ndcg")}))
    for name, data in (("retrieval_summary", summary), ("retrieval_by_type", by_type)):
        with open(f"results/{name}_{a.split}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0])); w.writeheader(); w.writerows(data)
    print(f"\n=== split={a.split}  answerable queries={summary[0]['n']} ===")
    print("| mode | R@1 | R@3 | R@5 | R@10 | AllHit@5 | MRR | nDCG@10 | ms/query |")
    print("|---|---|---|---|---|---|---|---|---|")
    for s in summary:
        print(f"| {s['mode']} | {s['recall@1']} | {s['recall@3']} | {s['recall@5']} | {s['recall@10']} | {s['allhit@5']} | {s['mrr']} | {s['ndcg']} | {s['ms']:.1f} |")
    print("\nPer query type (Recall@5 / MRR):")
    for t in sorted({r['type'] for r in by_type}):
        print(f"  {t:12s}", "  ".join(f"{r['mode']}: {r['recall@5']}/{r['mrr']}" for r in by_type if r['type'] == t))
