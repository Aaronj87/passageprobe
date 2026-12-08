"""Retrieval and answer metrics. Every function returns None when the data
needed to compute it does not exist, and the UI shows 'n/a' rather than a
fabricated number."""


def precision_at_k(retrieved_relevant_flags, k):
    """relevant-in-top-k / k. flags: list of bools in rank order."""
    if k <= 0:
        return None
    top = retrieved_relevant_flags[:k]
    return sum(1 for f in top if f) / k


def recall_at_k(retrieved_relevant_flags, k, total_relevant):
    """relevant-in-top-k / total relevant chunks. None when nothing is relevant."""
    if total_relevant <= 0 or k <= 0:
        return None
    top = retrieved_relevant_flags[:k]
    return sum(1 for f in top if f) / total_relevant


def reciprocal_rank(retrieved_relevant_flags):
    """1 / rank of the first relevant result (1-based), 0 when none retrieved."""
    for i, flag in enumerate(retrieved_relevant_flags):
        if flag:
            return 1.0 / (i + 1)
    return 0.0


def mean(values):
    vals = [v for v in values if v is not None]
    if not vals:
        return None
    return sum(vals) / len(vals)


def summarize(per_question):
    """Aggregate per-question metric dicts into a run summary."""
    return {
        "precision_at_k": mean([q.get("precision_at_k") for q in per_question]),
        "recall_at_k": mean([q.get("recall_at_k") for q in per_question]),
        "mrr": mean([q.get("mrr") for q in per_question]),
        "citation_coverage": mean([q.get("citation_coverage") for q in per_question]),
        "reference_passage_coverage": mean(
            [q.get("reference_passage_coverage") for q in per_question]
        ),
        "mean_latency_ms": mean([q.get("latency_ms") for q in per_question]),
        "questions": len(per_question),
    }
