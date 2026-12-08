"""PassageProbe web application.

A single Flask process serves the lab UI and a JSON API. Everything runs
locally and offline by default; external endpoints (embeddings / LLM) are
only used when the operator configures them through environment variables.
"""
import csv
import io
import json
import os

from flask import Flask, Response, jsonify, render_template, request

from passageprobe import __version__, llm
from passageprobe.citations import analyze_claims
from passageprobe.demo import load_eval_dataset, seed_demo
from passageprobe.embedders import get_embedder
from passageprobe.extract import ExtractionError, extract_text, sniff_and_validate
from passageprobe.metrics import summarize
from passageprobe.pipeline import run_query
from passageprobe.retrieval import STRATEGIES, RetrievalIndex
from passageprobe.store import Store, default_store

BASE = os.path.dirname(os.path.abspath(__file__))
MAX_UPLOAD = int(os.environ.get("PASSAGEPROBE_MAX_UPLOAD_BYTES", 10 * 1024 * 1024))


def create_app(store=None):
    app = Flask(__name__)
    store = store or default_store()
    index = RetrievalIndex(store, get_embedder())
    app.config["STORE"] = store
    app.config["INDEX"] = index

    def cfg_from(data):
        return (
            int(data.get("chunk_size", 500)),
            int(data.get("overlap", 80)),
            int(data.get("k", 5)),
        )

    # -- pages ----------------------------------------------------------
    @app.route("/")
    def home():
        return render_template(
            "index.html",
            version=__version__,
            embedder_name=index.embedder.name,
            llm_configured=llm.llm_configured(),
            llm_model=llm.llm_model_name(),
        )

    # -- documents ------------------------------------------------------
    @app.route("/api/documents", methods=["GET"])
    def documents():
        return jsonify({"documents": store.list_documents()})

    @app.route("/api/documents", methods=["POST"])
    def upload_document():
        if "file" in request.files and request.files["file"].filename:
            upload = request.files["file"]
            data = upload.read()
            name = upload.filename
        else:
            payload = request.get_json(silent=True) or {}
            name = payload.get("name", "pasted.txt")
            data = (payload.get("text") or "").encode("utf-8")
        try:
            fmt = sniff_and_validate(name, data, max_bytes=MAX_UPLOAD)
            text, pages = extract_text(fmt, data)
        except ExtractionError as exc:
            return jsonify({"error": str(exc)}), 400
        if not text.strip():
            return jsonify({"error": "No extractable text found in the file."}), 400
        doc_id = store.add_document(name, fmt, text, pages=pages)
        return jsonify({"id": doc_id, "name": name, "source_type": fmt}), 201

    @app.route("/api/documents/<int:doc_id>", methods=["GET"])
    def document_detail(doc_id):
        doc = store.get_document(doc_id)
        if doc is None:
            return jsonify({"error": "document not found"}), 404
        return jsonify(doc)

    @app.route("/api/documents/<int:doc_id>/chunks", methods=["GET"])
    def document_chunks(doc_id):
        doc = store.get_document(doc_id)
        if doc is None:
            return jsonify({"error": "document not found"}), 404
        chunk_size = int(request.args.get("chunk_size", 500))
        overlap = int(request.args.get("overlap", 80))
        try:
            index.ensure_chunks(chunk_size, overlap)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        from passageprobe.store import config_key

        chunks = store.get_chunks(config_key(chunk_size, overlap), doc_id=doc_id)
        return jsonify(
            {
                "document": doc["name"],
                "chunk_size": chunk_size,
                "overlap": overlap,
                "chunks": chunks,
            }
        )

    # -- demo -----------------------------------------------------------
    @app.route("/api/demo/seed", methods=["POST"])
    def demo_seed():
        added = seed_demo(store)
        return jsonify(
            {"added": added, "documents": store.list_documents(),
             "dataset": load_eval_dataset()}
        )

    @app.route("/api/eval/dataset", methods=["GET"])
    def eval_dataset():
        return jsonify(load_eval_dataset())

    # -- querying -------------------------------------------------------
    def _eval_item_for(data):
        qid = data.get("eval_question_id")
        if not qid:
            return None
        for item in load_eval_dataset()["questions"]:
            if item["id"] == qid:
                return item
        return None

    @app.route("/api/query", methods=["POST"])
    def query():
        data = request.get_json(force=True)
        chunk_size, overlap, k = cfg_from(data)
        strategy = data.get("strategy", "hybrid")
        if strategy not in STRATEGIES:
            return jsonify({"error": f"unknown strategy {strategy}"}), 400
        answer_mode = data.get("answer_mode", "extractive")
        llm_answer = None
        if answer_mode == "llm":
            if not llm.llm_configured():
                return jsonify(
                    {"error": "LLM mode is not configured on this server."}
                ), 400
        try:
            result = run_query(
                index,
                data.get("query", ""),
                strategy=strategy,
                k=k,
                chunk_size=chunk_size,
                overlap=overlap,
                eval_item=_eval_item_for(data),
                answer_mode="extractive",
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        if answer_mode == "llm":
            try:
                llm_answer = llm.generate_answer(data.get("query", ""), result["context"])
            except Exception as exc:
                return jsonify({"error": f"LLM call failed: {exc}"}), 502
            from passageprobe.citations import analyze_claims as _ac
            from passageprobe.citations import citation_coverage as _cc

            result["answer"] = llm_answer
            result["answer_mode"] = f"LLM ({llm.llm_model_name()})"
            result["claims"] = _ac(llm_answer, result["results"])
            result["citation_coverage"] = _cc(result["claims"])
        return jsonify(result)

    @app.route("/api/arena", methods=["POST"])
    def arena():
        data = request.get_json(force=True)
        chunk_size, overlap, k = cfg_from(data)
        eval_item = _eval_item_for(data)
        out = {}
        for strategy in STRATEGIES:
            try:
                out[strategy] = run_query(
                    index,
                    data.get("query", ""),
                    strategy=strategy,
                    k=k,
                    chunk_size=chunk_size,
                    overlap=overlap,
                    eval_item=eval_item,
                )
            except ValueError as exc:
                return jsonify({"error": str(exc)}), 400
        return jsonify(out)

    @app.route("/api/citations", methods=["POST"])
    def citations():
        data = request.get_json(force=True)
        chunks = data.get("chunks", [])
        analysis = analyze_claims(data.get("answer", ""), chunks)
        return jsonify({"claims": analysis})

    # -- evaluation runs --------------------------------------------------
    @app.route("/api/eval/run", methods=["POST"])
    def eval_run():
        data = request.get_json(force=True)
        configs = data.get("configs") or [
            {"chunk_size": 500, "overlap": 80, "strategy": "hybrid", "k": 5}
        ]
        dataset = load_eval_dataset()
        run_ids = []
        for cfg in configs:
            per_question = []
            for item in dataset["questions"]:
                result = run_query(
                    index,
                    item["question"],
                    strategy=cfg.get("strategy", "hybrid"),
                    k=int(cfg.get("k", 5)),
                    chunk_size=int(cfg.get("chunk_size", 500)),
                    overlap=int(cfg.get("overlap", 80)),
                    eval_item=item,
                )
                entry = {"question_id": item["id"], "question": item["question"]}
                entry.update(result["metrics"] or {})
                per_question.append(entry)
            summary = summarize(per_question)
            run_id = store.add_eval_run(dataset["version"], cfg, summary, per_question)
            run_ids.append(run_id)
        return jsonify({"run_ids": run_ids, "runs": store.list_eval_runs()})

    @app.route("/api/eval/runs", methods=["GET"])
    def eval_runs():
        return jsonify({"runs": store.list_eval_runs()})

    @app.route("/api/optimizer", methods=["GET"])
    def optimizer():
        runs = store.list_eval_runs()
        scored = [
            r for r in runs if r["metrics"].get("recall_at_k") is not None
        ]
        if not scored:
            return jsonify(
                {"recommendation": None,
                 "note": "No evaluation runs with labeled data yet. Run an evaluation first.",
                 "runs": runs}
            )
        best = max(
            scored,
            key=lambda r: (
                r["metrics"]["recall_at_k"],
                -(r["metrics"].get("mean_latency_ms") or 1e18),
            ),
        )
        note = (
            "Measured-best configuration by mean Recall@K across saved runs "
            "(ties broken by lower mean latency). "
        )
        note += (
            "Only one configuration has been measured, so the evidence is thin."
            if len(scored) == 1
            else f"Based on {len(scored)} measured configurations. This is the "
            "best measured configuration, not a proven optimum."
        )
        return jsonify({"recommendation": best, "note": note, "runs": runs})

    # -- exports ----------------------------------------------------------
    @app.route("/api/export/run/<int:run_id>.json", methods=["GET"])
    def export_json(run_id):
        run = store.get_eval_run(run_id)
        if run is None:
            return jsonify({"error": "run not found"}), 404
        return Response(
            json.dumps(run, indent=2),
            mimetype="application/json",
            headers={
                "Content-Disposition": f"attachment; filename=passageprobe-run-{run_id}.json"
            },
        )

    @app.route("/api/export/run/<int:run_id>.csv", methods=["GET"])
    def export_csv(run_id):
        run = store.get_eval_run(run_id)
        if run is None:
            return jsonify({"error": "run not found"}), 404
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            ["question_id", "precision_at_k", "recall_at_k", "mrr",
             "citation_coverage", "reference_passage_coverage", "latency_ms"]
        )
        for q in run["per_question"]:
            writer.writerow(
                [q.get("question_id"), q.get("precision_at_k"), q.get("recall_at_k"),
                 q.get("mrr"), q.get("citation_coverage"),
                 q.get("reference_passage_coverage"), q.get("latency_ms")]
            )
        return Response(
            buf.getvalue(),
            mimetype="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=passageprobe-run-{run_id}.csv"
            },
        )

    @app.route("/api/report/run/<int:run_id>", methods=["GET"])
    def report(run_id):
        run = store.get_eval_run(run_id)
        if run is None:
            return jsonify({"error": "run not found"}), 404
        rows = "".join(
            "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
                q.get("question_id", ""),
                _fmt(q.get("precision_at_k")),
                _fmt(q.get("recall_at_k")),
                _fmt(q.get("mrr")),
                _fmt(q.get("latency_ms")),
            )
            for q in run["per_question"]
        )
        html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>PassageProbe evaluation report, run {run_id}</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem;}}table{{border-collapse:collapse}}td,th{{border:1px solid #999;padding:.3rem .6rem}}</style>
</head><body>
<h1>PassageProbe evaluation report</h1>
<p>Run {run_id} &middot; dataset {run['dataset_version']} &middot;
configuration: {json.dumps(run['config'])}</p>
<p>Summary: {json.dumps(run['metrics'])}</p>
<table><tr><th>Question</th><th>Precision@K</th><th>Recall@K</th><th>MRR</th><th>Latency ms</th></tr>
{rows}</table>
<p>Metrics are computed only from labeled relevant passages. See
METHODOLOGY.md for formulas and limits.</p>
</body></html>"""
        return Response(html, mimetype="text/html")

    return app


def _fmt(value):
    return "n/a" if value is None else f"{value:.4f}" if isinstance(value, float) else value


app = create_app() if os.environ.get("PASSAGEPROBE_AUTOCREATE", "1") == "1" else None

if __name__ == "__main__":
    if app is None:
        app = create_app()
    port = int(os.environ.get("PASSAGEPROBE_PORT", "5000"))
    print(f"PassageProbe running at http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port)
