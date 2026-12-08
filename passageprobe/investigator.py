"""RAG Failure Investigator: deterministic checks over a query result.

Every finding carries a level:
- VERIFIED:      provable from the data in hand (evaluation labels, the full
                 ranking, or the claim-support heuristic output).
- SUSPECTED:     a pattern that suggests a cause but does not prove it.
- RECOMMENDATION: a suggested next step tied to another finding.

Suspected causes are never presented as facts anywhere in the UI.
"""
import re

from .text import content_tokens, normalized

WEAK_BM25 = 1.0       # top BM25 score below this is weak lexical evidence
WEAK_COSINE = 0.08    # top cosine below this is weak vector evidence
_NUMBER_RE = re.compile(r"\$?\d[\d,]*(?:\.\d+)?\s?(?:days|nights|hours|%|percent|years|months)?")


def _finding(level, kind, message, evidence=None):
    return {"level": level, "kind": kind, "message": message, "evidence": evidence or {}}


def relevant_chunk_ids(chunks, relevant_specs):
    """A chunk is relevant when it contains one of the labeled relevant
    snippets (whitespace-normalized substring match, with a token
    containment fallback at 0.8)."""
    ids = set()
    for chunk in chunks:
        norm_text = normalized(chunk["text"])
        chunk_tokens = set(content_tokens(chunk["text"]))
        for spec in relevant_specs:
            snippet = normalized(spec.get("snippet", ""))
            if not snippet:
                continue
            if spec.get("document_name") and chunk.get("document_name") != spec["document_name"]:
                continue
            if snippet in norm_text:
                ids.add(chunk["id"])
                break
            snip_tokens = set(content_tokens(spec.get("snippet", "")))
            if snip_tokens and len(snip_tokens & chunk_tokens) / len(snip_tokens) >= 0.8:
                ids.add(chunk["id"])
                break
    return ids


def _snippet_split_across_chunks(chunks, spec):
    """True when the labeled snippet is not fully inside any one chunk, but
    its head and tail appear in two different chunks of the same document:
    the passage was cut by a chunk boundary."""
    snippet = normalized(spec.get("snippet", ""))
    if len(snippet) < 60:
        return False
    head, tail = snippet[:50], snippet[-50:]
    head_in, tail_in = set(), set()
    whole = False
    for chunk in chunks:
        if spec.get("document_name") and chunk.get("document_name") != spec["document_name"]:
            continue
        norm_text = normalized(chunk["text"])
        if snippet in norm_text:
            whole = True
        if head in norm_text:
            head_in.add(chunk["id"])
        if tail in norm_text:
            tail_in.add(chunk["id"])
    return (not whole) and bool(head_in) and bool(tail_in) and head_in != tail_in


def _suspected_conflicts(top_chunks):
    """Two retrieved chunks that share context words but state different
    numbers for the same measure are a suspected conflict (for example an
    outdated policy next to the current one)."""
    findings = []
    for i in range(len(top_chunks)):
        for j in range(i + 1, len(top_chunks)):
            a, b = top_chunks[i], top_chunks[j]
            shared = set(content_tokens(a["text"])) & set(content_tokens(b["text"]))
            if len(shared) < 4:
                continue
            nums_a = set(_NUMBER_RE.findall(a["text"].lower()))
            nums_b = set(_NUMBER_RE.findall(b["text"].lower()))
            differing = {n for n in nums_a if n not in nums_b} | {
                n for n in nums_b if n not in nums_a
            }
            if nums_a and nums_b and differing and (nums_a & nums_b) != nums_a:
                findings.append(
                    _finding(
                        "SUSPECTED",
                        "conflicting_sources",
                        "Retrieved passages share context but state different "
                        f"values ({a['document_name']} vs {b['document_name']}), "
                        "which can indicate an outdated or conflicting source.",
                        {"documents": [a["document_name"], b["document_name"]]},
                    )
                )
                return findings
    return findings


