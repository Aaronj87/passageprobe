"""Embeddings.

The default embedder is built in and fully offline: HashingEmbedder maps
unigram and bigram features into a fixed 256-dimensional space with signed
feature hashing (the "hashing trick"), weighted by term frequency, then
L2-normalizes. It is a lexical embedder, NOT a neural embedding model: it
captures word and word-pair overlap, not deep semantics. The UI and docs
label it as such everywhere it appears.

An OpenAI-compatible embeddings endpoint can optionally be configured with
environment variables (PASSAGEPROBE_EMBED_BASE_URL, PASSAGEPROBE_EMBED_MODEL,
PASSAGEPROBE_EMBED_API_KEY). It is never required and is never used by the
demo or the tests.
"""
import hashlib
import math
import os

from .text import tokenize

DIM = 256


def _hash_feature(feature):
    digest = hashlib.md5(feature.encode("utf-8")).digest()
    idx = int.from_bytes(digest[:4], "little") % DIM
    sign = 1.0 if digest[4] % 2 == 0 else -1.0
    return idx, sign


class HashingEmbedder:
    """Deterministic local lexical embedder (feature hashing, 256 dims)."""

    name = "hashvector-256 (local lexical embedder, not a neural model)"

    def embed(self, text):
        vec = [0.0] * DIM
        tokens = tokenize(text)
        features = list(tokens)
        features += [f"{a} {b}" for a, b in zip(tokens, tokens[1:])]
        for feat in features:
            idx, sign = _hash_feature(feat)
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b))


class OpenAICompatibleEmbedder:
    """Optional remote embedder via an OpenAI-compatible /embeddings endpoint."""

    def __init__(self, base_url, model, api_key):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.name = f"openai-compatible:{model}"

    def embed(self, text):
        import json
        import urllib.request

        body = json.dumps({"model": self.model, "input": text}).encode("utf-8")
        req = urllib.request.Request(
            self.base_url + "/embeddings",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        vec = payload["data"][0]["embedding"]
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


def get_embedder():
    """Return the configured embedder. Defaults to the local hashing embedder."""
    base = os.environ.get("PASSAGEPROBE_EMBED_BASE_URL")
    model = os.environ.get("PASSAGEPROBE_EMBED_MODEL")
    if base and model:
        return OpenAICompatibleEmbedder(
            base, model, os.environ.get("PASSAGEPROBE_EMBED_API_KEY", "")
        )
    return HashingEmbedder()
