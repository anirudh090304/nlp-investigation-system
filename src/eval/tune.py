"""Choose the fusion weights on the DEV split only. Candidate presets are evaluated with the final index
(chunk 128, bge-small, flat). The best preset (mean of MRR and nDCG) is written to src/retrieval/weights.json.
Usage: python -m src.eval.tune"""
import csv, json, os
from .run_eval import load, evaluate, mean
from ..ingest.store import Store
from ..retrieval.hybrid import SearchEngine
from ..retrieval.router import classify_query

T = ("exact", "temporal", "relational", "semantic")
mk = lambda **kw: {t: kw[t] for t in T}
PRESETS = {                                    # (bm25, dense, temporal) per detected query type
    "bm25_only":      mk(exact=(1, 0, 0), temporal=(1, 0, 0), relational=(1, 0, 0), semantic=(1, 0, 0)),
    "equal_rrf":      mk(exact=(1, 1, 0), temporal=(1, 1, 0), relational=(1, 1, 0), semantic=(1, 1, 0)),
    "light_dense":    mk(exact=(1, .25, 0), temporal=(1, .25, 0), relational=(1, .25, 0), semantic=(1, .25, 0)),
    "mid_dense":      mk(exact=(1, .5, 0), temporal=(1, .5, 0), relational=(1, .5, 0), semantic=(1, .5, 0)),
    "router_original": mk(exact=(1.0, .3, 0), temporal=(.6, .5, 1.0), relational=(.7, .8, 0), semantic=(.3, 1.0, 0)),
    "router_bm25_anchored": mk(exact=(1, .1, 0), temporal=(1, .25, .5), relational=(1, .25, 0), semantic=(1, .6, 0)),
    "router_dense_semantic": mk(exact=(1, .1, 0), temporal=(1, .25, .5), relational=(1, .5, 0), semantic=(1, 1.0, 0)),
}

if __name__ == "__main__":
    eng = SearchEngine(Store("data/store.db"), use_dense=True)
    queries = load("dev")
    orig, results = eng.search, []
    for name, wt in PRESETS.items():
        eng.search = lambda q, k=5, mode="auto", _w=wt: orig(q, k, "auto", dict(zip(("bm25", "dense", "temporal"), _w[classify_query(q)])))
        rows = evaluate(eng, queries, "auto", 20)
        r = dict(preset=name, **{k: round(mean(rows, k), 3) for k in ("recall@3", "recall@5", "recall@10", "allhit@5", "mrr", "ndcg")})
        r["score"] = round((r["mrr"] + r["ndcg"]) / 2, 3); results.append(r)
        print(r)
    best = max(results, key=lambda r: (r["score"], r["preset"] == "bm25_only"))
    print("\nSELECTED ON DEV:", best["preset"], "(only 13 dev queries: differences of one query are noise)")
    os.makedirs("results", exist_ok=True)
    with open("results/tune_dev.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0])); w.writeheader(); w.writerows(results)
    json.dump({"preset": best["preset"], "weights": {t: list(v) for t, v in PRESETS[best["preset"]].items()}},
              open("src/retrieval/weights.json", "w"), indent=1)
