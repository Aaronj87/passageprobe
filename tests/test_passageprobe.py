"""PassageProbe test suite. All tests run fully offline."""
import io
import math

import pytest

from passageprobe import metrics
from passageprobe.bm25 import BM25Index
from passageprobe.chunking import chunk_text
from passageprobe.citations import analyze_claims
from passageprobe.embedders import HashingEmbedder, cosine
from passageprobe.extract import ExtractionError, extract_text, sniff_and_validate
from passageprobe.investigator import _snippet_split_across_chunks
from passageprobe.pipeline import run_query
from passageprobe.text import tokenize


# ---------------------------------------------------------------- extraction
def _minimal_pdf(text):
    """Build a small, valid one-page PDF containing the given text."""
    content = f"BT /F1 18 Tf 72 720 Td ({text}) Tj ET".encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(f"{i} 0 obj\n".encode())
        out.write(obj + b"\nendobj\n")
    xref_pos = out.tell()
    out.write(b"xref\n0 6\n0000000000 65535 f \n")
    for off in offsets:
        out.write(f"{off:010d} 00000 n \n".encode())
    out.write(b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n")
    out.write(str(xref_pos).encode() + b"\n%%EOF")
    return out.getvalue()


def test_extract_txt_and_markdown():
    text, pages = extract_text("txt", b"Hello world, this is plain text.")
    assert "Hello world" in text and pages is None
    text, _ = extract_text("markdown", b"# Title\n\nSome **markdown**.")
    assert "Some **markdown**" in text


def test_extract_pdf_generated_fixture():
    data = _minimal_pdf("Hello PassageProbe PDF fixture")
    fmt = sniff_and_validate("fixture.pdf", data)
    assert fmt == "pdf"
    text, pages = extract_text(fmt, data)
    assert "Hello PassageProbe PDF fixture" in text
    assert pages is not None and len(pages) == 1


def test_extract_docx_generated_fixture():
    import docx

    doc = docx.Document()
    doc.add_paragraph("Quarterly maintenance schedule for the Aurora line.")
    buf = io.BytesIO()
    doc.save(buf)
    data = buf.getvalue()
    fmt = sniff_and_validate("manual.docx", data)
    assert fmt == "docx"
    text, _ = extract_text(fmt, data)
    assert "Quarterly maintenance schedule" in text


def test_validation_rejects_disguised_and_wrong_types():
    with pytest.raises(ExtractionError):
        sniff_and_validate("fake.pdf", b"this is not really a pdf")
    with pytest.raises(ExtractionError):
        sniff_and_validate("script.exe", b"MZ binary")
    with pytest.raises(ExtractionError):
        sniff_and_validate("notes.txt", b"\x00\x01\x02 binary")


def test_validation_rejects_oversize():
    with pytest.raises(ExtractionError):
        sniff_and_validate("big.txt", b"x" * 2048, max_bytes=1024)


# ------------------------------------------------------------------ chunking
def test_chunking_sizes_overlap_and_coverage():
    text = " ".join(f"word{i}" for i in range(200))  # ~1290 chars
    chunks = chunk_text(text, chunk_size=300, overlap=50)
    assert len(chunks) >= 4
    for c in chunks:
        assert len(c["text"]) <= 300
        assert text[c["start"]:c["end"]] == c["text"]
    # consecutive chunks overlap in source offsets
    for a, b in zip(chunks, chunks[1:]):
        assert b["start"] < a["end"]
    # no mid-word cuts: boundaries sit on spaces or string edges
    for c in chunks:
        assert c["start"] == 0 or text[c["start"] - 1] == " "
    with pytest.raises(ValueError):
        chunk_text(text, chunk_size=100, overlap=100)


def test_chunking_empty_and_short():
    assert chunk_text("", 500, 80) == []
    chunks = chunk_text("short text", 500, 80)
    assert len(chunks) == 1 and chunks[0]["text"] == "short text"


# ---------------------------------------------------------------------- bm25
def test_bm25_hand_verified_scores_and_order():
    docs = [
        tokenize("cat cat cat sat"),          # len 4, tf(cat)=3
        tokenize("cat sat"),                  # len 2, tf(cat)=1
        tokenize("quantum entanglement lecture"),  # no match
    ]
    idx = BM25Index(docs)
    scores = idx.score("cat")
    # Hand computation: N=3, df(cat)=2, idf = ln(1 + 1.5/2.5) = ln(1.6)
    # avgdl = 3. Doc 1 (len 2, tf 1): denom = 1 + 1.5*(0.25 + 0.75*2/3) = 2.125
    expected_doc1 = math.log(1.6) * (1 * 2.5) / 2.125
    assert scores[1] == pytest.approx(expected_doc1, rel=1e-9)
    assert scores[0] > scores[1] > 0.0
    assert scores[2] == 0.0


# ------------------------------------------------------------------ embedder
def test_embedder_deterministic_and_semantic_sanity():
    emb = HashingEmbedder()
    v1 = emb.embed("the quick brown fox")
    v2 = emb.embed("the quick brown fox")
    assert v1 == v2  # deterministic
    assert cosine(v1, v2) == pytest.approx(1.0)
    docs = [
        "employees receive paid vacation days each year",
        "the kettle warranty covers defects for three years",
        "vacation time off holiday leave annual days",
    ]
    query = emb.embed("paid vacation days per year")
    sims = [cosine(query, emb.embed(d)) for d in docs]
    assert sims[0] > sims[1]
    assert sims[2] > sims[1]  # synonym-ish lexical neighbours beat the kettle doc


# -------------------------------------------------------------------- hybrid
def test_hybrid_is_documented_weighted_fusion(store, index):
    store.add_document("a.txt", "txt", "zebra habitat savanna grassland plains")
    store.add_document("b.txt", "txt", "zebra zebra zebra habitat habitat savanna")
    index.build(1000, 0)
    results, _ = index.search("zebra habitat", strategy="hybrid", k=5,
                              hybrid_weights=(0.5, 0.5))
    top_bm25 = max(r["bm25"] for r in results)
    for r in results:
        expected = 0.5 * (r["bm25"] / top_bm25 if top_bm25 > 0 else 0.0) \
            + 0.5 * max(r["cosine"], 0.0)
        assert r["score"] == pytest.approx(expected, abs=1e-5)


# ------------------------------------------------------------------- metrics
def test_metrics_hand_checked():
    flags = [True, False, True, False, False]
    assert metrics.precision_at_k(flags, 5) == pytest.approx(0.4)
    assert metrics.precision_at_k(flags, 2) == pytest.approx(0.5)
    assert metrics.recall_at_k(flags, 2, 4) == pytest.approx(0.25)
    assert metrics.recall_at_k(flags, 5, 0) is None  # nothing labeled relevant
    assert metrics.reciprocal_rank(flags) == pytest.approx(1.0)
    assert metrics.reciprocal_rank([False, False, True]) == pytest.approx(1 / 3)
    assert metrics.reciprocal_rank([False]) == 0.0


# ----------------------------------------------------------------- citations
def test_citation_flags_unsupported_claim():
    chunks = [{"text": "Employees receive 25 days of paid vacation per year."}]
    answer = (
        "Employees receive 25 days of paid vacation per year [1]. "
        "The company also provides free childcare and a four day work week."
    )
    analysis = analyze_claims(answer, chunks)
    assert analysis[0]["supported"] is True
    assert analysis[1]["supported"] is False


# --------------------------------------------------------------- investigator
def test_investigator_recall_miss_below_k(store, index):
    store.add_document(
        "relevant.txt", "txt",
        "The zebra habitat is the savanna grassland where zebras graze.",
    )
    store.add_document(
        "filler.txt", "txt",
        "zebra zebra zebra habitat habitat savanna savanna zebra habitat "
        "savanna zebra zebra habitat savanna zebra habitat savanna",
    )
    eval_item = {
        "question": "zebra habitat savanna",
        "relevant": [
            {"document_name": "relevant.txt",
             "snippet": "The zebra habitat is the savanna grassland"}
        ],
    }
    result = run_query(index, "zebra habitat savanna", strategy="bm25", k=1,
                       chunk_size=1000, overlap=0, eval_item=eval_item)
    kinds = {(f["level"], f["kind"]) for f in result["findings"]}
    assert ("VERIFIED", "recall_miss_below_k") in kinds
    assert result["metrics"]["recall_at_k"] == 0.0


def test_snippet_split_detection():
    words_a = ("alpha bravo charlie delta echo foxtrot golf hotel india juliet "
               "kilo lima")
    words_b = ("mike november oscar papa quebec romeo sierra tango uniform "
               "victor whiskey xray")
    chunks = [
        {"id": 1, "document_name": "d.md", "text": words_a},
        {"id": 2, "document_name": "d.md", "text": words_b},
    ]
    spec = {"document_name": "d.md", "snippet": words_a + " " + words_b}
    assert _snippet_split_across_chunks(chunks, spec) is True
    whole = {"document_name": "d.md",
             "snippet": "alpha bravo charlie delta echo foxtrot golf hotel india juliet"}
    assert _snippet_split_across_chunks(chunks, whole) is False


# ------------------------------------------------------------- eval + optimizer
def test_eval_run_saved_and_optimizer_picks_measured_best(store, client):
    store.add_eval_run("demo-v1", {"chunk_size": 300, "overlap": 40,
                                   "strategy": "bm25", "k": 5},
                       {"recall_at_k": 0.4, "mean_latency_ms": 3.0}, [])
    store.add_eval_run("demo-v1", {"chunk_size": 500, "overlap": 80,
                                   "strategy": "hybrid", "k": 5},
                       {"recall_at_k": 0.9, "mean_latency_ms": 5.0}, [])
    runs = client.get("/api/eval/runs").get_json()["runs"]
    assert len(runs) == 2
    opt = client.get("/api/optimizer").get_json()
    assert opt["recommendation"]["config"]["strategy"] == "hybrid"
    assert opt["recommendation"]["metrics"]["recall_at_k"] == 0.9
    assert "best measured" in opt["note"]


# --------------------------------------------------------------------- uploads
def test_upload_validation_via_api(client):
    resp = client.post("/api/documents", json={"name": "fake.pdf", "text": "not a pdf"})
    assert resp.status_code == 400
    resp = client.post("/api/documents", json={"name": "ok.txt", "text": "real text here"})
    assert resp.status_code == 201


def test_oversize_upload_rejected(client, monkeypatch):
    import app as app_module

    monkeypatch.setattr(app_module, "MAX_UPLOAD", 16)
    # create_app reads MAX_UPLOAD at call time from the module global
    fresh = app_module.create_app(store=client.application.config["STORE"])
    fresh.config["TESTING"] = True
    resp = fresh.test_client().post(
        "/api/documents", json={"name": "big.txt", "text": "x" * 500}
    )
    assert resp.status_code == 400
    assert "limit" in resp.get_json()["error"]


def test_document_with_script_tag_stays_inert_data(client):
    payload = "<script>alert('xss')</script> quarterly report"
    resp = client.post("/api/documents", json={"name": "evil.txt", "text": payload})
    doc_id = resp.get_json()["id"]
    got = client.get(f"/api/documents/{doc_id}")
    assert got.mimetype == "application/json"
    assert got.get_json()["text"] == payload  # stored as data, served as JSON
    home = client.get("/")
    assert b"alert('xss')" not in home.data  # never rendered into the page


# ------------------------------------------------------------------------ demo
def test_demo_seed_and_retrieval(store, index):
    from passageprobe.demo import load_eval_dataset, seed_demo

    added = seed_demo(store)
    assert len(added) == 6
    assert seed_demo(store) == []  # idempotent
    dataset = load_eval_dataset()
    q2 = next(q for q in dataset["questions"] if q["id"] == "q2-vacation")
    result = run_query(index, q2["question"], strategy="hybrid", k=5,
                       chunk_size=500, overlap=80, eval_item=q2)
    assert result["metrics"]["recall_at_k"] == 1.0
    top_docs = [r["document_name"] for r in result["results"][:3]]
    assert "employee_handbook.md" in top_docs


def test_demo_conflict_and_missing_context_findings(store, index):
    from passageprobe.demo import load_eval_dataset, seed_demo

    seed_demo(store)
    dataset = load_eval_dataset()
    q7 = next(q for q in dataset["questions"] if q["id"] == "q7-pet-insurance")
    result = run_query(index, q7["question"], strategy="hybrid", k=5,
                       chunk_size=500, overlap=80, eval_item=q7)
    kinds = {(f["level"], f["kind"]) for f in result["findings"]}
    assert ("VERIFIED", "no_relevant_document") in kinds
    assert result["metrics"]["recall_at_k"] is None
