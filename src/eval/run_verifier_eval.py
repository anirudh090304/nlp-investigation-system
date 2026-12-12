"""Independent evaluation of the verification mechanism (Req. F).

Claims: data/eval/verifier_claims.jsonl - per answerable query one TRUE claim and one plausible FALSE claim (wrong entity,
number, date, direction, cause), plus a fabricated claim for each unanswerable query. Written separately from the NLI
training data (which is built by an automatic corruption script), so this is not the training distribution.

Two settings:
  oracle     context = the gold passages + 2 random distractors. Isolates the verifier from retrieval.
             expected: TRUE claim -> supported; FALSE / fabricated -> not supported.
  retrieved  context = what multi-step retrieval returns. TRUE claim is expected 'supported' only if the gold evidence was
             actually retrieved (a verifier must NOT accept a claim whose evidence is missing); FALSE -> not supported.
Variants (ablation): nli-only | rules-only (numeric + entity + lexical) | full.
Abstention: answerability() separates answerable from unanswerable questions.

Usage:  python -m src.eval.run_verifier_eval --tune          (DEV split: picks thresholds, writes src/verify/thresholds.json)
        python -m src.eval.run_verifier_eval --split test    (reports; thresholds are NOT changed)"""
import argparse, csv, json, os, random
from collections import defaultdict
from .common import load_engine, load_nli, read_jsonl
from .match import chunk_matches
from ..reasoning.multistep import MultiStep
from ..verify.verifier import Verifier, answerability, thresh_path, load_thresholds, DEFAULTS

VARIANTS = {"nli-only": ("nli",), "rules-only": ("numeric", "entity", "binding"), "full": ("nli", "numeric", "entity", "binding")}


def build_items(eng, ms, split):
    qs = {q["id"]: q for q in read_jsonl("data/eval/queries.jsonl")}
    items = []
    for c in read_jsonl("data/eval/verifier_claims.jsonl"):
        if split != "all" and c["split"] != split:
            continue
        q = qs[c["id"]]
        rng = random.Random(c["id"])
        gold = [m for m in eng.meta.values() if any(chunk_matches(m, g) for g in q["gold_groups"])]
        others = [m for m in eng.meta.values() if m not in gold]
        o_chunks = gold[:6] + (rng.sample(others, 2) if gold else rng.sample(others, 2))
        oracle = [m["text"] for m in o_chunks]
        o_ctx = " ".join(f"{m['source']} {m['location']}" for m in o_chunks)
        ret = ms.retrieve(q["query"], 5)["merged"]
        r_ctx = " ".join(f"{r['source']} {r['location']}" for r in ret)
        covered = bool(q["gold_groups"]) and all(any(chunk_matches(r, g) for r in ret) for g in q["gold_groups"])
        for kind, claim in (("true", c["true_claim"]), ("false", c["false_claim"])):
            if claim is None:
                continue
            if kind == "false" and not q["gold_groups"]:
                kind = "fabricated"
            items.append(dict(id=c["id"], qtype=c["type"], fault=c["fault"] if kind != "true" else "-", kind=kind, claim=claim,
                              setting="oracle", texts=oracle, ctx=o_ctx, expected=(kind == "true")))
            items.append(dict(id=c["id"], qtype=c["type"], fault=c["fault"] if kind != "true" else "-", kind=kind, claim=claim,
                              setting="retrieved", texts=[r["text"] for r in ret], ctx=r_ctx, expected=(kind == "true" and covered)))
    return items


def prf(rows):
    tp = sum(r["pred"] and r["expected"] for r in rows); fp = sum(r["pred"] and not r["expected"] for r in rows)
    fn = sum((not r["pred"]) and r["expected"] for r in rows); tn = sum((not r["pred"]) and not r["expected"] for r in rows)
    p = tp / (tp + fp) if tp + fp else 0.0; rc = tp / (tp + fn) if tp + fn else 0.0
    return dict(n=len(rows), tp=tp, fp=fp, fn=fn, tn=tn, precision=round(p, 3), recall=round(rc, 3),
                f1=round(2 * p * rc / (p + rc), 3) if p + rc else 0.0, reject_bad=round(tn / (tn + fp), 3) if tn + fp else 0.0)


def predict(items, scores, thresholds, checks):
    v = Verifier(None, thresholds, checks)
    return [dict(it, pred=(v.decide(s) == "supported"), label=v.decide(s), s=s) for it, s in zip(items, scores)]


def tune(items, scores):
    best = None
    for te in [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95]:
        for tc in (0.3, 0.5, 0.7):
            t = dict(DEFAULTS, tau_e=te, tau_c=tc)
            rows = predict(items, scores, t, VARIANTS["full"])
            f1 = sum(prf([r for r in rows if r["setting"] == s])["f1"] for s in ("oracle", "retrieved")) / 2
            if best is None or f1 > best[0] + 1e-9 or (abs(f1 - best[0]) < 1e-9 and te > best[1]["tau_e"]):
                best = (f1, t)
    return best


