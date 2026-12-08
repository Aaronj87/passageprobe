# Publishing Checklist — PassageProbe

Status: **NOT PUBLISHED.** Local project only. Do not publish without
Aaron's explicit approval.

## Name: resolved — PassageProbe

The name decision is **done**. The original working name "RetrievalLens"
was rated CAUTION (strong) because an existing open-source MCP server,
`vbj1808/retrieval-lens`, already uses the exact name in the RAG
retrieval debugging space. In round 2 of
[NAME-CHECK-2026-12-08.md](NAME-CHECK-2026-12-08.md), **PassageProbe**
was fully screened (products, companies, GitHub, PyPI/npm, live sites,
trademarks) and came back **CLEAR**, and the project was renamed to
PassageProbe on 2026-12-08: folder, package, README, UI, environment
variables, and export filenames. Suggested repository name:
`passageprobe`.

## Suggested repository description

> Visual debugging, evaluation, and optimization platform for RAG systems:
> chunk explorer, BM25/semantic/hybrid strategy arena, citation inspector,
> labeled retrieval metrics, and a failure investigator. Local and offline
> by default.

## Suggested GitHub topics

`rag` `retrieval-augmented-generation` `llm` `evaluation` `bm25`
`embeddings` `debugging-tools` `developer-tools` `python` `flask`
`information-retrieval` `ai-tools`

## Pre-publication TODOs (Aaron's steps)

- [x] Decide the final name and rename — done 2026-12-08: PassageProbe
      (fully CLEAR in the round 2 name screen).
- [ ] Replace the labeled screenshot placeholders in README.md with real
      captures (Query Lab, Chunk Explorer, Strategy Arena, Quality
      Dashboard).
- [ ] Optional: record a short demo GIF (load demo corpus → per diem
      question → watch the outdated policy rank first and the Investigator
      flag the conflict).
- [ ] Decide repository visibility and create the empty GitHub repository.
- [ ] Confirm no local data (`data/`, `.venv/`) is staged; both are
      gitignored.

## Verified at build time (2026-12-08)

- 20 automated tests pass (`.venv/bin/python -m pytest tests/ -q`).
- Smoke test: app boots, demo corpus seeds (6 documents), the per diem
  question runs through all three strategies with metrics computed, an
  evaluation sweep saves runs, and the optimizer returns the measured-best
  configuration.
- Nothing was published; no external API was called; no model was
  downloaded.
