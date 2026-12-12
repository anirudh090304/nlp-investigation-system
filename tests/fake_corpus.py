"""Approximate corpus for OFFLINE plumbing tests only: unique premise passages of the NLI files (real text from the
13 documents, but only passages around numeric sentences). NOT used for any reported result."""
import json, os

class FakeStore:
    def __init__(self, nli_dir="data/nli"):
        seen, rows = {}, []
        for f in ("train", "val", "test_heldout"):
            for l in open(os.path.join(nli_dir, f + ".jsonl"), encoding="utf-8"):
                r = json.loads(l)
                src = r["doc"].replace("\\", "/").split("/")[-1]
                if r["premise"] not in seen:
                    seen[r["premise"]] = 1
                    rows.append((len(rows) + 1, r["premise"], "passage", src, None, "x"))
        self.rows = rows
    def chunks(self):
        return self.rows
