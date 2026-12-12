"""Multi-step retrieval (Req. D): decompose -> retrieve per sub-question -> bridge pronouns -> merge.

Merging is round-robin over the sub-question rankings, so every sub-question is guaranteed slots in the final
evidence set (a plain top-k over the whole question can be filled by one sub-question only).
If the user asks whether sources agree, at most `max_per_source` chunks per document are kept in the top slots,
so evidence from a second source can surface (source diversification)."""
from .decompose import decompose, bridge_terms
from .textutil import sentences, content_stems, stem, tokens


def best_sentence(chunk_text, query):
    q = content_stems(query)
    ss = sentences(chunk_text) or [chunk_text]
    return max(ss, key=lambda s: len(q & content_stems(s)))


def diversify(results, k, max_per_source=2):
    out, per = [], {}
    for r in results:
        if per.get(r["source"], 0) < max_per_source:
            out.append(r); per[r["source"]] = per.get(r["source"], 0) + 1
        if len(out) == k:
            return out
    for r in results:                      # fill remaining slots by score if sources ran out
        if r not in out:
            out.append(r)
        if len(out) == k:
            break
    return out


class MultiStep:
    def __init__(self, engine, mode="auto"):
        self.engine, self.mode = engine, mode

    def single_pass(self, query, k=5):
        return self.engine.search(query, k, self.mode)[1]

    def retrieve(self, query, k=5, decompose_query=True, pool=10, merge="rrf_full"):
        """merge: 'round_robin' (sub-questions only) | 'rrf_full' (RRF over sub-questions AND the whole question)."""
        plan = decompose(query) if decompose_query else dict(
            base=query, subqueries=[dict(text=query, bridge=False)], ops=[], agree=False, rules=[])
        subs, prev = [], None
        for i, sq in enumerate(plan["subqueries"]):
            text = sq["text"]
            if sq["bridge"] and prev is not None:        # hop 2 depends on hop 1: add bridge entities to the query
                text = text + " " + " ".join(bridge_terms(prev["text"], best_sentence(prev["results"][0]["text"], prev["text"]))
                                             if prev["results"] else [])
            _, res = self.engine.search(text, pool, self.mode)
            prev = dict(text=sq["text"], results=res)
            subs.append(dict(text=sq["text"], searched=text, results=res))
        if len(subs) > 1:
            k = max(k, 3 * len(subs))                    # evidence budget grows with the number of sub-questions
        if merge == "rrf_full" and len(subs) > 1:
            full = self.engine.search(query, pool, self.mode)[1]
            rankings = [full] + [s["results"] for s in subs]
            score, byid = {}, {}
            for ri, res in enumerate(rankings):          # RRF: sum 1/(60+rank); sub-question i has index ri-1
                for rank, r in enumerate(res, 1):
                    score[r["chunk_id"]] = score.get(r["chunk_id"], 0.0) + 1.0 / (60 + rank)
                    byid.setdefault(r["chunk_id"], {**r, "from_sub": ri - 1})
            merged = [byid[c] for c, _ in sorted(score.items(), key=lambda x: -x[1])]
            if plan["agree"]:
                merged = diversify(merged, k)
            return dict(plan=plan, subs=subs, merged=merged[:k])
        merged, seen = [], set()
        for rank in range(pool):                         # round-robin merge
            for si, s in enumerate(subs):
                if rank < len(s["results"]):
                    r = s["results"][rank]
                    if r["chunk_id"] not in seen:
                        seen.add(r["chunk_id"]); merged.append({**r, "from_sub": si})
        if plan["agree"]:
            merged = diversify(merged, k)
        return dict(plan=plan, subs=subs, merged=merged[:k])
