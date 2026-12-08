"""SQLite storage for documents, chunks, and evaluation runs.

Only metadata and extracted text live here. API keys are never stored:
external endpoints are configured purely through environment variables.
"""
import json
import os
import sqlite3
import threading
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    source_type TEXT NOT NULL,
    char_count INTEGER NOT NULL,
    word_count INTEGER NOT NULL,
    pages_json TEXT,
    text TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL REFERENCES documents(id),
    config_key TEXT NOT NULL,
    idx INTEGER NOT NULL,
    start INTEGER NOT NULL,
    end INTEGER NOT NULL,
    text TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_chunks_cfg ON chunks(config_key, document_id);
CREATE TABLE IF NOT EXISTS eval_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL NOT NULL,
    dataset_version TEXT NOT NULL,
    config_json TEXT NOT NULL,
    metrics_json TEXT NOT NULL,
    per_question_json TEXT NOT NULL
);
"""


def config_key(chunk_size, overlap):
    return f"cs{int(chunk_size)}-ov{int(overlap)}"


class Store:
    def __init__(self, db_path):
        self.db_path = db_path
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.executescript(SCHEMA)
            self._conn.commit()

    # -- documents ------------------------------------------------------
    def add_document(self, name, source_type, text, pages=None):
        words = len(text.split())
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO documents (name, source_type, char_count, word_count,"
                " pages_json, text, created_at) VALUES (?,?,?,?,?,?,?)",
                (
                    name,
                    source_type,
                    len(text),
                    words,
                    json.dumps(pages) if pages is not None else None,
                    text,
                    time.time(),
                ),
            )
            self._conn.commit()
            return cur.lastrowid

    def list_documents(self):
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, name, source_type, char_count, word_count, created_at"
                " FROM documents ORDER BY id"
            ).fetchall()
        return [dict(r) for r in rows]

    def get_document(self, doc_id):
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM documents WHERE id = ?", (doc_id,)
            ).fetchone()
        if row is None:
            return None
        doc = dict(row)
        doc["pages"] = json.loads(doc.pop("pages_json")) if doc.get("pages_json") else None
        return doc

    def document_count(self):
        with self._lock:
            return self._conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]

    # -- chunks ---------------------------------------------------------
    def replace_chunks(self, cfg_key, doc_id, chunks):
        with self._lock:
            self._conn.execute(
                "DELETE FROM chunks WHERE config_key = ? AND document_id = ?",
                (cfg_key, doc_id),
            )
            self._conn.executemany(
                "INSERT INTO chunks (document_id, config_key, idx, start, end, text)"
                " VALUES (?,?,?,?,?,?)",
                [
                    (doc_id, cfg_key, c["index"], c["start"], c["end"], c["text"])
                    for c in chunks
                ],
            )
            self._conn.commit()

    def get_chunks(self, cfg_key, doc_id=None):
        sql = (
            "SELECT c.*, d.name AS document_name FROM chunks c"
            " JOIN documents d ON d.id = c.document_id WHERE c.config_key = ?"
        )
        params = [cfg_key]
        if doc_id is not None:
            sql += " AND c.document_id = ?"
            params.append(doc_id)
        sql += " ORDER BY c.document_id, c.idx"
        with self._lock:
            rows = self._conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def has_chunks(self, cfg_key):
        with self._lock:
            row = self._conn.execute(
                "SELECT COUNT(*) FROM chunks WHERE config_key = ?", (cfg_key,)
            ).fetchone()
        return row[0] > 0

    # -- eval runs ------------------------------------------------------
    def add_eval_run(self, dataset_version, config, metrics, per_question):
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO eval_runs (created_at, dataset_version, config_json,"
                " metrics_json, per_question_json) VALUES (?,?,?,?,?)",
                (
                    time.time(),
                    dataset_version,
                    json.dumps(config),
                    json.dumps(metrics),
                    json.dumps(per_question),
                ),
            )
            self._conn.commit()
            return cur.lastrowid

    def list_eval_runs(self):
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, created_at, dataset_version, config_json, metrics_json"
                " FROM eval_runs ORDER BY id"
            ).fetchall()
        runs = []
        for r in rows:
            run = dict(r)
            run["config"] = json.loads(run.pop("config_json"))
            run["metrics"] = json.loads(run.pop("metrics_json"))
            runs.append(run)
        return runs

    def get_eval_run(self, run_id):
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM eval_runs WHERE id = ?", (run_id,)
            ).fetchone()
        if row is None:
            return None
        run = dict(row)
        run["config"] = json.loads(run.pop("config_json"))
        run["metrics"] = json.loads(run.pop("metrics_json"))
        run["per_question"] = json.loads(run.pop("per_question_json"))
        return run


def default_store():
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base, "data")
    os.makedirs(data_dir, exist_ok=True)
    return Store(os.path.join(data_dir, "passageprobe.db"))
