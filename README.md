# PassageProbe

A lab bench for debugging retrieval-augmented generation (RAG) pipelines: watch how documents are chunked, compare retrieval strategies side by side, inspect the exact context a model would receive, and check every answer claim against its source passage.

![Python](https://img.shields.io/badge/python-3.12-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Language](https://img.shields.io/badge/language-Python-yellow)
[![CI](https://github.com/Aaronj87/passageprobe/actions/workflows/ci.yml/badge.svg)](https://github.com/Aaronj87/passageprobe/actions/workflows/ci.yml)

![PassageProbe Query Lab showing the pipeline stages, retrieved passages, and a citation-checked extractive answer](docs/screenshots/02-query-lab.png)

## Overview

RAG systems usually fail quietly. The answer sounds fine, but the retriever fetched the wrong passage, the chunking split a policy in half, or the model cited a source that does not support the claim. PassageProbe makes each stage visible and measurable: document extraction, chunking with adjustable size and overlap, keyword (BM25), vector, and hybrid retrieval, context assembly, answer generation, and citation verification, with per-stage timing and the actual data at every step.

Evaluation is built in rather than bolted on. A labeled dataset (each question names the document and the verbatim passage that should be retrieved) produces Recall@K, Precision@K, MRR, and citation coverage per configuration, so chunking and strategy choices are made from measurements, not vibes. The optimizer recommends the best measured configuration and tells you when the evidence is thin.

Everything runs locally and offline by default. No API keys, no model downloads, no external calls. One honest consequence: the default embedder is a deterministic feature-hashing embedder. It is lexical, not neural, and the UI badge says so. It is good enough to debug pipeline mechanics and compare configurations; plug in a real embedding endpoint (below) when you need semantic quality.

## Key features

- **Document library**: upload PDF, DOCX, Markdown, and text files (10 MB limit), with extraction you can inspect page by page.
- **Chunk Explorer**: see exactly how a document was split, with chunk size and overlap controls that re-chunk the corpus live.
- **Query Lab**: run one question through the full pipeline with stage timings, retrieved passages with BM25 and cosine scores, the assembled context, and the answer with claim-by-claim citation support.
- **Strategy Arena**: run the same question through BM25, vector, and hybrid retrieval side by side.
- **Citation Inspector**: every answer claim is matched against its cited passage and marked supported or unsupported. A citation shows where text came from; the inspector checks whether it actually backs the claim.
- **Evaluation harness**: labeled questions with gold passages; Recall@K, Precision@K, MRR, latency, and citation coverage per run, exportable as JSON and CSV, with a per-run HTML report.
- **Optimizer**: recommends the measured-best chunking and strategy configuration across saved runs, with an honesty note when few configurations have been measured.
- **Investigator findings**: label-driven diagnostics (for example, the gold passage was chunked away, or a stale document version outranked the current one).
- **Demo corpus included**: six fictional Northwind Logistics documents, including a trap the debugger is meant to catch: a 2024 travel policy and its 2026 replacement, plus a vendor promo page.

## Installation and Quick Start

Requirements: Python 3.12 (CI uses 3.12) and Git. Dependencies: Flask, pypdf, python-docx. No API key or model download is required for the default offline mode.

### Linux and macOS

```bash
git clone https://github.com/Aaronj87/passageprobe.git
cd passageprobe
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Or the launcher, which creates the virtualenv on first run:

```bash
bash run.sh
```

### Windows PowerShell

```powershell
git clone https://github.com/Aaronj87/passageprobe.git
cd passageprobe
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Or simply:

```powershell
.\run.ps1
```

Then open **http://127.0.0.1:5000** and click "Load demo corpus".

### Environment variables

All optional. The app is fully functional offline with none of them set.

| Variable | Purpose |
| --- | --- |
| `PASSAGEPROBE_PORT` | Port to bind (default 5000). |
| `PASSAGEPROBE_MAX_UPLOAD_BYTES` | Upload size limit (default 10 MB). |
| `PASSAGEPROBE_EMBED_BASE_URL`, `PASSAGEPROBE_EMBED_MODEL`, `PASSAGEPROBE_EMBED_API_KEY` | Use an OpenAI-compatible embeddings endpoint instead of the built-in lexical hashing embedder. |
| `PASSAGEPROBE_LLM_BASE_URL`, `PASSAGEPROBE_LLM_MODEL`, `PASSAGEPROBE_LLM_API_KEY` | Use an OpenAI-compatible chat model for generated answers instead of extractive answers. |

## Using PassageProbe

**Load the demo corpus.** Click "Load demo corpus" (or `POST /api/demo/seed`). Six fictional documents and a seven-question labeled evaluation dataset are installed.

**Debug a question.** In the Query Lab, pick a demo question or type your own. The stage strip shows indexing, retrieval, context assembly, answer, and citation check timings. Click any claim in the answer to inspect its source passage.

**Compare strategies.** The Strategy Arena runs one question through BM25, vector, and hybrid retrieval so you can see where they disagree.

**Measure a configuration.** In Evaluation, run the dataset against the current chunk size, overlap, top K, and strategy. Change one variable, run again, and compare Recall@K and MRR across runs. The Optimizer tab summarizes which measured configuration did best.

**Use your own documents.** Upload through the Library tab. Extraction supports PDF, DOCX, Markdown, and plain text.

## Screenshots

Document library with the demo corpus loaded:

![Document library](docs/screenshots/01-library.png)

Evaluation run with retrieval metrics per configuration:

![Evaluation results](docs/screenshots/03-evaluation.png)

Chunk Explorer showing how a document was split:

![Chunk Explorer](docs/screenshots/04-chunk-explorer.png)

## Technology stack

- Python 3.12, Flask 3, pypdf, python-docx
- BM25 implemented in-project (`passageprobe/bm25.py`); deterministic hashing embedder for offline vector retrieval
- SQLite for documents, chunks, and evaluation runs
- Vanilla HTML, CSS, and JavaScript frontend
- pytest for tests, GitHub Actions for CI

## Architecture

- `app.py` is the Flask application and REST API, including upload handling with a size cap.
- `passageprobe/pipeline.py` orchestrates the stages: index, retrieve, assemble context, answer, check citations.
- `passageprobe/chunking.py`, `passageprobe/bm25.py`, `passageprobe/embedders.py`, and `passageprobe/retrieval.py` are the retrieval core. Strategies are keyword, vector, and hybrid.
- `passageprobe/citations.py` verifies answer claims against cited passages. `passageprobe/metrics.py` computes Recall@K, Precision@K, MRR, and coverage.
- `passageprobe/investigator.py` produces label-driven findings. `passageprobe/extract.py` handles PDF, DOCX, Markdown, and text extraction.
- `passageprobe/llm.py` is the optional OpenAI-compatible answer client. `passageprobe/store.py` is the SQLite layer. `METHODOLOGY.md` documents how metrics and findings are defined.

## API summary

| Endpoint | Purpose |
| --- | --- |
| `GET/POST /api/documents`, `GET /api/documents/<id>`, `GET /api/documents/<id>/chunks` | Document library and chunk inspection |
| `POST /api/demo/seed` | Load the demo corpus and evaluation dataset |
| `POST /api/query` | Run one question through the pipeline |
| `POST /api/arena` | Compare retrieval strategies on one question |
| `POST /api/citations` | Check claims in an answer against passages |
| `GET /api/eval/dataset`, `POST /api/eval/run`, `GET /api/eval/runs` | Evaluation dataset and runs |
| `GET /api/optimizer` | Measured-best configuration recommendation |
| `GET /api/export/run/<id>.json` / `.csv`, `GET /api/report/run/<id>` | Export or report an evaluation run |

## Running the tests

```bash
python -m pytest -q
```

The suite (20 tests) covers chunking, BM25, the hashing embedder, citation checking, metrics, and the HTTP API end to end against the demo corpus.

## Security and privacy

- **Local and offline by default.** Binds to 127.0.0.1, no accounts, no telemetry, no external calls unless you configure an embeddings or LLM endpoint.
- **Uploads are bounded**: a 10 MB default size cap and a fixed set of document types. Uploaded documents are treated as untrusted content and rendered as text, never as markup.
- **Your documents stay on your machine** in a local SQLite database under `data/`. Nothing is uploaded anywhere by the app itself.
- See [SECURITY.md](SECURITY.md) for the full notes.

## Current limitations

- The default embedder is lexical feature hashing, not a neural model. It demonstrates and debugs pipeline behavior; it will not match a real embedding model on semantic similarity. Use the optional embeddings endpoint for that.
- Extractive answers (the offline default) stitch retrieved text together; they are for inspecting retrieval, not for polished prose.
- The demo evaluation dataset is small (seven questions). It demonstrates the harness; serious tuning needs a larger labeled set from your own corpus.
- Single-user local tool; no authentication or sharing features.

## License

MIT. See [LICENSE](LICENSE).
