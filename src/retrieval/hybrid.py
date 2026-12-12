"""Reciprocal Rank Fusion over several retrievers, with query-type dependent weights.
RRF(d) = sum_r  w_r / (k + rank_r(d))   (k=60 damps the influence of top ranks)"""
from .bm25 import BM25
from .temporal import TemporalRetriever
from .router import classify_query, WEIGHTS


def rrf(rankings, weights, k=60):
    fused = {}
    for name, ranking in rankings.items():
        w = weights.get(name, 1.0)
        for rank, (cid, _) in enumerate(ranking, 1):
            fused[cid] = fused.get(cid, 0.0) + w / (k + rank)
    return sorted(fused.items(), key=lambda x: -x[1])


class SearchEngine:
    def __init__(self, store, use_dense=True, dense_kwargs=None):
        rows = store.chunks()
        self.meta = {r[0]: {"chunk_id": r[0], "text": r[1], "location": r[2],
                            "source": r[3], "year": r[4], "type": r[5]} for r in rows}
        self.bm25 = BM25()
        for cid, m in self.meta.items():
            self.bm25.add(cid, m["text"])
        self.temporal = TemporalRetriever(self.bm25, {c: m["text"] for c, m in self.meta.items()})
        self.dense = None
        if use_dense:
            from .dense import DenseRetriever
            self.dense = DenseRetriever(**(dense_kwargs or {}))
            self.dense.build([(c, m["text"]) for c, m in self.meta.items()])

    def search(self, query, k=5, mode="auto", weights=None):
        """mode: auto | bm25 | dense | temporal | hybrid.
        Only the retrievers a mode needs are run, so per-mode latency measurements are meaningful."""
        qtype = classify_query(query)
        pool = 50
        if mode in ("bm25", "dense", "temporal"):
            retr = {"bm25": self.bm25, "dense": self.dense, "temporal": self.temporal}[mode]
            ranked = retr.search(query, pool) if retr is not None else []
        else:
            w = dict(zip(("bm25", "dense", "temporal"), WEIGHTS[qtype])) if mode == "auto" \
                else {"bm25": 1, "dense": 1, "temporal": 0}
            if weights:                      # explicit override, used for tuning on the dev split
                w = weights
            runs = {}
            for name, retr in (("bm25", self.bm25), ("dense", self.dense), ("temporal", self.temporal)):
                if retr is not None and w.get(name, 0) > 0:      # skip retrievers with zero weight
                    runs[name] = retr.search(query, pool)
            ranked = rrf(runs, w)
        return qtype, [{**self.meta[c], "score": round(s, 4)} for c, s in ranked[:k]]
