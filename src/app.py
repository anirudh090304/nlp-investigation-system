"""Streamlit application: upload documents, ask unseen questions, inspect evidence, compare retrieval strategies,
check a claim. Run:  streamlit run src/app.py        (from the project root)
Environment (optional): APP_DB=path to store.db, APP_DENSE=0 to disable the dense model."""
import os, sys, time
sys.path.insert(0, os.getcwd())
import streamlit as st

from src.ingest.store import Store
from src.ingest.parsers import PARSERS
from src.retrieval.hybrid import SearchEngine
from src.reasoning.pipeline import Investigator, render_result
from src.reasoning.multistep import MultiStep
from src.verify.verifier import Verifier, load_thresholds

DB = os.environ.get("APP_DB", "data/store.db")
DENSE = os.environ.get("APP_DENSE", "1") == "1"
NLI_PATH = "models/nli_model"
st.set_page_config(page_title="Supply-chain investigation system", layout="wide")


@st.cache_resource(show_spinner="Building search indexes (BM25 + embeddings; embeddings are cached)...")
def get_engine(version):                       # `version` changes after an upload -> only NEW chunks are embedded
    return SearchEngine(Store(DB), use_dense=DENSE)


@st.cache_resource(show_spinner="Loading the fine-tuned NLI model...")
def get_nli():
    from src.verify.nli import NLI
    return NLI(NLI_PATH)


if "version" not in st.session_state:
    st.session_state.version = 0
use_nli = st.sidebar.checkbox("Use fine-tuned NLI model (slower, enables verification)", value=os.path.isdir(NLI_PATH))
k = st.sidebar.slider("Evidence passages (k)", 3, 12, 5)
eng = get_engine(st.session_state.version)
nli = None
if use_nli:
    if os.path.isdir(NLI_PATH):
        nli = get_nli()
    else:
        st.sidebar.warning(f"{NLI_PATH} not found - verification runs without NLI.")
inv = Investigator(eng, nli, load_thresholds("v2"))
st.sidebar.caption(f"corpus: {len({m['source'] for m in eng.meta.values()})} documents, {len(eng.meta)} chunks | dense: {DENSE}")
st.title("Intelligent multi-document investigation: shipping disruptions")
tab_ask, tab_cmp, tab_up, tab_claim, tab_rel = st.tabs(["Ask", "Compare retrieval strategies", "Upload documents", "Check a claim", "Entities and relations"])

with tab_ask:
    q = st.text_input("Question (try a multi-step one, e.g. 'How many years passed between the opening of the Suez Canal and the opening of the Panama Canal?')", key="q_ask")
    c1, c2 = st.columns(2)
    multistep = c1.checkbox("Multi-step decomposition", value=True)
    verify = c2.checkbox("Verification + abstention", value=True)
    if st.button("Investigate", type="primary") and q.strip():
        t0 = time.time()
        res = inv.ask(q, k=k, use_decompose=multistep, use_verifier=verify)
        st.markdown(render_result(res))
        st.caption(f"{time.time() - t0:.2f} s | router class: {eng.search(q, 1, 'auto')[0]}")
        with st.expander("Retrieved evidence passages (with sources)"):
            for r in res["retrieval"]["merged"]:
                st.markdown(f"**{r['source']}** ({r['location']}) - sub-question {r.get('from_sub', 0) + 1}, score {r['score']}")
                st.write(r["text"])
        with st.expander("Decomposition and verification details"):
            st.json(dict(plan=res["retrieval"]["plan"], rounds=res["rounds"],
                         verification=[{k_: v for k_, v in x.items() if k_ != "premise"} for x in res["verification"]]))

with tab_cmp:
    q2 = st.text_input("Question to run under every strategy", key="q_cmp")
    if st.button("Compare") and q2.strip():
        rows = []
        for mode in (["bm25", "dense", "temporal", "hybrid", "auto"] if DENSE else ["bm25", "temporal"]):
            t0 = time.time(); qt, res = eng.search(q2, k, mode); ms_ = (time.time() - t0) * 1000
            rows.append(dict(strategy=mode, ms=round(ms_, 1), top_sources=" | ".join(f"{r['source']} ({r['location']})" for r in res[:3])))
            with st.expander(f"{mode}: {ms_:.1f} ms"):
                for r in res:
                    st.markdown(f"**{r['source']}** ({r['location']}) score {r['score']}"); st.caption(r["text"][:300])
        st.table(rows)
        st.caption(f"query type detected by the router: {qt}")

with tab_up:
    st.write("Add documents without rebuilding anything: unchanged files are skipped by SHA-256, near-duplicates are detected with MinHash, and only new chunks are embedded.")
    files = st.file_uploader("PDF, HTML, CSV or TXT", type=[e.strip(".") for e in PARSERS], accept_multiple_files=True)
    if files and st.button("Ingest"):
        store, os_ = Store(DB), []
        os.makedirs("data/raw/uploads", exist_ok=True)
        for f in files:
            path = os.path.join("data/raw/uploads", f.name)
            open(path, "wb").write(f.getbuffer())
            from src.ingest.pipeline import classify
            cls = classify(path)
            os_.append(f"{f.name}: {store.ingest(path, cls)}" + (f" | document class: {cls}" if cls else ""))
        st.session_state.version += 1
        st.success("\n\n".join(os_)); st.info("Indexes refresh on the next interaction.")

with tab_claim:
    claim = st.text_area("Claim to verify against the corpus", height=80)
    if st.button("Verify claim") and claim.strip():
        res = eng.search(claim, k, "auto")[1]
        v = Verifier(nli, load_thresholds("v2")).verify(claim, [r["text"] for r in res], " ".join(f"{r['source']} {r['location']}" for r in res))
        st.subheader({"supported": "SUPPORTED", "unsupported": "NOT SUPPORTED by the retrieved evidence", "contradicted": "CONTRADICTED"}[v["label"]])
        st.json({k_: v[k_] for k_ in ("entail", "contra", "numeric_ok", "missing_numbers", "entity_ok", "missing_entities", "binding_ok", "binding_fail")})
        st.caption("best evidence window"); st.write(v["premise"])
        if nli is None:
            st.warning("NLI is off: this verdict uses only the numeric / entity / binding rules.")

with tab_rel:
    st.write("Typed relations extracted from the corpus (python -m src.ingest.enrich). Relationship-oriented lookup: type an entity.")
    ent = st.text_input("Entity (e.g. Hapag-Lloyd, Ever Given, Houthi)", key="q_rel")
    try:
        import sqlite3
        db = sqlite3.connect(DB)
        if ent.strip():
            rows = db.execute("SELECT subject, relation, object, source, sentence FROM relations WHERE subject LIKE ? OR object LIKE ? LIMIT 40",
                              (f"%{ent.strip()}%", f"%{ent.strip()}%")).fetchall()
            _ = st.table([dict(subject=r[0], relation=r[1], object=r[2], source=r[3]) for r in rows]) if rows else st.info("no relation found")
            for r in rows[:5]:
                st.caption(r[4])
        st.caption("relations per type: " + ", ".join(f"{a}={b}" for a, b in db.execute("SELECT relation, COUNT(*) FROM relations GROUP BY relation")))
    except Exception as e:
        st.warning(f"run `python -m src.ingest.enrich` first ({e})")
