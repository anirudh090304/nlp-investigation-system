"""Okapi BM25 implemented from scratch (no rank_bm25 / sklearn).

score(q, d) = sum_{t in q} IDF(t) * f(t,d) * (k1 + 1) / ( f(t,d) + k1 * (1 - b + b * |d| / avgdl) )
IDF(t)      = ln( (N - n_t + 0.5) / (n_t + 0.5) + 1 )

f(t,d): term frequency, |d|: doc length, avgdl: average doc length,
N: number of docs, n_t: number of docs containing t.
k1 controls term-frequency saturation, b controls length normalisation.
The index is incremental: add() never rebuilds existing postings.
"""
import math
import re
from collections import defaultdict

TOKEN_RE = re.compile(r"[a-z0-9]+(?:[.,][0-9]+)*")

STOPWORDS = {"the", "a", "an", "of", "and", "or", "to", "in", "on", "for", "is", "are",
             "was", "were", "by", "with", "as", "at", "that", "this", "it", "from", "be"}


def tokenize(text, remove_stopwords=True):
    toks = TOKEN_RE.findall(text.lower())
    return [t for t in toks if not (remove_stopwords and t in STOPWORDS)]


class BM25:
    def __init__(self, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.postings = defaultdict(dict)   # term -> {doc_id: tf}
        self.doc_len = {}                   # doc_id -> length
        self.total_len = 0

    @property
    def N(self):
        return len(self.doc_len)

    @property
    def avgdl(self):
        return self.total_len / self.N if self.N else 0.0

    def add(self, doc_id, text):
        if doc_id in self.doc_len:          # idempotent: skip already indexed
            return
        toks = tokenize(text)
        self.doc_len[doc_id] = len(toks)
        self.total_len += len(toks)
        for t in toks:
            self.postings[t][doc_id] = self.postings[t].get(doc_id, 0) + 1

    def idf(self, term):
        n = len(self.postings.get(term, ()))
        return math.log((self.N - n + 0.5) / (n + 0.5) + 1.0)

    def search(self, query, k=10):
        scores = defaultdict(float)
        avgdl = self.avgdl
        for t in set(tokenize(query)):
            post = self.postings.get(t)
            if not post:
                continue
            idf = self.idf(t)
            for d, f in post.items():
                norm = f + self.k1 * (1 - self.b + self.b * self.doc_len[d] / avgdl)
                scores[d] += idf * f * (self.k1 + 1) / norm
        return sorted(scores.items(), key=lambda x: -x[1])[:k]
