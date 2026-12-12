"""Requirement G: resource-constrained optimisation grid, run on the DEV split only (the test split is never tuned on).

For every chunk size it builds a separate index (data/grid/store_<size>.db) and reports:
  coverage   share of queries whose gold phrase still lies inside ONE chunk (small chunks can cut evidence in two)
  BM25-only, then for each embedding model x index type: dense-only and hybrid quality, index build time,
  per-query latency and the memory of the embedding matrix.
Also tunes the weight of the dense retriever inside the fusion (hybrid) on the dev split.

Usage:  python -m src.eval.grid [--chunk-sizes 128 256 512] [--models minilm bge-small] [--large] [--no-dense]
"""
import argparse, contextlib, csv, io, os, time
from .run_eval import load, evaluate, mean
from .match import chunk_matches
from ..ingest.pipeline import ingest_folder
from ..retrieval.hybrid import SearchEngine

MODELS = {"minilm": "sentence-transformers/all-MiniLM-L6-v2", "bge-small": "BAAI/bge-small-en-v1.5",
          "bge-base": "BAAI/bge-base-en-v1.5"}
KEYS = ("recall@3", "recall@5", "recall@10", "recall@20", "allhit@5", "mrr", "ndcg", "ms")


def summarise(rows):
    return {k: round(mean(rows, k), 3) for k in KEYS}


def coverage(eng, queries):
    ans = [q for q in queries if q["type"] != "unanswerable"]
    ok = sum(all(any(chunk_matches(m, g) for m in eng.meta.values()) for g in q["gold_groups"]) for q in ans)
    return round(ok / len(ans), 3)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    ap.add_argument("--chunk-sizes", type=int, nargs="+", default=[128, 256, 512])
    ap.add_argument("--models", nargs="+", default=["minilm", "bge-small"])
    ap.add_argument("--large", action="store_true", help="also test bge-base (slower, bigger)")
    ap.add_argument("--no-dense", action="store_true")
    a = ap.parse_args()
    models = a.models + (["bge-base"] if a.large else [])
    queries = load(a.split)
    os.makedirs("data/grid", exist_ok=True)
    out = []

    def record(**kw):
        out.append(kw)
        print("  ", {k: v for k, v in kw.items() if k in ("chunk", "model", "index", "mode", "recall@5", "mrr", "ndcg", "ms", "build_s", "mem_mb")})

    for cs in a.chunk_sizes:
        db = f"data/grid/store_{cs}.db"
        with contextlib.redirect_stdout(io.StringIO()):
            store = ingest_folder("data/raw", db, chunk_size=cs, overlap=cs // 8)
        eng = SearchEngine(store, use_dense=False)
        cov = coverage(eng, queries)
        print(f"\n== chunk size {cs}: {len(eng.meta)} chunks, evidence coverage {cov}")
        record(chunk=cs, model="-", index="-", mode="bm25", chunks=len(eng.meta), coverage=cov,
               **summarise(evaluate(eng, queries, "bm25", 20)))
        if a.no_dense:
            continue
        for mname in models:
            for index in ("flat", "hnsw"):
                t0 = time.perf_counter()
                e = SearchEngine(store, use_dense=True, dense_kwargs=dict(
                    model_name=MODELS[mname], index_type=index, cache_dir=f"data/grid/cache_{cs}"))
                build = round(time.perf_counter() - t0, 1)
                dim = e.dense.cache[next(iter(e.dense.cache))].shape[0]
                mem = round(len(e.meta) * dim * 4 / 1e6, 2)
                for mode in ("dense", "hybrid"):
                    record(chunk=cs, model=mname, index=index, mode=mode, chunks=len(e.meta), coverage=cov,
                           build_s=build, mem_mb=mem, **summarise(evaluate(e, queries, mode, 20)))
                if mname == a.models[0] and index == "flat":      # fusion-weight tuning (dev only)
                    for wd in (0.0, 0.1, 0.25, 0.5, 1.0):
                        orig = e.search
                        e.search = lambda q, k=5, mode="auto", _w=wd: orig(q, k, "hybrid", {"bm25": 1.0, "dense": _w, "temporal": 0})
                        record(chunk=cs, model=mname, index=index, mode=f"hybrid(w_dense={wd})", chunks=len(e.meta),
                               coverage=cov, **summarise(evaluate(e, queries, "hybrid", 20)))
                        e.search = orig
    os.makedirs("results", exist_ok=True)
    fields = sorted({k for r in out for k in r}, key=lambda k: (k not in ("chunk", "model", "index", "mode"), k))
    with open(f"results/grid_{a.split}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(out)
    print(f"\nSaved results/grid_{a.split}.csv  ({len(out)} rows)")
