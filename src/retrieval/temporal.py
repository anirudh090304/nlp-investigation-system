"""Temporal retrieval: extracts years / months from the query and keeps only chunks that
mention them, ranked by BM25 within that filtered set (a metadata-constrained retriever)."""
import re

YEAR_RE = re.compile(r"\b(20[0-3]\d)\b")
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december"]


def query_time_terms(query):
    q = query.lower()
    years = YEAR_RE.findall(q)
    months = [m for m in MONTHS if re.search(rf"\b{m}\b", q)]
    return years, months


class TemporalRetriever:
    def __init__(self, bm25, texts):
        self.bm25, self.texts = bm25, texts      # texts: chunk_id -> text

    def search(self, query, k=10, pool=200):
        years, months = query_time_terms(query)
        cands = self.bm25.search(query, pool)
        if not (years or months):
            return cands[:k]
        out = []
        for cid, s in cands:
            low = self.texts[cid].lower()
            bonus = sum(y in low for y in years) + sum(m in low for m in months)
            if bonus:
                out.append((cid, s * (1 + 0.5 * bonus)))
        return sorted(out, key=lambda x: -x[1])[:k]
