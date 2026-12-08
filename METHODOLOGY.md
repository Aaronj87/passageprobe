# PassageProbe Methodology

Everything PassageProbe computes is deterministic and reproducible from the
saved configuration. This document states the exact methods and their limits.

## Chunking

Character-based windows with word-boundary snapping:

- Windows are at most `chunk_size` characters. A window's end snaps back to
  the last whitespace inside the window when that boundary is at least half
  way through the window, so chunks do not end mid-word.
- The next window starts `chunk_size - overlap` characters after the previous
  start, snapped to a nearby word boundary.
- Every chunk records exact character offsets (`start`, `end`) into the
  extracted document text, so a chunk can always be located in its source.

## Keyword retrieval: BM25

Standard Okapi BM25 with k1 = 1.5, b = 0.75, over lowercase alphanumeric
tokens, with the Robertson-style idf floored to stay non-negative:

    idf(t) = ln(1 + (N - df(t) + 0.5) / (df(t) + 0.5))
    score(d, q) = sum_t idf(t) * tf(t,d) * (k1 + 1) / (tf(t,d) + k1 * (1 - b + b * |d| / avgdl))

## Local embedder ("semantic" retrieval)

`HashingEmbedder` (label in the UI: `hashvector-256 (local lexical embedder,
not a neural model)`):

- Features are all unigrams and adjacent bigrams of the tokenized text.
- Each feature is hashed (MD5) into one of 256 dimensions with a signed
  increment (+1 / -1 from a hash bit) — the classic feature-hashing trick.
- Vectors are term-count weighted and L2-normalized; similarity is cosine.

Limits, stated plainly: this embedder captures lexical and word-pair
overlap. It has no learned semantics: it will not connect "car" with
"automobile" unless both appear. It exists so the full pipeline — indexing,
vector retrieval, hybrid fusion, evaluation — runs offline with zero
downloads and total reproducibility. Configure a real embedding model
through an OpenAI-compatible endpoint (`PASSAGEPROBE_EMBED_BASE_URL`,
`PASSAGEPROBE_EMBED_MODEL`, `PASSAGEPROBE_EMBED_API_KEY`) when you need
true semantic retrieval; the UI then labels results with that model name.

## Hybrid retrieval

Score fusion over the same chunk set:

    bm25_norm = bm25 / max_bm25_over_corpus   (0 when all scores are 0)
    hybrid    = 0.5 * bm25_norm + 0.5 * max(cosine, 0)

Weights are configurable in code (`DEFAULT_HYBRID_WEIGHTS`); the shipped
default is 0.5 / 0.5.

## Vector index

Exact in-memory scan over chunk vectors, rebuilt when the chunk
configuration changes. Deliberate: developer-scale corpora (hundreds to a
few thousand chunks) score in well under a millisecond per chunk set, and an
exact scan keeps rankings perfectly reproducible. The adapter point is
`RetrievalIndex.search` in `passageprobe/retrieval.py` — an ANN backend
(FAISS, hnswlib) can replace the scan without touching strategies or
metrics.

## Metrics

Computed **only** when the required labels exist; otherwise the value is
null and the UI shows "n/a".

A chunk counts as **relevant** to an evaluation question when it contains
the question's labeled snippet (whitespace-normalized substring match, with
a fallback of 80% content-token containment).

- **Precision@K** = relevant chunks in top K / K.
- **Recall@K** = relevant chunks in top K / total relevant chunks.
- **MRR** = mean over questions of 1 / rank of the first relevant chunk
  (0 when none is retrieved).
- **Citation coverage** = answer claims with a supporting passage / total
  claims (see the citation heuristic below).
- **Reference passage coverage** = labeled relevant chunks that reached the
  assembled top-K context / total labeled relevant chunks. For the
  extractive answer mode this is the honest, measurable proxy reported
  instead of a general "answer correctness" score. It is never labeled as
  anything else.
- **Latency** = wall-clock retrieval time per query, milliseconds.

## Citation support heuristic

An answer is split into sentence claims. A claim's support score against a
chunk is the fraction of the claim's content tokens (stopwords removed,
tokens of length 1 dropped) that appear in the chunk. A claim is flagged
POTENTIALLY UNSUPPORTED when its best score across the retrieved chunks is
below 0.35.

Limits: this is lexical overlap. A claim can be lexically supported and
still wrong (wrong number, wrong negation), and a correct paraphrase can
score low. The flag means "a human should look", never "this is false", and
a citation never proves a claim correct. The UI says this wherever flags
appear.

## Failure Investigator checks

- VERIFIED `recall_miss_below_k`: a labeled relevant chunk exists in the
  full ranking below the top-K cutoff. Evidence: its exact rank.
- VERIFIED `passage_split_by_chunking`: a labeled snippet's head and tail
  appear in two different chunks of the same document while no single chunk
  contains the whole snippet.
- VERIFIED `no_relevant_document`: the evaluation set labels no relevant
  passage — the corpus cannot answer the question.
- VERIFIED `unsupported_claim`: a claim flagged by the citation heuristic.
- SUSPECTED `weak_context`: top score under a strategy threshold
  (BM25 < 1.0, or top cosine < 0.08).
- SUSPECTED `conflicting_sources`: two retrieved chunks sharing at least 4
  content tokens whose stated numeric values differ. A pattern, not a
  proof: numbers can differ legitimately.
- RECOMMENDATION: next steps attached to the findings above.
