"""Okapi BM25 over chunk texts.

Variant: standard Okapi BM25 with k1 = 1.5, b = 0.75 and the
Robertson-style idf with a +1 inside the log so idf is never negative:

    idf(t) = ln(1 + (N - df(t) + 0.5) / (df(t) + 0.5))
    score(d, q) = sum over query terms of
        idf(t) * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * |d| / avgdl))
"""
import math
from collections import Counter

from .text import tokenize

K1 = 1.5
B = 0.75


class BM25Index:
    def __init__(self, docs_tokens):
        """docs_tokens: list of token lists, aligned with the caller's chunk order."""
        self.docs = docs_tokens
        self.n = len(docs_tokens)
        self.doc_len = [len(d) for d in docs_tokens]
        self.avgdl = (sum(self.doc_len) / self.n) if self.n else 0.0
        self.tf = [Counter(d) for d in docs_tokens]
        df = Counter()
        for d in docs_tokens:
            for term in set(d):
                df[term] += 1
        self.idf = {
            term: math.log(1.0 + (self.n - freq + 0.5) / (freq + 0.5))
            for term, freq in df.items()
        }

    def score(self, query_text):
        """Return a list of BM25 scores aligned with the indexed documents."""
        scores = [0.0] * self.n
        if self.n == 0 or self.avgdl == 0:
            return scores
        for term in set(tokenize(query_text)):
            idf = self.idf.get(term)
            if idf is None:
                continue
            for i in range(self.n):
                tf = self.tf[i].get(term, 0)
                if tf == 0:
                    continue
                denom = tf + K1 * (1.0 - B + B * self.doc_len[i] / self.avgdl)
                scores[i] += idf * (tf * (K1 + 1.0)) / denom
        return scores
