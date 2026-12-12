"""Final configuration, chosen on the DEV split (results/grid_dev.csv, results/tune_dev.csv). Never tuned on test."""
CHUNK_SIZE, CHUNK_OVERLAP = 128, 16           # smaller chunks won for BM25 and for both dense models
EMBED_MODEL = "BAAI/bge-small-en-v1.5"        # beat all-MiniLM-L6-v2 at every chunk size; same 384-d memory
INDEX_TYPE = "flat"                           # HNSW gave no speed-up at ~1.4k vectors; query encoding dominates latency
TOP_K_RETRIEVE = 10                           # hybrid Recall@10 already equals Recall@20 on dev
TOP_K_CONTEXT = 5                             # chunks passed to the evidence builder / verifier
