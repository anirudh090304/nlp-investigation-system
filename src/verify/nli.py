"""Wrapper around the fine-tuned NLI cross-encoder (models/nli_model, trained in notebooks/nli_finetune.ipynb).
Input format and label handling mirror the training notebook: tokenizer(premise, hypothesis, max_length=256) and
label names read from the model config (never assumed)."""
import math


class NLI:
    def __init__(self, path="models/nli_model", max_length=256, batch_size=16):
        import torch
        from transformers import AutoTokenizer, AutoModelForSequenceClassification
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(path)
        self.model = AutoModelForSequenceClassification.from_pretrained(path).eval()
        self.names = {int(i): l.lower() for i, l in self.model.config.id2label.items()}
        self.max_length, self.bs, self.cache = max_length, batch_size, {}

    def probs(self, pairs):
        """pairs: list of (premise, hypothesis) -> list of dict(entailment, neutral, contradiction)."""
        todo = [p for p in dict.fromkeys(pairs) if p not in self.cache]
        for i in range(0, len(todo), self.bs):
            b = todo[i:i + self.bs]
            enc = self.tok([p for p, _ in b], [h for _, h in b], truncation=True, max_length=self.max_length,
                           padding=True, return_tensors="pt")
            with self.torch.no_grad():
                pr = self.torch.softmax(self.model(**enc).logits, -1).tolist()
            for pair, row in zip(b, pr):
                self.cache[pair] = {self.names[j]: row[j] for j in range(len(row))}
        return [self.cache[p] for p in pairs]
