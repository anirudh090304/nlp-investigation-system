"""SQLite metadata store, chunking, incremental ingestion, near-duplicate detection.

Near-duplicates: MinHash (implemented here) over word 5-gram shingles.
P[minhash_i(A) == minhash_i(B)] = Jaccard(A, B), so the fraction of matching
signature positions estimates Jaccard similarity.
"""
import hashlib
import os
import random
import re
import sqlite3
import struct

from .parsers import parse_file, guess_year

NUM_PERM = 128
_P = (1 << 61) - 1
_rng = random.Random(42)
_A = [_rng.randrange(1, _P) for _ in range(NUM_PERM)]
_B = [_rng.randrange(0, _P) for _ in range(NUM_PERM)]


def shingles(text, n=5):
    w = re.findall(r"\w+", text.lower())
    return {" ".join(w[i:i + n]) for i in range(max(1, len(w) - n + 1))}


def minhash(text):
    hs = [int.from_bytes(hashlib.md5(s.encode()).digest()[:8], "big") for s in shingles(text)]
    return [min((a * h + b) % _P for h in hs) if hs else 0 for a, b in zip(_A, _B)]


def jaccard_est(s1, s2):
    return sum(x == y for x, y in zip(s1, s2)) / len(s1)


def chunk_words(text, size=256, overlap=32):
    w = text.split()
    step = max(1, size - overlap)
    return [" ".join(w[i:i + size]) for i in range(0, max(1, len(w)), step) if w[i:i + size]]


class Store:
    def __init__(self, db_path="data/store.db", chunk_size=128, overlap=16, dup_threshold=0.8):
        os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
        self.db = sqlite3.connect(db_path)
        self.chunk_size, self.overlap, self.dup_threshold = chunk_size, overlap, dup_threshold
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS documents(doc_id INTEGER PRIMARY KEY, path TEXT, sha256 TEXT UNIQUE,
            source_type TEXT, doc_class TEXT, title TEXT, year TEXT, n_chunks INT, minhash BLOB,
            duplicate_of INTEGER);
        CREATE TABLE IF NOT EXISTS chunks(chunk_id INTEGER PRIMARY KEY, doc_id INT, idx INT,
            location TEXT, text TEXT);
        """)

    def ingest(self, path, doc_class=None):
        """Add ONE file. Returns status string. Never touches already ingested docs."""
        sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
        if self.db.execute("SELECT 1 FROM documents WHERE sha256=?", (sha,)).fetchone():
            return "skipped (exact duplicate)"
        source_type, parts = parse_file(path)
        full = "\n".join(t for _, t in parts)
        sig = minhash(full)
        dup = self._find_near_dup(sig)
        cur = self.db.execute(
            "INSERT INTO documents(path,sha256,source_type,doc_class,title,year,minhash,duplicate_of) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (path, sha, source_type, doc_class, os.path.basename(path), guess_year(full),
             struct.pack(f"{NUM_PERM}Q", *sig), dup))
        doc_id, n = cur.lastrowid, 0
        if dup is None:  # near-duplicates are registered but not indexed again
            for loc, text in parts:
                for c in chunk_words(text, self.chunk_size, self.overlap):
                    self.db.execute("INSERT INTO chunks(doc_id,idx,location,text) VALUES(?,?,?,?)",
                                    (doc_id, n, loc, c))
                    n += 1
        self.db.execute("UPDATE documents SET n_chunks=? WHERE doc_id=?", (n, doc_id))
        self.db.commit()
        return f"added doc {doc_id} ({n} chunks)" if dup is None else f"near-duplicate of doc {dup}"

    def _find_near_dup(self, sig):
        for doc_id, blob in self.db.execute("SELECT doc_id, minhash FROM documents WHERE duplicate_of IS NULL"):
            other = struct.unpack(f"{NUM_PERM}Q", blob)
            if jaccard_est(sig, other) >= self.dup_threshold:
                return doc_id
        return None

    def chunks(self):
        return self.db.execute(
            "SELECT c.chunk_id, c.text, c.location, d.title, d.year, d.source_type "
            "FROM chunks c JOIN documents d USING(doc_id)").fetchall()
