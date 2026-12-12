"""End-to-end investigation pipeline: route -> decompose -> multi-step retrieval -> evidence report -> verification
-> decision (answer / partial / abstain), with one retrieval escalation when the first round is not good enough.

Switches (used by the ablation study, Req. 5):  use_decompose, use_verifier."""
from .multistep import MultiStep
from .evidence import build_report, render
from ..verify.verifier import Verifier, answerability, load_thresholds


class Investigator:
    def __init__(self, engine, nli=None, thresholds=None):
        self.engine, self.nli = engine, nli
        self.t = thresholds or load_thresholds()
        self.ms = MultiStep(engine)
        self.verifier = Verifier(nli, self.t)

    def ask(self, query, k=5, use_decompose=True, use_verifier=True, max_rounds=2):
        rounds = []
        for r in range(max_rounds):
            kk = k if r == 0 else 2 * k                       # escalation: retrieve deeper on the second round
            ret = self.ms.retrieve(query, kk, decompose_query=use_decompose)
            rep = build_report(self.engine, query, ret, self.nli)
            texts = [c["text"] for c in ret["merged"]]
            ctx = " ".join(f"{c['source']} {c['location']}" for c in ret["merged"])
            ans = answerability(self.engine, query, texts[:k])      # first k passages only (see answerability())
            rounds.append(dict(k=kk, answerability=round(ans, 3), n_missing=len(rep["missing"])))
            if not use_verifier or (ans >= self.t["tau_a"] and not rep["missing"]):
                break
        verification = []
        if use_verifier:
            kept = []
            for inf in rep["inferences"]:                     # every computed claim is re-checked before it is shown
                v = self.verifier.verify_inference(inf, texts)
                verification.append(v)
                if v["label"] == "supported":
                    kept.append(inf)
                else:
                    rep["missing"].append(f"inference withheld, failed verification: {inf['statement']}")
            rep["inferences"] = kept
            for f in rep["facts"][:3]:                        # headline facts are checked against ALL retrieved text
                verification.append(self.verifier.verify(f["text"], texts, ctx))
        if use_verifier and (ans < self.t["tau_a"] or not rep["facts"]):
            decision = "abstain"
        elif use_verifier and rep["missing"]:
            decision = "partial"
        else:
            decision = "answer"
        return dict(query=query, decision=decision, answerability=round(ans, 3), rounds=rounds, report=rep,
                    verification=verification, retrieval=ret)


def render_result(res):
    banner = {"answer": "ANSWER", "partial": "PARTIAL ANSWER (information is missing)",
              "abstain": "ABSTAIN: the corpus does not contain enough evidence"}[res["decision"]]
    head = f"## {banner}\nanswerability {res['answerability']} | retrieval rounds: {len(res['rounds'])}\n\n"
    if res["decision"] == "abstain":
        return head + "\n".join(f"- {m}" for m in res["report"]["missing"]) + "\n\n_Closest passages (not an answer):_\n" + \
            "\n".join(f"- {f['text'][:160]} _[{f['source']}]_" for f in res["report"]["facts"][:2])
    return head + render(res["report"])