def investigate(query_result, eval_item=None, all_chunks=None):
    """query_result: the pipeline result dict. eval_item: optional labeled
    evaluation item with 'relevant' specs. all_chunks: every chunk under the
    active configuration (needed for split-passage checks)."""
    findings = []
    results = query_result["results"]
    k = query_result["k"]
    top = results[:k]
    strategy = query_result["strategy"]

    if not results:
        findings.append(
            _finding("VERIFIED", "empty_index", "The index contains no chunks; nothing can be retrieved.")
        )
        return findings

    # Weak context: top score under the strategy's weak-evidence threshold.
    top_score = top[0]["score"] if top else 0.0
    weak = (strategy == "bm25" and top_score < WEAK_BM25) or (
        strategy in ("semantic", "hybrid") and top[0]["cosine"] < WEAK_COSINE
    ) if top else True
    if weak:
        findings.append(
            _finding(
                "SUSPECTED",
                "weak_context",
                f"Top retrieved score is low for {strategy} retrieval, so the "
                "assembled context may not actually cover the question.",
                {"top_score": top_score},
            )
        )

    findings.extend(_suspected_conflicts(top))

    # Unsupported claims in the generated answer.
    for claim in query_result.get("claims", []):
        if not claim["supported"]:
            findings.append(
                _finding(
                    "VERIFIED",
                    "unsupported_claim",
                    "An answer claim has no supporting passage among the "
                    "retrieved chunks and is flagged for human review: "
                    f"\"{claim['claim'][:120]}\"",
                    {"support": claim["support"]},
                )
            )

    # Label-driven checks.
    if eval_item is not None:
        specs = eval_item.get("relevant", [])
        if not specs:
            findings.append(
                _finding(
                    "VERIFIED",
                    "no_relevant_document",
                    "The evaluation set labels no relevant passage for this "
                    "question: the corpus does not contain the answer "
                    "(missing context), so any confident answer would be "
                    "unsupported.",
                )
            )
        else:
            rel_ids = relevant_chunk_ids(all_chunks or [], specs)
            full = query_result.get("full_ranking") or results
            retrieved_ids = [r["chunk_id"] for r in full]
            top_ids = set(retrieved_ids[:k])
            if rel_ids and not (rel_ids & top_ids):
                rank = min(
                    (retrieved_ids.index(cid) + 1 for cid in rel_ids if cid in retrieved_ids),
                    default=None,
                )
                if rank is not None:
                    findings.append(
                        _finding(
                            "VERIFIED",
                            "recall_miss_below_k",
                            f"A labeled relevant chunk exists in the index but "
                            f"ranked #{rank}, below the top-{k} cutoff, so it "
                            "never reached the context.",
                            {"rank": rank, "k": k},
                        )
                    )
                    findings.append(
                        _finding(
                            "RECOMMENDATION",
                            "raise_k_or_change_strategy",
                            "Raise K, switch strategy, or adjust chunking and "
                            "re-run the evaluation to see whether the relevant "
                            "chunk enters the context.",
                        )
                    )
                else:
                    findings.append(
                        _finding(
                            "VERIFIED",
                            "relevant_not_retrieved",
                            "No labeled relevant chunk appears anywhere in "
                            "the full ranking for this query.",
                        )
                    )
            for spec in specs:
                if all_chunks and _snippet_split_across_chunks(all_chunks, spec):
                    findings.append(
                        _finding(
                            "VERIFIED",
                            "passage_split_by_chunking",
                            "A labeled relevant passage is split across a "
                            "chunk boundary under the current chunk size and "
                            "overlap, so no single chunk contains the whole "
                            "answer.",
                            {"document": spec.get("document_name")},
                        )
                    )
                    findings.append(
                        _finding(
                            "RECOMMENDATION",
                            "adjust_chunking",
                            "Increase chunk size or overlap and re-run: the "
                            "split passage is a chunking configuration "
                            "problem, not a retrieval problem.",
                        )
                    )
                    break
    return findings
