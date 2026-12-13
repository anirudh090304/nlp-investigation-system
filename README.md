# Intelligent Multi-Document Investigation System - shipping disruptions (Red Sea / Suez, 2023-2026)

NLP examination project (domain: supply-chain intelligence). The system ingests heterogeneous documents, retrieves evidence with
an adaptive hybrid engine, answers multi-step questions, separates supported facts from conflicts, inferences and missing
information, and verifies its own claims with a fine-tuned NLI model plus deterministic checks before answering or abstaining.

## 1. Install (Windows, Python 3.10+)
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

## 2. Data (not redistributed - see data/provenance.md)
```
python data\download_data.py
python -m src.ingest.extract_tables    # third source type: Wikipedia tables -> data\raw\csv\*.csv
python -m src.ingest.pipeline          # incremental: unchanged files are skipped (SHA-256), near-duplicates flagged (MinHash)
python -m src.models.doc_classifier    # document classification: leave-one-document-out evaluation + final model (artifacts/)
python -m src.ingest.pipeline          # (again, only if you want the classifier to label already ingested files: delete data\store.db first)
python -m src.ingest.enrich            # named entities (spaCy) + typed relations into SQLite
python -m src.eval.run_relations       # relation extraction vs co-occurrence baseline on gold triples
```
Sources: 13+ Wikipedia pages (CC BY-SA, HTML), UNCTAD *Review of Maritime Transport 2024* (PDF). Evaluation material is in
`data/eval/` (queries, gold evidence, verifier claims) and is part of the repository.

## 3. Fine-tuned NLI model (Requirement C)
The model file (about 330 MB) is too large for GitHub. Either
* retrain it: `python -m src.models.make_nli_data`, then run `notebooks/nli_finetune.ipynb` on Google Colab (T4, about 10 min) and unzip the
  download into `models/nli_model/`; or
* download the trained model from: **<https://drive.google.com/file/d/1XluArVTYTMMl6oevSBAN9N4_5-czGTTb/view?usp=sharing>** and unzip into `models/nli_model/`.

## 4. Run the application
```
streamlit run src/app.py
```
Tabs: **Ask** (multi-step investigation with evidence report and verification), **Compare retrieval strategies** (BM25, dense, temporal,
hybrid, auto), **Upload documents** (incremental ingestion), **Check a claim**. The sidebar toggles the NLI model and evidence depth.
Optional: `set APP_DENSE=0` disables the embedding model (BM25 + temporal only).

## 5. Reproduce the experiments
```
python data\eval\build_queries.py                      # validates the 71 evaluation queries against the corpus
python -m src.eval.run_eval --split test               # retrieval baselines and router (Recall@k, MRR, nDCG, latency)
python -m src.eval.grid                                # optimisation grid on DEV (chunk size, model, index, fusion weights)
python -m src.eval.tune                                # fusion weights on DEV
python -m src.eval.run_multistep --split test          # multi-step vs single-pass + inference correctness
python -m src.eval.run_verifier_eval --tune --verifier v2        # verifier thresholds on DEV
python -m src.eval.run_verifier_eval --split test --verifier v2  # independent verifier evaluation (also --verifier v1)
python -m src.eval.failures                            # failing queries for the failure analysis
python -m tests.test_verifier_rules                    # regression tests of the rule layer
```
Parameters were chosen on the dev split only; the test split is evaluated once per configuration.

## 6. Layout
```
src/ingest      parsers (PDF, HTML, CSV, TXT), SQLite store, chunking, MinHash near-duplicates
src/retrieval   bm25.py (from scratch), dense.py (bge-small/MiniLM + FAISS flat/HNSW), temporal.py, router.py, hybrid.py (RRF)
src/reasoning   decompose.py, multistep.py, evidence.py (conflicts, inferences, missing info), pipeline.py
src/verify      nli.py, verifier.py (NLI + numeric + entity + binding checks, abstention)
src/models      make_nli_data.py          src/eval  evaluation scripts          notebooks/  NLI fine-tuning (Colab)
data/eval       queries.jsonl, verifier_claims.jsonl          results/  measured outputs          AI_USAGE.md  AI declaration
```
