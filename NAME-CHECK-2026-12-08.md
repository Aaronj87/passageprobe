# Name Check: "RetrievalLens"

Date: 2026-12-08
Screening only. The project was built under this working name. Nothing was renamed and nothing was published.

## Method and limits

The exact name was checked with web searches against: GitHub projects in
the RAG / retrieval space, PyPI packages, npm packages and MCP server
directories, live products and companies, and obvious web presence. This
is a web screen, not certified legal clearance: trademark registries are
not fully indexed by web search, so a CLEAR verdict would mean "nothing
found in this screen", not a legal guarantee.

## Verdict: CAUTION (strong) — an exact-name project already exists in the RAG tooling space

### What was found for "RetrievalLens" / "retrieval-lens"

- **GitHub: `vbj1808/retrieval-lens`** — an open-source (MIT) MCP server
  described as a "black-box flight recorder for RAG retrieval": it logs
  retrieved chunks, scores, sources, and rankings so developers can audit,
  replay, and diff retrieval runs. TypeScript, published on npm as
  `retrieval-lens` (`npx retrieval-lens`), listed in numerous MCP
  directories (TrackMCP, Glama, MCP Index, awesome-mcp-servers lists).
  Small (a handful of stars) but real, maintained in 2026, and squarely in
  the RAG retrieval debugging space.
- **No PyPI package** named `retrievallens` or `retrieval-lens` was found.
- **No company or commercial product** using the exact name was found.

### Assessment

The existing project is a different form factor (an MCP logging server,
not a visual debugging/evaluation platform), and it is small. But it
occupies the exact name in the exact problem family — RAG retrieval
debugging — and it is indexed across the MCP ecosystem, so search results,
package names, and word of mouth would collide. Under the standard applied
to Aaron's other projects (an established GitHub project with the exact
name in the niche is a publication blocker), RetrievalLens should **not**
be published under this name without a deliberate decision. It is a
working name only.

## Screened alternatives

| Name | Result |
|---|---|
| PassageProbe | Nothing found in this screen: no GitHub project, product, or package in or near the RAG space. Closest to CLEAR of the candidates checked; would still need a full screen before adoption. |
| RetrievalScope | CAUTION: the words appear as a concept/feature name in RAG tooling (e.g. a GitHub "retrieval-scope-tester" for RAG authorization testing, and "RetrievalScope" as an API concept in agent frameworks). No exact-name product found, but the term is in active use. |
| CiteScope | CAUTION: a Hugging Face Space named CiteScope exists (small, citation-related). No larger product found. |
| RAGScope | AVOID: heavily taken — a RAG benchmarking harness (ragscope.vercel.app), a ragscope-sdk on PyPI (topic-drift observability), a VS Code extension "RAGscope: LLM Context & Chunking Inspector", and an arXiv protocol named RAGScope. |
| ChunkLab | AVOID: `chunklab` on PyPI is a RAG chunking-strategy comparison tool — nearly the same function area. |
| RAGLens | AVOID: `raglens-cli` on PyPI is "a CLI to debug retrieval behavior in RAG systems". |
| Retrieval Lab | AVOID: `retrieval-lab` on PyPI benchmarks RAG retrieval configurations with failure attribution. |
| VectorLens | AVOID: `vectorlens` on PyPI is a local RAG hallucination-attribution dashboard. |

## Recommendation

Keep RetrievalLens as the working name during development. Before any
publication, either adopt **PassageProbe** (after a full screen in the
style of the MemVitals name screens) or run a fresh candidate batch.
Flagged in PUBLISHING.md so publication cannot happen under this name by
accident.

---

## Round 2 screen (2026-12-08) — PassageProbe full screen + fresh batch

Same method as round 1: exact name checked against products, companies,
GitHub repos, PyPI/npm packages, live sites, and obvious trademark
presence. 12 names screened in this round.

### PassageProbe — full screen

- **GitHub / GitLab:** no project named PassageProbe or passage-probe
  found in any field.
- **PyPI / npm:** no `passageprobe` or `passage-probe` package. Nearest
  neighbours are different names: `ragprobe` (PyPI, a RAG domain
  difficulty diagnostic) and the crowded generic "probe" tooling space
  (for example probelabs/probe, a code search engine). Neither uses the
  exact compound.
- **Products / companies / live sites:** no company, product, or site
  using the exact name found; no passageprobe.com presence found.
- **Trademarks:** no "PassageProbe" mark surfaced. "Passage" alone is
  used by unrelated companies (ticketing, immigration, authentication)
  in unrelated classes; the compound is unused.

**Verdict: CLEAR.** Nothing uses the exact name anywhere, including in
the RAG space. This is a web screen, not certified legal clearance.

### Fresh batch (11 more)

| Name | Verdict | Reason |
|---|---|---|
| ChunkTrace | AVOID | Live RAG retrieval profiler at chunktrace.com with npm packages (@chunktrace/core, Hathor Software) — the exact niche. |
| CiteTrail | AVOID | Live citation-checking product "Cite Trail" (cite-trail.themetaengine.com) plus a CiteTrail citation research system. |
| ChunkAudit | AVOID | `chunkaudit` on GitHub is an open-source RAG chunking-strategy audit tool — nearly the same function area. |
| ContextTape | AVOID | `contexttape` on PyPI is a file-based RAG vector storage package. |
| GroundCheck | AVOID | `groundcheck` and `groundcheck-rag` on PyPI do RAG hallucination/grounding checks — the exact niche. |
| EvidenceDeck | CAUTION | No exact-name product found, but the "Evidence" stem is heavily occupied (evidence.dev BI platform) and an "EvidenceDock" hackathon project exists. |
| SourceTally | CAUTION | No exact-name product found; the "Tally" stem is crowded (major accounting brand) and "PassageTally" is a long-standing class in the JSword Bible software. Nothing in RAG. |
| ChunkTally | CAUTION | Nothing found under the exact name, but the "Tally" stem is crowded by the accounting brand. |
| PassageTrail | CLEAR | Nothing found under the exact name in any field; the "Passage" stem is busy only in unrelated fields (auth, ticketing). |
| PassageDeck | CLEAR | Nothing found under the exact name; "Deck" compounds are common but this one is unused. |
| RetrievalDeck | CLEAR | Nothing found under the exact name anywhere. |

### Round 2 tally

12 names screened in this round:
**4 CLEAR** (PassageProbe, PassageTrail, PassageDeck, RetrievalDeck),
**3 CAUTION** (EvidenceDeck, SourceTally, ChunkTally),
**5 AVOID** (ChunkTrace, CiteTrail, ChunkAudit, ContextTape,
GroundCheck), plus the round 1 verdicts unchanged.

## Decision (2026-12-08)

Aaron authorized picking the best sounding, closest matching name that
is safe to use. **PassageProbe** was chosen: it is the only candidate
that is both fully CLEAR after a complete screen and a close fit — the
tool probes the retrieved passages at the heart of every RAG pipeline
(chunk explorer, strategy arena, citation inspector). The project was
renamed from RetrievalLens to PassageProbe on 2026-12-08 (folder,
package, README, UI, environment variables, export filenames). The
round 1 and round 2 screens above are kept as the historical record of
the working name.
