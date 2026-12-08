> **Rename note (2026-12-08).** This project was renamed from RetrievalLens to **PassageProbe** after the round 2 name screen (see NAME-CHECK-2026-12-08.md) found the working name blocked by an existing project and PassageProbe fully CLEAR. The research notes below are the original build-time record and keep the working name.

# RetrievalLens Research Notes

Date: 2026-12-08. Brief competitor scan and the differentiation this
project actually delivers. Claims below are limited to what the built
application does; anything else is marked as a gap.

## Competitors

### RAGAS (open source, Apache 2.0)
The standard RAG metrics library: faithfulness, answer relevancy, context
precision/recall, mostly computed with an LLM as judge, plus synthetic
test-set generation. It is a library, not a visual debugger: no chunk
explorer, no pipeline inspection UI, no local document workbench, and its
headline metrics cost LLM calls.

### DeepEval (open source, Apache 2.0; hosted Confident AI)
A pytest-style LLM evaluation framework with many metrics including RAG
metrics, oriented to CI gates. Strong for automated testing in a pipeline;
it does not set out to be an interactive, visual RAG debugging bench for
exploring chunking and retrieval behavior by hand.

### Arize Phoenix (source-available, Elastic License 2.0)
An observability platform built on OpenTelemetry tracing, with retrieval
relevance evaluation and an embedding-drift visualizer. Powerful for
tracing instrumented production systems; heavier to run, and oriented to
traces from an already-built application rather than to experimenting with
a corpus, chunking, and strategies in one local tool.

### LangSmith (commercial platform; SDKs open source)
LangChain's tracing, dataset, and evaluation platform. Hosted-first,
account-based, broad (agents, prompts, monitoring). Not a local, offline,
single-purpose RAG workbench.

### Adjacent smaller tools found during the name screen
- `retrieval-lab` (PyPI): benchmarks RAG retrieval configurations with
  HTML reports and failure attribution — the closest in spirit, CLI-first.
- `chunklab` (PyPI): compares chunking strategies with statistical gating.
- `raglens-cli` (PyPI): CLI for retrieval diagnostics.
- `vectorlens` (PyPI): local dashboard attributing hallucinated sentences
  to chunks, requires instrumenting your RAG code.
- `vbj1808/retrieval-lens` (GitHub, MCP server): logs retrieval steps from
  MCP agents for audit/replay — see the name check.

## Differentiation RetrievalLens actually delivers

1. **Pipeline-first visual debugging in one local tool.** Extraction,
   chunking, retrieval, context assembly, answer, and citation checking
   are separate, inspectable stages; the assembled context is shown
   verbatim. The competitors above each cover parts of this; none of the
   open-source ones combine chunk exploration, strategy comparison, claim
   inspection, and labeled evaluation in a single offline web app.
2. **Real retrieval in the demo.** The demo is a working system over
   bundled documents (BM25, vector, hybrid all live), including planted
   failure cases — an outdated policy that outranks the current one, a
   keyword-stuffed brochure, an unanswerable question. Nothing in the demo
   is a canned result.
3. **Deterministic metrics with labeled evidence.** Precision@K, Recall@K,
   and MRR against known relevant passages; no LLM judge anywhere in the
   default path, so numbers are reproducible and free to compute.
4. **Failure findings with labeled confidence.** The Investigator separates
   VERIFIED findings (with rank-level evidence) from SUSPECTED causes and
   RECOMMENDATIONS, instead of presenting heuristics as conclusions.
5. **Zero-infrastructure honesty about embeddings.** A built-in lexical
   embedder keeps the tool fully offline and is labeled as such, with a
   documented path to real embedding models.

## Gaps (not claimed)

- No production tracing/observability (Phoenix and LangSmith territory).
- No LLM-as-judge metric suite (RAGAS and DeepEval territory); the only
  generation-quality signal is reference passage coverage and the lexical
  citation heuristic, both labeled precisely.
- No CI integration yet; evaluation runs are saved and exportable, which
  is the foundation for one.
