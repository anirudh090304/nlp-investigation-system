import os
import sys
from .store import Store
from .parsers import PARSERS, parse_file


def classify(path):
    """Predicted document class (waterway / company / incident / background) if artifacts/doc_clf.pkl exists."""
    try:
        from ..models.doc_classifier import predict
        return predict(" ".join(t for _, t in parse_file(path)[1])[:20000])
    except Exception:
        return None


def ingest_folder(folder="data/raw", db_path="data/store.db", **kw):
    store = Store(db_path, **kw)
    for root, _, files in os.walk(folder):
        for f in sorted(files):
            if os.path.splitext(f)[1].lower() in PARSERS:
                p = os.path.join(root, f)
                print(f"{p}: {store.ingest(p, classify(p))}")
    return store


if __name__ == "__main__":
    ingest_folder(*(sys.argv[1:2] or []))
