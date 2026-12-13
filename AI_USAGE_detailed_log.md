# AI Usage Declaration

**Tool used:** Claude (Anthropic) as a coding and planning assistant. All code was run by me, on my own machine, and all
data and results come from my own documents. Entries are added as I work; "Verified" says what I checked myself.

| # | Date | What I asked | What the AI generated | What I verified / changed |
|---|---|---|---|---|
| 1 | 10 Dec 2026 | Plan the project from the examination brief; choose a domain | Domain proposal (supply-chain intelligence: Red Sea / Suez disruption), architecture mapped to requirements A-G, 3-day schedule | I chose the domain after comparing alternatives; I will cut LLM generation and use template answers |
| 2 | 10 Dec 2026 | Repo scaffold, parsers, SQLite store, from-scratch BM25, MinHash duplicate detection, download script | `src/ingest/*`, `src/retrieval/bm25.py`, `data/download_data.py` | Ran ingestion on real files: 13 docs. I will be able to explain the BM25 formula and MinHash |
| 3 | 10 Dec 2026 | Dense retriever (MiniLM + FAISS), temporal retriever, rule-based query router, RRF fusion, search CLI | `src/retrieval/dense.py, temporal.py, router.py, hybrid.py`, `src/search_cli.py` | Ran searches on my corpus and read the results |
| 4 | 10 Dec 2026 | Fix bad search results (Wikipedia reference lists ranked in the top 5; repeated PDF page headers) | `parse_html` drops References/Citations/See-also sections; `parse_pdf` removes lines repeated on >=30% of pages | I re-ran the same query: reference lists and page headers were gone. **Failure case for the report** |
| 5 | 10 Dec 2026 | Houthi page ingested with 0 chunks | First guess (malformed infobox) was WRONG for my file; the real cause was that I had saved the wrong browser tab (the file title was "Claude"). I re-downloaded the page with `requests` and got 38 chunks. The table-safety change to the parser is kept as a precaution | I found the cause by inspecting the file title. **Failure case for the report** |
| 6 | 11 Dec 2026 | Write 50+ evaluation queries from my real documents | `data/eval/build_queries.py` (62 queries: 15 dev / 47 test, 7 types) and `src/eval/run_eval.py` (Recall@k, MRR, nDCG, latency) | The script checks that every gold phrase exists in my corpus (0 problems). **TODO: I must re-read every reference answer against the source page myself and have a classmate check a sample** |

## Known limitations of AI-generated parts
- Queries were written by looking at the passages, so they have high lexical overlap with the evidence. This favours BM25 and probably overstates its quality; it is stated in the report.
- Table content of Wikipedia pages is not indexed (the Houthi page has only 38 chunks).


## Batch 3 - multi-step retrieval, evidence report, verifier (paste into AI_USAGE.md)

**Generated with Claude (AI-assisted):** `src/reasoning/{textutil,decompose,multistep,evidence,pipeline}.py`, `src/verify/{nli,verifier}.py`,
`src/eval/{common,run_multistep,run_verifier_eval}.py`, `data/eval/verifier_claims.jsonl` (117 claims), plumbing tests in `tests/`.

**Design decisions that I (the student) must be able to explain:** rule-based decomposition (regex, no LLM); RRF merge that keeps the
whole question as one extra ranking; rule layer that tells genuine contradictions from period / scope differences before the NLI
model is consulted; verifier = NLI + numeric + entity + lexical checks (not an LLM self-check); abstention via IDF-weighted coverage.

**Verification steps performed (by the assistant, offline, on an approximate corpus built from the NLI passages + a lexical mock NLI):**
decomposer run on all 62 queries; multi-step vs single-pass compared at equal budget; full pipeline run on answerable and
unanswerable questions. The real NLI model and the real corpus (store.db) were NOT available to the assistant: those runs are mine.

**Bugs found by testing and corrected:** (1) date range 'between October 2023 and June 2024' wrongly split into two sub-queries;
(2) 'by how many' clause removal deleted a whole query; (3) first sub-question borrowed the verb of the second; (4) a sentence was compared
with its own duplicate (fake 'consistent' conflict); (5) unrelated numbers (Suez revenue vs Maersk revenue) were compared - now requires a shared entity;
(6) entity check skipped a swapped first-word entity ('Hapag-Lloyd holds 14.8%' was accepted) and ignored 3-letter names ('MSC');
(7) answerability rose just because retrieval went deeper - now computed on the top-k passages only.

**Known limitations (report them):** decomposer rules were written after reading the test queries (optimistic - write 10 fresh multi-hop queries
after freezing the rules); inference only handles percent change, difference and year gap; 'extra days = 41 - 31' style derived agreement
is not detected; bare integers below 100 are not number-checked; abstention is a weak signal (AUC about 0.75 on the approximate corpus).

**What I still have to check by hand:** every claim in verifier_claims.jsonl against the source pages (especially S04: '148 percentage points of
the cumulative 120 per cent' looks odd), and the answers in queries.jsonl.


## Batch 4 - error-driven verifier v2 (paste into AI_USAGE.md)
Verifier v1 results on the test split (frozen, reported as 'v1') exposed four error groups in results/verifier_errors_test.md:
role swaps accepted (E06, R03); claims joining two passages judged against one window; entities known only from page names / spelling / plural;
years only in headings. Claude proposed deterministic fixes: relation + swap binding checks, union premise, fuzzy entity match, page/heading context,
year-stripped NLI pass, contradiction judged on the union premise. Also fixed a wrong year-gap inference (M06: 58 instead of 45): year must follow the
action word, sentences must name the sub-question entity, both sides must be different sentences.
Verification: tests/test_verifier_rules.py (16 cases from the real error strings; R03 evidence synthetic). IMPORTANT: v2 was designed AFTER seeing the test errors,
so its test score is optimistic; the unbiased number is the fresh-claims run (20 claims drafted by Claude after v2 was frozen, on facts not used for design, and run by me).


## Session 12 December 2026 (final checks)
- Batch 7 installed (leave-one-page-out classifier fix, relation rules). Ran classifier (0.429 vs 0.143) and relations (9/9 vs 4/9) myself.
- Re-ran the NLI fine-tuning notebook on Colab. It failed on load_dataset("glue"); Claude identified the new Hugging Face naming and I changed it to "nyu-mll/glue". Results: fine-tuned 0.995 vs logistic regression 0.959 vs zero-shot 0.723.
- Fresh verifier claims: Claude drafted 20 claims (10 true, 10 false) after the verifier was frozen; I ran them with --fresh: full verifier precision 0.90, 9/10 false claims rejected.
- Answer check: classmate Shruthi checked 10 test reference answers against the sources, with ChatGPT as an aid (10/10 consistent). On 13 Dec 2026 she checked all 51 answerable test answers the same way (51/51 consistent).
- Tested the app (Ask, Compare, Upload, ingest of a new TXT file).
- Claude rebuilt the technical report from my measured outputs; I filled in my name and links and checked the numbers against my terminal output.
- 12 Dec 2026: Found a display bug in the Entities tab during app testing (Streamlit printed internal object text). Claude suggested assigning the expression to _; I applied and verified the fix.

- 13 Dec 2026: Added 9 held-out test queries (E11-E13, S11-S12, T12-T14, R10) after all tuning, so that 56 test queries (more than 50) are kept separate from tuning. Claude drafted them from sentences seen in the app; the validation script caught 2 wrong source pages (MSC instead of Maersk), which were fixed. Removed the two app-test uploads, rebuilt the index (29 documents, 1,442 chunks) and re-ran all test evaluations once.
