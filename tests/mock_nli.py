"""Lexical stand-in for the NLI model, used ONLY to test plumbing offline (never for reported results)."""
from src.reasoning.textutil import content_stems, fact_numbers, close

class MockNLI:
    def probs(self, pairs):
        out = []
        for prem, hyp in pairs:
            h, p = content_stems(hyp), content_stems(prem)
            ov = len(h & p) / max(len(h), 1)
            hn, pn = fact_numbers(hyp), fact_numbers(prem)
            miss = sum(not any(close(a["value"], b["value"], 0.03) for b in pn) for a in hn)
            if ov >= 0.5 and miss == 0:   out.append(dict(entailment=0.9, neutral=0.08, contradiction=0.02))
            elif ov >= 0.5 and miss > 0:  out.append(dict(entailment=0.05, neutral=0.15, contradiction=0.8))
            else:                         out.append(dict(entailment=0.05, neutral=0.9, contradiction=0.05))
        return out
