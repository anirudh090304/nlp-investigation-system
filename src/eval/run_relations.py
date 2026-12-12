"""Relation extraction vs co-occurrence baseline on 9 gold triples taken from the answers of the relational/exact queries.
For each gold triple the sentence containing the gold phrase is located IN YOUR CORPUS and both extractors run on it.
Recall = gold triple found (subject, relation, object, fuzzy match). Precision = matched / emitted on those sentences
(a LOWER bound: a sentence may hold other correct triples that are not in the gold list).  Usage: python -m src.eval.run_relations"""
from .common import read_jsonl
from ..ingest.store import Store
from ..ingest.relations import extract_relations, cooccurrence, page_entity, rel_sentences
from ..reasoning.textutil import sentences, norm_key
from ..verify.verifier import _same_entity


def find_sentence(st, phrase):
    for text, title in st.db.execute("SELECT c.text, d.title FROM chunks c JOIN documents d USING(doc_id)"):
        for s in rel_sentences(text):
            if norm_key(phrase) in norm_key(s):
                return s, title
    return None, None


if __name__ == "__main__":
    st, gold = Store("data/store.db"), read_jsonl("data/eval/gold_triples.jsonl")
    rule_hit = base_hit = rule_n = base_n = found = 0
    print("| id | gold triple | rule-based output | match |\n|---|---|---|---|")
    done = {}
    for g in gold:
        s, title = find_sentence(st, g["phrase"])
        if s is None:
            print(f"| {g['id']} | {g['subject']} {g['relation']} {g['object']} | (sentence not found in corpus) | - |"); continue
        found += 1
        rel = extract_relations(s, page_entity(title)); co = cooccurrence(s)
        ok = any(r == g["relation"] and _same_entity(a, g["subject"]) and _same_entity(b, g["object"]) for a, r, b in rel)
        okb = any((_same_entity(a, g["subject"]) and _same_entity(b, g["object"])) or (_same_entity(b, g["subject"]) and _same_entity(a, g["object"])) for a, _, b in co)
        rule_hit += ok; base_hit += okb
        if s not in done:
            done[s] = True; rule_n += len(rel); base_n += len(co)
        print(f"| {g['id']} | {g['subject']} {g['relation']} {g['object']} | {rel} | {'yes' if ok else 'NO'} |")
    n = found
    print(f"\ngold triples located in corpus: {n}/{len(gold)}")
    print(f"rule-based : recall {rule_hit}/{n}  precision (lower bound) {rule_hit}/{rule_n} = {rule_hit/max(rule_n,1):.2f}  [typed relation]")
    print(f"co-occurrence baseline: recall {base_hit}/{n}  precision {base_hit}/{base_n} = {base_hit/max(base_n,1):.2f}  [untyped pairs]")
