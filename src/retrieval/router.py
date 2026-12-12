"""Rule-based query router (baseline). Later we train a classifier and compare against this.
Classes: exact | temporal | relational | semantic. Each class maps to fusion weights over
the retrievers (bm25, dense, temporal)."""
import re
from .temporal import query_time_terms

RELATION_CUES = ["who ", "which companies", "which carriers", "which carrier", "owned by", "owner of",
                 "subsidiary", "operated by", "relationship", "connected to", "linked to", "between",
                 "rerouted", "attacked", "partner", "merged", "acquired", "controls"]
TEMPORAL_CUES = ["since", "before", "after", "during", "between", "in early", "in late",
                 "when", "how did", "change over", "timeline", "trend"]

WEIGHTS = {  # (bm25, dense, temporal)
    "exact":      (1.0, 0.3, 0.0),
    "temporal":   (0.6, 0.5, 1.0),
    "relational": (0.7, 0.8, 0.0),
    "semantic":   (0.3, 1.0, 0.0),
}

import json, os
_W = os.path.join(os.path.dirname(__file__), "weights.json")
if os.path.exists(_W):                     # written by src/eval/tune.py (selected on the DEV split only)
    WEIGHTS = {k: tuple(v) for k, v in json.load(open(_W))["weights"].items()}


def classify_query(query):
    q = query.lower()
    years, months = query_time_terms(q)
    if years or months or any(c in q for c in TEMPORAL_CUES[:6]):
        return "temporal"
    if '"' in query or re.search(r"\b(scope|teu|km|%|percent|\d+(\.\d+)?)\b", q) and len(q.split()) <= 8:
        return "exact"
    if any(c in q for c in RELATION_CUES):
        return "relational"
    words = query.split()
    caps = [w for w in words if w[:1].isupper() or "-" in w]
    if len(words) <= 5 and len(caps) >= max(1, len(words) - 1):   # short, mostly proper names
        return "exact"
    return "semantic"
