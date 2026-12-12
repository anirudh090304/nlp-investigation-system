"""Dense (semantic) retrieval: sentence-transformer embeddings + FAISS.
Default model chosen on the dev grid (bge-small beat MiniLM at every chunk size). Embeddings are cached per chunk_id, so new documents only embed NEW chunks (incremental).
index_type: 'flat' = exact inner-product search; 'hnsw' = approximate graph index (experiment G)."""
import os
import pickle
import numpy as np


class DenseRetriever:
    def __init__(self, model_name="BAAI/bge-small-en-v1.5", index_type="flat",
                 cache_dir="data/cache"):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_name)
        self.model_name, self.index_type = model_name, index_type
        os.makedirs(cache_dir, exist_ok=True)
        self.cache_path = os.path.join(cache_dir, model_name.replace("/", "_") + ".pkl")
        self.cache = pickle.load(open(self.cache_path, "rb")) if os.path.exists(self.cache_path) else {}
        self.ids, self.index = [], None

    def embed(self, texts, batch_size=32):
        return self.model.encode(texts, batch_size=batch_size, normalize_embeddings=True,
                                 show_progress_bar=len(texts) > 100).astype("float32")

    def build(self, chunks):
        """chunks: list of (chunk_id, text). Embeds only chunks not yet cached."""
        import faiss
        new = [(i, t) for i, t in chunks if i not in self.cache]
        if new:
            vecs = self.embed([t for _, t in new])
            for (i, _), v in zip(new, vecs):
                self.cache[i] = v
            pickle.dump(self.cache, open(self.cache_path, "wb"))
        self.ids = [i for i, _ in chunks]
        mat = np.stack([self.cache[i] for i in self.ids])
        d = mat.shape[1]
        if self.index_type == "hnsw":
            self.index = faiss.IndexHNSWFlat(d, 32, faiss.METRIC_INNER_PRODUCT)
        else:
            self.index = faiss.IndexFlatIP(d)
        self.index.add(mat)

    def search(self, query, k=10):
        scores, idx = self.index.search(self.embed([query]), k)
        return [(self.ids[i], float(s)) for i, s in zip(idx[0], scores[0]) if i >= 0]
