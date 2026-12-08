# Security and Privacy

## Privacy model

- PassageProbe runs locally. Documents, extracted text, chunks, and
  evaluation results are stored in a local SQLite file (`data/`) and are
  never transmitted anywhere by the default configuration.
- The only features that can send data out are the **optional** external
  endpoints, both configured by the operator through environment variables:
  - `PASSAGEPROBE_EMBED_*`: sends document and query text to an
    OpenAI-compatible embeddings endpoint.
  - `PASSAGEPROBE_LLM_*`: sends the assembled context (document passages)
    and the question to an OpenAI-compatible chat endpoint.
  Both are off by default, neither is used by the demo or the tests, and
  the UI labels LLM mode and shows which model is configured. Do not point
  either at an external service with private documents unless that is an
  explicit, informed decision.
- API keys are read from environment variables only. They are never
  written to the database, exports, logs, or the UI.

## Untrusted documents

Uploaded documents and retrieved text are treated as untrusted data:

- All document and answer text is escaped before rendering in the web UI;
  the frontend renders document content via `textContent`/`esc()` only.
- Document content is never executed, never interpreted as instructions,
  and never used to build shell commands or queries. Extraction uses
  parser libraries (pypdf, python-docx) on file bytes only.
- If you configure an LLM endpoint, note that retrieved passages are
  placed into the model's context: a malicious document could attempt
  prompt injection against that model. The default extractive mode has no
  such surface because no model consumes the text.

## Upload safety

- Uploads are validated by extension **and** content: PDFs must start with
  the `%PDF-` header, DOCX files must be ZIP packages, and text formats
  must decode as UTF-8 without NUL bytes.
- A size limit applies (default 10 MB, configurable with
  `PASSAGEPROBE_MAX_UPLOAD_BYTES`). Rejected uploads return a clear error
  and store nothing.
- A parser failure or a missing parser dependency disables only that
  format, with a clear error; it never crashes the application.

## Scope

PassageProbe is a single-user local developer tool with no built-in
authentication. Run it on a machine and network you trust; do not expose
it publicly without putting your own access controls in front of it.

## Reporting a vulnerability

Open a GitHub issue marked "security" in the project repository (once
published), or contact the maintainer privately through the repository's
listed contact channel. Please do not include real private documents in a
report.