def answerability_scores(eng, ms, split):
    out = []
    for q in read_jsonl("data/eval/queries.jsonl"):
        if split != "all" and q["split"] != split:
            continue
        texts = [r["text"] for r in ms.retrieve(q["query"], 5)["merged"]]
        out.append((q["id"], q["type"] == "unanswerable", answerability(eng, q["query"], texts)))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--split", default="test"); ap.add_argument("--tune", action="store_true")
    ap.add_argument("--no-dense", action="store_true"); ap.add_argument("--mock-nli", action="store_true")
    ap.add_argument("--verifier", default="v2", choices=["v1", "v2"]); ap.add_argument("--fresh", default=None); a = ap.parse_args()
    ver = a.verifier
    split = "dev" if a.tune else a.split
    eng = load_engine(not a.no_dense); ms = MultiStep(eng)
    if a.mock_nli:
        from tests.mock_nli import MockNLI; nli = MockNLI(); print("!!! MOCK NLI - plumbing test only, NOT a result !!!")
    else:
        nli = load_nli()
    if a.fresh:                                              # claims written AFTER the verifier was frozen: unbiased check
        raw = [r for r in read_jsonl(a.fresh) if not r.get("_example")]
        items = []
        for i, r in enumerate(raw):
            res = eng.search(r["claim"], 5, "auto")[1]
            items.append(dict(id=f"F{i+1:02d}", qtype="fresh", fault=r.get("fault", "-"), kind="true" if r["label"] else "false",
                              claim=r["claim"], setting="retrieved", texts=[x["text"] for x in res],
                              ctx=" ".join(f"{x['source']} {x['location']}" for x in res), expected=bool(r["label"])))
        split = "fresh"
    else:
        items = build_items(eng, ms, split)
    full = Verifier(nli, load_thresholds(ver), VARIANTS["full"], version=ver)
    scores = [full.scores(it["claim"], it["texts"], it["ctx"]) for it in items]
    ans = answerability_scores(eng, ms, split) if not a.fresh else []
    if a.tune:
        f1, t = tune(items, scores)
        pos = [s for _, u, s in ans if not u]; neg = [s for _, u, s in ans if u]
        grid = [x / 100 for x in range(20, 96, 5)]
        ba = lambda th: (sum(s >= th for s in pos) / max(len(pos), 1) + sum(s < th for s in neg) / max(len(neg), 1)) / 2
        top = max(ba(g) for g in grid); cand = [g for g in grid if ba(g) == top]
        t["tau_a"] = round(cand[len(cand) // 2], 2)
        json.dump(t, open(thresh_path(ver), "w"), indent=1)
        print(f"[verifier {ver}] DEV (n claims={len(items)}, unanswerable dev queries={len(neg)}): tuned thresholds {t}  dev F1={f1:.3f}")
        print("NOTE: dev is tiny, so thresholds are rough; the test split is evaluated once with these values.")
        raise SystemExit
    t = load_thresholds(ver); print(f"verifier {ver} | thresholds used:", t)
    os.makedirs("results", exist_ok=True); table = []
    print(f"\n=== verifier {ver}, split={split}, claims={len(items)} (true/false/fabricated: "
          f"{sum(i['kind']=='true' for i in items)//2}/{sum(i['kind']=='false' for i in items)//2}/{sum(i['kind']=='fabricated' for i in items)//2}) ===")
    print("| setting | variant | n | precision | recall | F1 | bad claims rejected |\n|---|---|---|---|---|---|---|")
    for st in (("retrieved",) if a.fresh else ("oracle", "retrieved")):
        for name, chk in VARIANTS.items():
            rows = [r for r in predict(items, scores, t, chk) if r["setting"] == st]
            m = prf(rows); table.append(dict(setting=st, variant=name, **m))
            print(f"| {st} | {name} | {m['n']} | {m['precision']} | {m['recall']} | {m['f1']} | {m['reject_bad']} |")
    rows = [r for r in predict(items, scores, t, VARIANTS["full"]) if r["setting"] == ("retrieved" if a.fresh else "oracle") and r["kind"] != "true"]
    print("\nFALSE-claim rejection by fault type (full verifier, oracle context):")
    by = defaultdict(list)
    for r in rows: by[r["fault"]].append(not r["pred"])
    for f, v in sorted(by.items()): print(f"  {f:10s} rejected {sum(v)}/{len(v)}")
    if a.fresh:
        print("\n(fresh claims: no abstention evaluation)"); ans = []
    print("\nABSTENTION (answerability >= tau_a means 'answer'):" if ans else "")
    pos = [s for _, u, s in ans if not u]; neg = [(i, s) for i, u, s in ans if u]
    if ans:
        print(f"  answerable questions answered : {sum(s >= t['tau_a'] for s in pos)}/{len(pos)}")
        print(f"  unanswerable questions abstained: {sum(s < t['tau_a'] for _, s in neg)}/{len(neg)}")
        print(f"  mean answerability  answerable {sum(pos)/max(len(pos),1):.2f}  unanswerable {sum(s for _,s in neg)/max(len(neg),1):.2f}")
    with open(f"results/verifier_{split}_{ver}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0])); w.writeheader(); w.writerows(table)
    with open(f"results/verifier_errors_{split}_{ver}.md", "w", encoding="utf-8") as f:
        f.write("# Verifier errors (full variant) - fill in the failure category by hand\n")
        for r in predict(items, scores, t, VARIANTS["full"]):
            if r["pred"] != r["expected"]:
                s = r["s"]
                f.write(f"\n## {r['id']} [{r['setting']}, {r['kind']}, fault={r['fault']}] expected supported={r['expected']} got {r['label']}\n"
                        f"- claim: {r['claim']}\n- entail {s['entail']:.2f} contra {s['contra']:.2f} lexical {s['lex']:.2f} "
                        f"missing numbers {s['missing_numbers']} missing entities {s['missing_entities']} binding {s['binding_fail']}\n- best evidence window: {s['premise'][:300]}\n- CATEGORY: \n")
    print("\nwrote results/verifier_%s_%s.csv and results/verifier_errors_%s_%s.md" % (split, ver, split, ver))
