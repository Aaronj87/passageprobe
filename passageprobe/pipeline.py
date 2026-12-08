"""Query pipeline orchestration: retrieval -> context assembly -> answer ->
evaluation, with per-stage timing for the Pipeline Visualizer."""
import re
import time

from . import citations as cit
from . import metrics
from .investigator import investigate, relevant_chunk_ids
from .text import content_tokens

ANSWER_CHUNKS = 3  # passages used to assemble the extractive answer
_SENTENCE_RE = re.compile(r"[^.!?]+[.!?]")


def assemble_context(top_results):
    """The exact context block handed to the answer stage, verbatim."""
    blocks = []
    for i, r in enumerate(top_results, start=1):
        blocks.append(f"[{i}] ({r['document_name']}, chunk {r['idx']})\n{r['text']}")
    return "\n\n".join(blocks)


def extractive_answer(query, top_results):
    """Offline answer mode: pick, from each of the top passages, the sentence
    sharing the most content tokens with the query, and present those
    sentences with numbered citations. No language model is involved; the
    UI labels this EXTRACTIVE."""
    query_tokens = set(content_tokens(query))
    lines = []
    for i, r in enumerate(top_results[:ANSWER_CHUNKS], start=1):
        sentences = _SENTENCE_RE.findall(r["text"])
        if not sentences:
            sentences = [r["text"]]
        best = max(
            sentences,
            key=lambda s: len(query_tokens & set(content_tokens(s))),
        )
        lines.append(f"{best.strip()} [{i}]")
    return " ".join(lines)


def run_query(index, query, strategy="hybrid", k=5, chunk_size=500, overlap=80,
              eval_item=None, answer_mode="extractive", llm_answer=None):
    """Run one query end to end. Returns a dict with results (top-k), the
    full ranking, stage timings, the assembled context, the answer with
    claim analysis, investigator findings, and metrics when eval labels
    are available."""
    stages = []
    t0 = time.perf_counter()
    index.build(chunk_size, overlap)
    stages.append({"stage": "index", "ms": round((time.perf_counter() - t0) * 1000, 3),
                   "detail": f"{len(index.chunks)} chunks, chunk_size={chunk_size}, overlap={overlap}, embedder={index.embedder.name}"})

    t0 = time.perf_counter()
    full_ranking, latency_ms = index.search(query, strategy=strategy, k=k)
    stages.append({"stage": "retrieval", "ms": round(latency_ms, 3),
                   "detail": f"strategy={strategy}"})
    _ = t0
    top = full_ranking[:k]

    t0 = time.perf_counter()
    context = assemble_context(top)
    stages.append({"stage": "context_assembly", "ms": round((time.perf_counter() - t0) * 1000, 3),
                   "detail": f"{len(top)} passages, {len(context)} characters"})

    t0 = time.perf_counter()
    if answer_mode == "llm" and llm_answer is not None:
        answer = llm_answer
        answer_label = "LLM"
    else:
        answer = extractive_answer(query, top)
        answer_label = "EXTRACTIVE (no language model)"
    stages.append({"stage": "answer", "ms": round((time.perf_counter() - t0) * 1000, 3),
                   "detail": answer_label})

    t0 = time.perf_counter()
    claims = cit.analyze_claims(answer, top)
    coverage = cit.citation_coverage(claims)
    stages.append({"stage": "citation_check", "ms": round((time.perf_counter() - t0) * 1000, 3),
                   "detail": f"{len(claims)} claims, coverage={coverage}"})

    result = {
        "query": query,
        "strategy": strategy,
        "k": k,
        "chunk_size": chunk_size,
        "overlap": overlap,
        "embedder": index.embedder.name,
        "results": top,
        "full_ranking": full_ranking,
        "full_ranking_size": len(full_ranking),
        "latency_ms": round(latency_ms, 3),
        "context": context,
        "answer": answer,
        "answer_mode": answer_label,
        "claims": claims,
        "citation_coverage": coverage,
        "stages": stages,
        "metrics": None,
    }

    if eval_item is not None:
        rel_ids = relevant_chunk_ids(index.chunks, eval_item.get("relevant", []))
        flags = [r["chunk_id"] in rel_ids for r in full_ranking]
        top_context_ids = {r["chunk_id"] for r in top}
        covered = len(rel_ids & top_context_ids)
        result["metrics"] = {
            "precision_at_k": metrics.precision_at_k(flags, k),
            "recall_at_k": metrics.recall_at_k(flags, k, len(rel_ids)),
            "mrr": metrics.reciprocal_rank(flags) if rel_ids else None,
            "citation_coverage": coverage,
            # For the extractive answer, "correctness" is measured precisely
            # as the share of labeled relevant passages that reached the
            # assembled context. It is not a general answer-quality judge.
            "reference_passage_coverage": (covered / len(rel_ids)) if rel_ids else None,
            "latency_ms": round(latency_ms, 3),
            "relevant_chunks": len(rel_ids),
        }
        result["relevant_chunk_ids"] = sorted(rel_ids)

    result["findings"] = investigate(
        result, eval_item=eval_item, all_chunks=index.chunks
    )
    return result
