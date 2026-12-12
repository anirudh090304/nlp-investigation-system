"""Metadata enrichment (Req. A): named entities (spaCy en_core_web_sm; capitalised-span fallback) and typed relations for
every chunk, stored in SQLite (tables entities, relations). Incremental: only chunks without entries are processed.
Usage: python -m src.ingest.enrich [data/store.db]"""
import sys
from ..reasoning.textutil import sentences, entity_spans
from .relations import extract_relations, page_entity, rel_sentences

KEEP = {"ORG", "PERSON", "GPE", "LOC", "NORP", "FAC", "PRODUCT", "EVENT", "LAW"}


def load_spacy():
    try:
        import spacy
        return spacy.load("en_core_web_sm", disable=["lemmatizer"])
    except Exception:
        return None


def enrich(db_path="data/store.db", rebuild=False):
    from .store import Store
    st = Store(db_path)
    if rebuild:
        st.db.executescript("DROP TABLE IF EXISTS entities; DROP TABLE IF EXISTS relations; DROP TABLE IF EXISTS enriched;")
    st.db.executescript("""CREATE TABLE IF NOT EXISTS entities(chunk_id INT, text TEXT, label TEXT);
    CREATE TABLE IF NOT EXISTS relations(chunk_id INT, subject TEXT, relation TEXT, object TEXT, sentence TEXT, source TEXT);
    CREATE TABLE IF NOT EXISTS enriched(chunk_id INT PRIMARY KEY);""")
    nlp = load_spacy()
    print("NER engine:", "spaCy en_core_web_sm" if nlp else "rule-based capitalised spans (spaCy model not found)")
    rows = st.db.execute("SELECT c.chunk_id, c.text, d.title FROM chunks c JOIN documents d USING(doc_id) "
                         "WHERE c.chunk_id NOT IN (SELECT chunk_id FROM enriched)").fetchall()
    ne = nr = 0
    for cid, text, title in rows:
        ents = ([(e.text, e.label_) for e in nlp(text).ents if e.label_ in KEEP] if nlp
                else [(s[2], "ENT") for s in entity_spans(text)])
        st.db.executemany("INSERT INTO entities VALUES(?,?,?)", [(cid, t, l) for t, l in set(ents)])
        for s in rel_sentences(text):
            for subj, rel, obj in extract_relations(s, page_entity(title)):
                st.db.execute("INSERT INTO relations VALUES(?,?,?,?,?,?)", (cid, subj, rel, obj, s[:300], title)); nr += 1
        st.db.execute("INSERT INTO enriched VALUES(?)", (cid,)); ne += len(ents)
    st.db.commit()
    print(f"processed {len(rows)} chunks: {ne} entity mentions, {nr} relations")
    for rel, n in st.db.execute("SELECT relation, COUNT(*) FROM relations GROUP BY relation ORDER BY 2 DESC"):
        print(f"  {rel:14s} {n}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    enrich(*(args[:1] or []), rebuild="--rebuild" in sys.argv)
