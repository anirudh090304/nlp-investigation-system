"""Usage: python -m src.search_cli "your question" [--mode auto|bm25|dense|temporal|hybrid] [--k 5] [--no-dense]"""
import argparse
from .ingest.store import Store
from .retrieval.hybrid import SearchEngine

ap = argparse.ArgumentParser()
ap.add_argument("query")
ap.add_argument("--mode", default="auto")
ap.add_argument("--k", type=int, default=5)
ap.add_argument("--no-dense", action="store_true")
a = ap.parse_args()
eng = SearchEngine(Store("data/store.db"), use_dense=not a.no_dense)
qtype, res = eng.search(a.query, a.k, a.mode)
print(f"\nquery type: {qtype} | mode: {a.mode}\n")
for i, r in enumerate(res, 1):
    print(f"[{i}] {r['source']} ({r['location']}) score={r['score']}\n    {r['text'][:300]}...\n")
