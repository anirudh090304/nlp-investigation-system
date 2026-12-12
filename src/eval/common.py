import json, os
from ..ingest.store import Store
from ..retrieval.hybrid import SearchEngine


def load_engine(use_dense=True, db="data/store.db"):
    return SearchEngine(Store(db), use_dense=use_dense)


def load_nli(path="models/nli_model"):
    from ..verify.nli import NLI
    return NLI(path)


def read_jsonl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]
