# Technical Report: Multi-Document Investigation System (Red Sea / Suez)

Dec 12, 2026

**Author:** Anirudh Jagirdar · **Course:** NLP · **Repository:** [github.com/anirudh090304/nlp-investigation-system](https://github.com/anirudh090304/nlp-investigation-system) · **Model download:** [nli\_model final.zip on Google Drive](https://drive.google.com/file/d/1XluArVTYTMMl6oevSBAN9N4_5-czGTTb/view?usp=sharing)

## Summary

The system answers investigative questions about the 2023–2024 Red Sea / Suez shipping disruption from 29 sources in three formats, and reports evidence, contradictions and a verdict on each claim. No large language model is used. All numbers below were measured on the final corpus of 13 HTML pages, 1 PDF and 15 CSV tables, unless marked otherwise.

- **Retrieval:** the tuned hybrid (auto) reaches Recall@5 0.833 on 51 answerable held-out test queries, against 0.784 for BM25 alone, with the same first-hit ranking (MRR 0.644 vs 0.643).
- **Trained model:** an NLI cross-encoder (MiniLM) was fine-tuned on claim–evidence pairs built from the corpus, and compared against a logistic-regression baseline and the zero-shot model.
- **Verifier:** the full verifier accepted no false claim (precision 1.000) and rejected all 47 false or fabricated test claims, at the cost of refusing 11 of 42 true claims (oracle setting). On 20 fresh claims written after tuning it reached precision 0.900 and rejected 9 of 10 false claims.
- **Honest weaknesses:** the router does nothing in the final configuration; multi-step retrieval gives no gain overall; the system computed none of the 5 test calculations (it abstained instead of answering wrongly); the verifier v2 thresholds were fitted after seeing test errors.

## Domain and corpus

The domain is the disruption of Red Sea and Suez Canal shipping by Houthi attacks from late 2023, with the Ever Given blockage (2021) and the Panama Canal as related context. The topic suits investigation because sources disagree on figures such as trade share, extra distance and compensation amounts.

| Format | Count | Content |
| --- | --- | --- |
| HTML | 13 pages | Wikipedia: Suez Canal, Panama Canal, Red Sea crisis, Houthi attacks on commercial vessels, Bab-el-Mandeb, Bosphorus, Cape of Good Hope, Ever Given, Maersk, MSC, Hapag-Lloyd, Container ship, Supply chain |
| PDF | 1 report | UNCTAD *Review of Maritime Transport 2024: Navigating maritime chokepoints* |
| CSV | 15 tables | Tables extracted from the Wikipedia pages (for example MSC fleet tables) |

The final index holds about 1,400 chunks of 128 words. Source URLs, download dates and licences are listed in `data/provenance.md`.

**Real contradictions found in the corpus** (each became an evaluation query):

- Share of world seaborne trade through Suez: about 8% (Wikipedia Suez Canal) vs about 10% (UNCTAD).
- Extra distance per rerouted voyage around the Cape: about 6,000 nautical miles (Wikipedia Red Sea crisis) vs about 3,000 for one route (UNCTAD).
- Ever Given compensation claim: first $916 million, later reduced to about $600 million (a change over time, not an error).

## Processing pipeline (Requirement A)

The pipeline (`python -m src.ingest.pipeline`) parses each file, cleans it, splits it into 128-word chunks with metadata, and stores everything in SQLite (`data/store.db`).

1. **Parsing:** HTML with BeautifulSoup, PDF with PyMuPDF, CSV row by row (each row becomes a "column: value" text line).
2. **Cleaning:** HTML drops References, Citations, Notes, External links and See also sections plus citation markup; PDF removes headers and footers that repeat on many pages.
3. **Deduplication:** unchanged files are skipped by their SHA-256 hash, and near-duplicates are detected with MinHash (estimated overlap of word shingles); only new chunks are embedded.
4. **Incremental ingestion:** re-running the pipeline only adds new files ("skipped (exact duplicate)" for the rest).
5. **Metadata per chunk:** source file, format, section or page, dates found, entities, and document class.

### Document classifier

A supervised classifier (src/models/doc\_classifier.py) assigns each document one of four classes: waterway, incident, company, background. It is evaluated leave-one-page-out: each page is held out together with its own CSV tables.

| Metric | Value |
| --- | --- |
| Page accuracy (held out) | **0.429** (6 of 14) |
| Majority-class baseline | 0.143 |
| Chunk accuracy | 0.399 |

An earlier version scored 0.724 because a page's CSV tables stayed in training when the page was tested (leakage). Errors are mostly company pages predicted as background (Maersk, MSC, Hapag-Lloyd) and incident pages predicted as waterway (Ever Given, Red Sea crisis). With 14 pages and 4 classes the model sees very few examples per class.

### Named entities and relation extraction

Entities (ships, companies, places, organisations, dates) are extracted per chunk. Relations are extracted with typed rules (owned\_by, operated\_by, backed\_by, acquired, founded\_by, created\_from).

| Method | Recall | Precision |
| --- | --- | --- |
| Rule-based (typed) | **9/9** | 9/9 = 1.00 (lower bound) |
| Co-occurrence baseline (untyped pairs) | 4/9 | 4/62 = 0.06 |

Caveat: the 9 gold triples were written while developing the rules, so 9/9 is optimistic. It is not a test on unseen relations.

## Retrieval (Requirement B)

Four retrievers are combined by a query router and weighted fusion. BM25 is implemented from scratch in `src/retrieval/bm25.py`.

| Retriever | How it works | Strength |
| --- | --- | --- |
| BM25 (from scratch) | Term-frequency ranking with length normalisation | Exact names, numbers, resolution codes |
| Dense | bge-small embeddings (384 dimensions), FAISS flat index, cosine similarity | Paraphrased questions |
| Temporal | Ranks chunks whose dates match the years or periods in the query | "in 2024", "after the attacks" |
| Hybrid | Weighted reciprocal-rank fusion of the lists above | Combines both |

**BM25 score** of document D for query Q (k1 and b set in `bm25.py`):

```latex
\text{score}(D,Q)=\sum_{q\in Q}\text{IDF}(q)\cdot\frac{f(q,D)\,(k_1+1)}{f(q,D)+k_1\left(1-b+b\,\frac{|D|}{\text{avgdl}}\right)}
```

f(q,D) is how often term q appears in D, |D| is the chunk length and avgdl the average chunk length.

**Weighted reciprocal-rank fusion**, where rank\_r(d) is the position of chunk d in retriever r's list and k is a constant set in `hybrid.py`:

```latex
\text{RRF}(d)=\sum_{r} \frac{w_r}{k+\text{rank}_r(d)}
```

**Router:** classifies each query as exact, temporal, semantic, relational, multi-hop or contradiction and picks retriever weights per type. After tuning on the dev split, the selected preset (light\_dense) uses the same weights for every type, so in the final configuration the router has no effect; the gain of auto over equal-weight hybrid comes from the weights alone.

## Evaluation set and final test results

The evaluation set has 71 queries: 15 dev (13 answerable, 2 unanswerable) for tuning and 56 test (51 answerable, 5 unanswerable), kept separate from all tuning. Nine test queries (E11–E13, S11–S12, T12–T14, R10) were added on 13 December 2026, after every parameter was fixed, so that more than 50 test queries are held out; the final evaluation was then run once on all 56. They cover 7 types: exact, semantic, temporal, relational, multi-hop, contradiction and unanswerable.

- **Gold evidence** is a phrase that must appear in a retrieved chunk, not a chunk id, so it stays valid when the chunk size changes. A script confirmed every phrase exists in the corpus (0 problems).
- **Reference answers** were drafted from the source passages, and every gold evidence phrase is verified by script to occur in the corpus. A classmate (Shruthi) then checked all 51 answerable test answers against the cited evidence and the Wikipedia and UNCTAD sources on 12–13 December 2026, with ChatGPT as an aid: all 51 were judged consistent. Because an AI tool was used in the check, it is not fully independent of AI.
- **Bias caveat:** queries were written while reading the passages, so they share many words with the evidence. This favours BM25.

### Final test results (51 answerable test queries, final corpus)

| Mode | R@1 | R@3 | R@5 | R@10 | AllHit@5 | MRR | nDCG@10 | ms/query |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BM25 | 0.480 | 0.706 | 0.784 | 0.833 | 0.765 | 0.643 | 0.669 | 0.9 |
| Dense (bge-small) | 0.363 | 0.618 | 0.676 | 0.843 | 0.647 | 0.550 | 0.577 | 18.0 |
| Temporal | 0.480 | 0.676 | 0.775 | 0.804 | 0.745 | 0.642 | 0.647 | 1.2 |
| Hybrid (equal weights) | 0.441 | **0.745** | 0.804 | 0.853 | 0.765 | 0.627 | 0.654 | 20.0 |
| Auto (dev-tuned weights) | **0.490** | 0.716 | **0.833** | **0.863** | **0.824** | **0.644** | **0.678** | 18.5 |

Auto finds the evidence most often (Recall@5 0.833, AllHit@5 0.824) and ranks the first hit as well as BM25 (MRR 0.644 vs 0.643). With 51 queries a gap of 0.02 is about one query, so the ranking difference is not meaningful. Equal-weight fusion has a higher Recall@5 than BM25 (0.804) but a lower MRR (0.627): the weaker dense ranking pulls good BM25 hits down, as the dev grid predicted.

**Effect of adding the 15 CSV tables:** Recall@5 was unchanged, but MRR fell by 0.015–0.03 for every method on the earlier 42-query test set (BM25 0.652 → 0.636, auto 0.635 → 0.619). Table rows such as "Capacity (TEU): 19,224" match query words but answer different questions.

**Per query type** (Recall@5 for auto): exact 1.0, temporal 0.917, relational 0.875, semantic 0.778, multi-hop 0.75, contradiction 0.4. Contradiction queries are the weakest because they need two passages that disagree.

## Transformer models (Requirement C)

The system uses transformers for three tasks; the NLI model is the one fine-tuned.

| Task | Transformer | Baseline |
| --- | --- | --- |
| Natural language inference (claim vs evidence) | cross-encoder/nli-MiniLM2-L6-H768, **fine-tuned** | Feature-based logistic regression; same model zero-shot |
| Semantic retrieval | bge-small embeddings | BM25 (Section "Final test results") |
| Contradiction detection between passages | The fine-tuned NLI model (contradiction label) | Number, year and entity mismatch rules |

### NLI fine-tuning

- **Data:** 6,829 claim–evidence pairs built from the final corpus (train 3,277, validation 443, held-out test 3,109). Each evidence passage is paired with a supported claim (entailment), a corrupted claim with a changed number, year or entity (contradiction), or a claim from another document (neutral).
- **Split by document,** so test pairs never come from passages seen in training.
- **MNLI replay:** MNLI pairs are mixed into training, and the model is also tested on MNLI to check it has not lost general ability.
- **Training:** Google Colab, with 3,000 MNLI replay pairs mixed into the domain pairs; the notebook uses lighter settings automatically when no GPU is available.

**Results** (from `notebooks/nli_finetune.ipynb`):

| Model | Held-out accuracy | Held-out macro-F1 | MNLI accuracy (1,000 pairs) |
| --- | --- | --- | --- |
| Logistic regression (overlap and number features) | 0.959 | 0.956 | not measured |
| MiniLM zero-shot | 0.723 | 0.726 | 0.869 |
| **MiniLM fine-tuned (ours)** | **0.995** | **0.995** | 0.867 |

**Accuracy by kind of claim** (held-out test, 3,109 pairs):

| Claim kind | Logistic regression | Zero-shot | Fine-tuned |
| --- | --- | --- | --- |
| Entity swapped | 0.151 | 0.642 | **0.972** |
| Year changed | 0.949 | 0.800 | **0.978** |
| Number changed | 0.997 | 0.699 | 0.997 |
| Extracted (true) | 0.991 | 0.621 | 0.999 |
| Other document (neutral) | 0.997 | 0.805 | 1.000 |

Fine-tuning raised held-out accuracy from 0.723 to 0.995 without hurting general NLI (MNLI 0.869 → 0.867). The logistic regression is a strong baseline overall (0.959) because most corruptions change a number the features can check, but it fails on entity swaps (0.151): a swapped name keeps almost every word, so overlap features call it supported. That gap is the main justification for the transformer.

The fine-tuned model handles entity swaps better than the logistic regression, which relies on word overlap: a claim with one company name swapped shares almost every word with the evidence, so overlap features call it supported.

**Limitation:** the claims are synthetic (extracted sentences or deliberate corruptions), so the held-out score overstates performance on natural claims.

## Multi-step retrieval (Requirement D)

Multi-step retrieval gave no overall gain on the final corpus. A planner splits a complex question into sub-questions (for example "between A and B" patterns), retrieves for each, merges the lists under the same evidence budget as single-pass, and applies an operation such as year\_diff to the extracted values.

| Group | n | Single AllHit | Multi AllHit | Single Recall | Multi Recall |
| --- | --- | --- | --- | --- | --- |
| Not decomposed | 39 | 0.872 | 0.872 | 0.872 | 0.872 |
| Decomposed | 12 | 0.667 | 0.667 | 0.708 | 0.667 |
| All | 51 | 0.824 | 0.824 | 0.833 | 0.824 |

All 5 multi-hop test queries with a gold calculation need more than one chunk, so the answer does depend on combining passages.

**Where it helps and where it hurts:**

- **M04 (Maersk vs MSC capacity share): win.** The two facts sit in different documents. Single-pass found only the MSC chunk (21.2%); multi-step found both it and the Maersk chunk (14.8%).
- **T11 (Suez closure and reopening): loss.** Both facts sit in one sentence. The gold chunk was at rank 3 for the first sub-question, but the second sub-question added near-duplicates and pushed it out of the merged list.

Rule: decomposition helps when the parts are in different documents and hurts when they share one passage.

**Inference step:** after the verifier v2 fix, none of the 5 calculation queries received a computed answer (0 correct, 0 wrong, 5 abstained). For M06 (years between the Suez and Panama openings, gold 45), the sub-question "opening of the Suez Canal?" did not retrieve the 1869 opening sentence in its top 5, so year\_diff had no input. The planner's rule and model plans also disagreed. Abstaining is the safer failure, but the system cannot yet do the arithmetic end to end.

## Evidence report and verifier (Requirements E and F)

For each question the system builds an evidence report with sections for supporting evidence, contradicting evidence, inferences and missing information, each line citing its source file and location. Contradictions are flagged when the NLI model labels two retrieved passages as conflicting, or when they give different numbers for the same quantity.

**Genuine contradictions vs reporting differences.** The system labels each conflicting pair automatically by comparing the years, entities and wording of the two statements. For example, for "Why did ships avoid the Suez Canal in 2024?" it labels 43% vs 76% as period\_difference (2023 vs 2023–2024), not as a contradiction. The Ever Given claim ($916 million, later about $600 million) is a change over time, not a contradiction. The Suez trade share (8% vs 10%) and the Cape detour (6,000 vs 3,000 nautical miles) come from different sources, years and route definitions, so they are reported as conflicting evidence with that difference stated, not as one source being wrong.

The verifier checks each claim against the evidence by combining four independent mechanisms: the fine-tuned NLI model; a numeric check (every number within 3% and every year must occur in the evidence); an entity check (every named entity must occur, allowing plurals and spelling variants); and binding checks ("owned by" / "operated by" relations and number–entity pairs must match the evidence). Lexical overlap is used in the rules-only ablation. An answerability score decides whether to answer or abstain.

**v2 thresholds:** entailment τe = 0.7, contradiction τc = 0.3, lexical = 0.6, answerability τa = 0.55 (dev F1 0.844).

### Verifier results (test split, final corpus)

| Setting | Variant | Precision | Recall | F1 | False claims rejected |
| --- | --- | --- | --- | --- | --- |
| Oracle evidence | NLI only | 0.889 | 0.762 | 0.821 | 0.915 |
| Oracle evidence | Rules only | 0.841 | **0.881** | **0.860** | 0.851 |
| Oracle evidence | Full | **1.000** | 0.738 | 0.849 | **1.000** |
| Retrieved evidence | NLI only | 0.903 | 0.824 | 0.862 | 0.945 |
| Retrieved evidence | Rules only | 0.705 | 0.912 | 0.795 | 0.764 |
| Retrieved evidence | Full | **1.000** | 0.794 | **0.885** | **1.000** |

- The full verifier accepted no false claim and rejected all 47 false or fabricated claims: date 1/1, direction 5/5, entity 14/14, fabricated 5/5, number 19/19, year 3/3.
- It buys safety, not F1: it refused 11 of 42 true claims with oracle evidence, and rules-only has the higher oracle F1 (0.860 vs 0.849).
- Adding the CSV tables lowered retrieved-setting recall of the full verifier from 0.848 to 0.794.
- **Abstention:** the system answered 44 of 51 answerable questions and abstained on 2 of 5 unanswerable ones (mean answerability 0.75 vs 0.57).

**Caveat:** v2 was tuned after inspecting v1's test errors, so the 100% rejection rate is optimistic. Fresh claims written after tuning: 20 claims (10 true, 10 false) written after v2 was frozen, on facts not used in tuning (drafted with Claude, see AI\_USAGE.md).

### Fresh claims (unbiased check, retrieved evidence)

| Variant | Precision | Recall | F1 | False claims rejected |
| --- | --- | --- | --- | --- |
| NLI only | 0.750 | 0.900 | 0.818 | 0.7 |
| Rules only | 0.833 | **1.000** | 0.909 | 0.8 |
| Full | **0.900** | 0.900 | 0.900 | **0.9** |

On unseen claims the full verifier rejected 9 of 10 false claims (year 2/2, number 2/2, entity 3/3, date 1/1, fabricated 1/1). It missed the one direction error ("handed over by Panama to the United States"), because the claim reuses every entity and year in the evidence and only the direction is reversed. Precision fell from 1.000 on the test claims to 0.900, which confirms that the earlier 100% rejection rate was optimistic. With 20 claims, one claim changes each rate by 0.05–0.1. The script's header counts ("5/5/0") do not match the 10/10 split in the file and were not investigated.

## Optimisation experiments (Requirement G)

All choices were made on the dev split (13 answerable queries), where a difference of about 0.04 is one query and counts as noise. The test split was then run once. (The first test run, before tuning, prompted the investigation of dense retrieval; no parameter was chosen on test.)

| Question | Dev result | Decision |
| --- | --- | --- |
| Chunk size (128 / 256 / 512 words) | BM25 MRR 0.776 / 0.692 / 0.688; MiniLM dense MRR 0.46 / 0.40 / 0.38 | **128 words** |
| Embedding model | Dense MRR at 128 words: bge-small 0.624 vs MiniLM 0.461. bge-small costs about 1.6× embedding time and 1.3× query latency (26 vs 20 ms); both 384 dimensions | **bge-small** |
| FAISS flat vs HNSW | Same quality, same latency (about 26 ms, dominated by encoding the query); at about 1,400 vectors HNSW gives no speed-up | **Flat** |
| Fusion weights | Equal weights MRR 0.665 vs BM25 alone 0.776; a light dense weight (0.1–0.25) gave 0.795 | **Down-weight dense** |
| Retrieval depth | Hybrid Recall@10 = Recall@20 = 0.923 | Retrieve 10, pass 5 to the verifier |

**Fusion presets** (`python -m src.eval.tune`, dev split):

| Preset | R@5 | MRR | nDCG | Score |
| --- | --- | --- | --- | --- |
| light\_dense (selected) | 0.885 | 0.808 | 0.829 | **0.819** |
| router\_dense\_semantic | 0.885 | 0.808 | 0.829 | 0.819 |
| router\_bm25\_anchored | 0.885 | 0.808 | 0.826 | 0.817 |
| router\_original | 0.885 | 0.785 | 0.823 | 0.804 |
| mid\_dense | 0.885 | 0.788 | 0.814 | 0.801 |
| equal\_rrf | 0.808 | 0.782 | 0.808 | 0.795 |
| bm25\_only | 0.846 | 0.776 | 0.800 | 0.788 |

Dense retrieval improves as chunks shrink, which fits the hypothesis that the embedding model truncates long chunks; this cause was not isolated. Build-time numbers in the grid include embedding work for the first run of each model, so they are not a pure index-build comparison.

**Not investigated:** the system generates no free text, so generation latency and generation context length do not apply. Model size was compared only between two small embedding models of the same dimension (MiniLM and bge-small); larger models were not tested because the laptop has limited RAM and no GPU.

## Failure analysis and limitations

| ID | Failure | Cause | Fix or status |
| --- | --- | --- | --- |
| F1 | Wikipedia reference lists ranked in the top 5 | Bibliography sections were indexed | Parser drops References, Notes, External links, See also |
| F2 | Every UNCTAD chunk started with the same page header | Repeated PDF headers and footers | Lines repeated on many pages are removed |
| F3 | Houthi page ingested with 0 chunks | The saved file was a copy of the wrong browser tab | Page downloaded by script; empty document 7 remains, harmless |
| F4 | Houthi page missing from download | Wikipedia renamed the article | Downloaded under the new title |
| F5 | Few chunks for table-heavy pages | Tables were skipped by the HTML parser | Tables exported as CSV (third format) |
| F6 | Dense retrieval weak (R@5 0.50 at first) | Long chunks, weak on exact numbers and names | 128-word chunks and bge-small: R@5 0.676 |
| F7 | Equal-weight hybrid worse than BM25 | Weaker dense ranking dragged BM25 down | Dense down-weighted on dev |
| F8 | Latency identical for all modes | Every mode ran all retrievers | Each mode now runs only its retrievers |
| F9 | Classifier accuracy 0.724 was inflated | A page's CSV tables stayed in training | Hold out page plus its tables: 0.429 |
| F10 | Multi-step lost T11 | Both facts in one sentence; sub-questions added near-duplicates | Open |
| F11 | Router has no effect | Tuning selected the same weights for every type | Reported as is |
| F12 | CSV rows slightly hurt ranking (MRR −0.015 to −0.03) | Table rows match query words but answer other questions | Open |
| F13 | No computed inference for 5/5 calculation queries | Sub-question misses the needed sentence (M06: 1869 not retrieved) | Open; system abstains |
| F14 | Verifier refuses 11/42 true claims | Strict thresholds favour precision | Trade-off accepted |
| F15 | App test: "Maersk controls 21.2% of global container capacity" was SUPPORTED (entail 0.999), but 21.2% is MSC's share | The v2 union evidence window joined sentences from the MSC and Maersk passages; "It ... controlling 21.2%" then followed a Maersk sentence, so NLI entailed it (0.999). The rules did not catch it: the entity check skips a plain capitalised first word such as "Maersk" (a documented blind spot), and the swap-binding check needs at least two entities in the claim | Open; fix: bind each number to the entity of its own sentence and do not join passages from different documents |

**Limitations:**

- Small evaluation set: 13 dev and 51 answerable test queries, so small differences are not significant.
- Queries share vocabulary with their evidence, which favours BM25. The classmate check of the reference answers used ChatGPT as an aid.
- NLI training claims are synthetic; verifier v2 thresholds were set after seeing test errors.
- Relation extraction is rule-based and evaluated on 9 triples written with the rules.
- Contradiction queries remain the weakest retrieval type (Recall@5 about 0.4–0.5).

## Ablation studies

Three ablations isolate the contribution of single components on the test split.

| Component removed or isolated | With | Without | Effect |
| --- | --- | --- | --- |
| Dense retriever in hybrid (auto vs BM25 alone) | R@5 0.833, MRR 0.644 | R@5 0.784, MRR 0.643 | Dense adds recall at equal first-hit ranking, for about 18 ms per query |
| Router (per-type weights vs one weight set) | Same weights selected for every type | — | No effect in the final configuration |
| Verifier components (full vs NLI only vs rules only, oracle evidence) | Full: precision 1.000, F1 0.849 | NLI only: 0.889 / 0.821; rules only: 0.841 / 0.860 | Combining checks removes all false accepts but lowers recall |
| Multi-step decomposition (decomposed queries) | AllHit 0.667, recall 0.667 | AllHit 0.667, recall 0.708 | No gain; helps cross-document questions (M04), hurts single-passage ones (T11) |

## Conclusions and recommendations

The final configuration is 128-word chunks, bge-small embeddings with a flat FAISS index, BM25 plus a lightly weighted dense retriever, and the full verifier. It runs on a laptop CPU at about 18 ms per query for retrieval.

- **Recommended for use:** BM25-anchored hybrid retrieval and the full verifier when a wrong answer is costly; rules-only verification when recall matters more.
- **Do not rely on:** the router or multi-step arithmetic in their current form.
- **Next improvements:** a larger, independently written query set; table-aware retrieval that keeps CSV rows from crowding out prose; better sub-question retrieval for calculation queries; testing the verifier on fresh, naturally written claims.

## Reproducibility and AI usage

Every number in this report can be regenerated with these commands (Windows, Python virtual environment active). The fine-tuned NLI model is downloaded from the link on the title page; the app is started as described in the README.

**App test (12 December 2026).** All five tabs were tested: a question answered with cited UNCTAD evidence and an automatic period\_difference label; the five strategies compared with their latencies (BM25 1.1 ms, dense 36.9 ms); and a new TXT file uploaded and ingested without a rebuild ("added doc 30, 1 chunk, class: background"), then answered correctly with answerability 1.0. This test document was removed again, and the final evaluation was run on the clean 29-document corpus (1,442 chunks).

| Step | Command |
| --- | --- |
| Ingest corpus | `python -m src.ingest.pipeline` |
| Search from the terminal | `python -m src.search_cli "question" --mode auto` |
| Retrieval evaluation | `python -m src.eval.run_eval --split test` |
| Optimisation grid / weight tuning | `python -m src.eval.grid` · `python -m src.eval.tune` |
| Multi-step evaluation | `python -m src.eval.run_multistep --split test` |
| Verifier evaluation | `python -m src.eval.run_verifier_eval --split test --verifier v2` |
| Build NLI data | `python -m src.models.make_nli_data` |
| Document classifier | `python -m src.models.doc_classifier` |
| Relation extraction | `python -m src.eval.run_relations` |
| Failure list / one query | `python -m src.eval.failures` · `python -m src.eval.debug_query M06` |

**AI usage.** Claude (Anthropic) generated most of the code scaffold, the parser fixes, the retrieval, evaluation and verifier code, the evaluation queries and drafts of this report. The author ran all code, checked outputs, chose the domain and sources, arranged a classmate check of all reference answers against the sources, and decided which results to report. Full log: `AI_USAGE.md`. No results were fabricated: every number comes from a command above, run on the author's machine or on Colab.
