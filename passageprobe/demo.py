"""Demo seeding: load the bundled Northwind Logistics document collection
and evaluation dataset. Seeding is idempotent: documents whose names are
already present are skipped."""
import json
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO_DOCS_DIR = os.path.join(BASE, "demo_docs")
EVAL_DATASET_PATH = os.path.join(BASE, "eval_dataset.json")


def load_eval_dataset():
    with open(EVAL_DATASET_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def seed_demo(store):
    """Add any missing demo documents. Returns the list of document names added."""
    existing = {d["name"] for d in store.list_documents()}
    added = []
    for name in sorted(os.listdir(DEMO_DOCS_DIR)):
        if name in existing or not name.endswith(".md"):
            continue
        with open(os.path.join(DEMO_DOCS_DIR, name), encoding="utf-8") as fh:
            text = fh.read()
        store.add_document(name, "markdown", text)
        added.append(name)
    return added
