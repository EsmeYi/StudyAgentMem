"""Pure-Python TF-IDF retrieval (no embedding API)."""
import math
import re
from collections import Counter


def _tok(s):
    return re.findall(r"[a-z0-9\\]+", s.lower())


class TfidfIndex:
    def __init__(self, docs):
        self.docs = docs
        toks = [Counter(_tok(d)) for d in docs]
        df = Counter()
        for t in toks:
            df.update(t.keys())
        n = len(docs)
        self.idf = {w: math.log((n + 1) / (c + 1)) + 1 for w, c in df.items()}
        self.vecs = [self._vec(t) for t in toks]

    def _vec(self, counter):
        v = {w: c * self.idf.get(w, 0.0) for w, c in counter.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {w: x / norm for w, x in v.items()}

    def top(self, query, k):
        q = self._vec(Counter(_tok(query)))
        scores = [(sum(x * v.get(w, 0.0) for w, x in q.items()), i)
                  for i, v in enumerate(self.vecs)]
        scores.sort(reverse=True)
        return [i for _, i in scores[:k]]
