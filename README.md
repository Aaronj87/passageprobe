# PassageProbe

**A visual debugging, evaluation, and optimization platform for retrieval-augmented generation (RAG) systems.**

> **A note on the name.** This project was renamed to **PassageProbe** on
> 2026-12-08. Its original working name, "RetrievalLens," was rated
> CAUTION (strong) in the pre-publication name check
> (NAME-CHECK-2026-12-08.md): an existing open-source MCP server,
> `vbj1808/retrieval-lens`, already uses that exact name in the RAG
> retrieval debugging space. PassageProbe was fully screened in round 2
> of that check and came back CLEAR, with nothing using the exact name
> in any field. Nothing has been published.

PassageProbe is not another chatbot over your documents. It is a lab bench for the RAG pipeline itself: upload documents, watch how they are extracted and chunked, run the same question through keyword, semantic, and hybrid retrieval side by side, inspect the exact context that would be handed to a model, check every answer claim against its source passage, and measure retrieval quality against labeled relevant passages.

Everything runs **locally and offline by default**. No API keys, no model downloads, no external calls. The demo corpus is real retrieval over bundled documents, not canned results.

![PassageProbe pipeline diagram](docs/architecture.svg)

## Screenshots

<!-- TODO (publication): replace these labeled placeholders with real captures. -->
- `[Screenshot placeholder: Query Lab — pipeline stages, retrieved passages, claim inspection]`
- `[Screenshot placeholder: Chunk Explorer — chunk grid with retrieved chunks outlined]`
- `[Screenshot placeholder: Strategy Arena — BM25 vs semantic vs hybrid side by side]`
- `[Screenshot placeholder: Quality Dashboard — saved evaluation runs and optimizer]`

## Quickstart

```sh
./run.sh
# or: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python app.py
```

Open http://127.0.0.1:5000 and click **Load demo corpus**. The demo loads six bundled documents from a fictional company (Northwind Logistics) plus a labeled evaluation set, and every feature works immediately.

## What you can do

- **Library** — upload PDF, TXT, Markdown, or DOCX (validated by content, not just extension; 10 MB default limit). Inspect the extracted text, character/word counts, and per-page text for PDFs.
- **Chunk Explorer** — see exactly how the active chunk size and overlap slice each document, with character offsets. Change the configuration and the slicing changes; chunks retrieved by your last query are outlined.
- **Query Lab** — run a question and see the full pipeline: index → retrieval → context assembly → answer → citation check, each stage timed. The assembled context is shown **verbatim**. Answers default to an **extractive** mode (sentences lifted from the top passages with numbered citations, no language model involved, labeled as such).
- **Retrieval Strategy Arena** — one query through BM25, semantic, and hybrid retrieval side by side, with scores, latency, top-K overlap, and per-strategy metrics when the question is labeled.
- **Citation Inspector** — click any answer claim to see its best-matching source passage. Claims with weak support are flagged **POTENTIALLY UNSUPPORTED** for human review. You can also paste an answer from your own LLM and check it against the retrieved passages. A citation shows where text came from; it does not prove a claim is correct.
- **Failure Investigator** — deterministic findings on every labeled query, labeled **VERIFIED** (provable from labels, the full ranking, or the support heuristic), **SUSPECTED** (a pattern, e.g. conflicting values in retrieved passages, weak top scores), or **RECOMMENDATION**. It catches, with evidence: relevant chunks ranked below the top-K cutoff, relevant passages split across chunk boundaries, questions the corpus cannot answer, and unsupported claims.
- **Quality Dashboard** — run the bundled evaluation set across chunk/retrieval configurations. Every run is saved to SQLite with its complete configuration (chunk size, overlap, strategy, K, embedder, dataset version). Metrics: Precision@K, Recall@K, MRR, citation coverage, reference passage coverage, latency. Export any run as JSON or CSV, or open a printable HTML report.
- **Configuration Optimizer** — reads the saved runs and names the **measured-best** configuration by Recall@K (ties broken by latency), showing the evidence table it came from. It never claims a configuration is "optimal", and it says so when only one configuration has been measured.

## The demo corpus teaches on purpose

The bundled Northwind Logistics documents contain planted retrieval challenges:

- An **outdated 2024 travel policy** sits next to the current 2026 policy with different hotel caps and per diem amounts. For the per diem question, the outdated document currently ranks first in all three strategies — the Investigator flags the conflict, and the metrics show why ranking position matters.
- A **keyword-stuffed vendor brochure** repeats "travel hotel booking discount" without containing a single policy fact, to trap naive keyword retrieval.
- A question about **pet insurance** that no document answers, demonstrating missing-context detection.
- A long handbook passage about the remote-work stipend that small chunk sizes split across boundaries.

## Embeddings without downloads

The default embedder is built in: a deterministic 256-dimension **feature-hashing lexical embedder** (unigrams + bigrams, signed hashing, TF weighting, L2-normalized). It is honestly labeled in the UI as a local lexical embedder, **not a neural embedding model** — it captures word and word-pair overlap, not deep semantics. An OpenAI-compatible embeddings endpoint can be configured instead (environment variables only); see [METHODOLOGY.md](METHODOLOGY.md).

## Optional LLM answers

Set `PASSAGEPROBE_LLM_BASE_URL`, `PASSAGEPROBE_LLM_MODEL`, and `PASSAGEPROBE_LLM_API_KEY` to enable an LLM answer mode against any OpenAI-compatible chat endpoint (including local servers such as Ollama or LM Studio). It is off by default, never used by the demo or tests, and the UI warns that document context will be sent to the configured endpoint. API keys are read from the environment only and are never stored in the database or exports.

## Methodology

Chunking method, the BM25 variant, the local embedder design and its limits, the hybrid fusion formula, every metric formula, and the citation heuristic with its limits are documented in [METHODOLOGY.md](METHODOLOGY.md). Privacy and upload safety are in [SECURITY.md](SECURITY.md). How this compares to RAGAS, DeepEval, Phoenix, and LangSmith is in [RESEARCH.md](RESEARCH.md).

## Tests

```sh
.venv/bin/python -m pytest tests/ -q
```

20 tests, all offline: extraction (including generated PDF and DOCX fixtures), chunking math, hand-verified BM25 scores, embedder determinism, hybrid fusion, hand-checked metrics, citation flagging, investigator findings, optimizer behavior, upload validation, XSS-inert document handling, and demo seeding/retrieval.

## Limitations (stated plainly)

- The local embedder is lexical, not neural; "semantic" retrieval here means vector cosine over that embedder unless you configure a real embedding endpoint.
- The vector index is an exact in-memory scan, designed for developer-scale corpora, not millions of chunks. The adapter point for an ANN index is documented in METHODOLOGY.md.
- Answer "correctness" is reported only as **reference passage coverage** (how much of the labeled evidence reached the context), never as a general quality judgment.
- The conflict detector is a heuristic over shared context words and differing numbers; its findings are labeled SUSPECTED.
- Single-user local tool; no authentication. Do not expose it to a network you do not trust.

## License

MIT. See [LICENSE](LICENSE).
