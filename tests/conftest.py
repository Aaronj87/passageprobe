import os
import sys

os.environ["PASSAGEPROBE_AUTOCREATE"] = "0"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from passageprobe.store import Store


@pytest.fixture()
def store(tmp_path):
    return Store(str(tmp_path / "test.db"))


@pytest.fixture()
def index(store):
    from passageprobe.embedders import HashingEmbedder
    from passageprobe.retrieval import RetrievalIndex

    return RetrievalIndex(store, HashingEmbedder())


@pytest.fixture()
def client(store):
    from app import create_app

    app = create_app(store=store)
    app.config["TESTING"] = True
    return app.test_client()
