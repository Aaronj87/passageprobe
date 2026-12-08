"""Claim-to-source mapping and citation support heuristics.

A claim is a single answer sentence. Its support score against a chunk is
the fraction of the claim's content tokens (stopwords removed) that appear
in the chunk. A claim whose best support score is below SUPPORT_THRESHOLD
is flagged POTENTIALLY UNSUPPORTED. This is a lexical heuristic only: a
citation shows where text came from, it does not prove a claim is correct.
"""
import re

from .text import content_tokens

SUPPORT_THRESHOLD = 0.35

_SENTENCE_RE = re.compile(r"[^.!?]+[.!?]?")
_CITE_RE = re.compile(r"\[(\d+)\]")


def split_claims(answer_text):
    """Split answer text into claims, keeping any [n] citation markers."""
    claims = []
    for raw in _SENTENCE_RE.findall(answer_text or ""):
        text = raw.strip()
        if text:
            claims.append(text)
    return claims


def support_score(claim, chunk_text):
    claim_tokens = set(content_tokens(claim))
    if not claim_tokens:
        return 0.0
    chunk_tokens = set(content_tokens(chunk_text))
    return len(claim_tokens & chunk_tokens) / len(claim_tokens)


def analyze_claims(answer_text, chunks):
    """chunks: list of dicts with at least 'text'. Returns one dict per claim:
    {claim, cited: [chunk indexes from [n] markers], best_chunk, support,
     supported: bool}."""
    results = []
    for claim in split_claims(answer_text):
        cited = [int(m) - 1 for m in _CITE_RE.findall(claim)]
        best_idx, best_score = None, 0.0
        for i, chunk in enumerate(chunks):
            score = support_score(claim, chunk.get("text", ""))
            if score > best_score:
                best_idx, best_score = i, score
        results.append(
            {
                "claim": claim,
                "cited": [c for c in cited if 0 <= c < len(chunks)],
                "best_chunk": best_idx,
                "support": round(best_score, 4),
                "supported": best_score >= SUPPORT_THRESHOLD,
            }
        )
    return results


def citation_coverage(analysis):
    """Fraction of claims with a mapped supporting source. None if no claims."""
    if not analysis:
        return None
    return sum(1 for a in analysis if a["supported"]) / len(analysis)
