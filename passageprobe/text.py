"""Shared text utilities: tokenization, stopwords, normalization."""
import re

STOPWORDS = set(
    "a an the and or of to in on for with by at from is are was were be been "
    "it its this that these those as what which who whom how when where why "
    "do does did can could should would will shall may might must i you he "
    "she we they them his her their our your my me him us am an".split()
)

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_WS_RE = re.compile(r"\s+")


def tokenize(text):
    """Lowercase alphanumeric tokens."""
    return _TOKEN_RE.findall((text or "").lower())


def content_tokens(text):
    """Tokens minus stopwords; the working vocabulary for overlap heuristics."""
    return [t for t in tokenize(text) if t not in STOPWORDS and len(t) > 1]


def normalize_ws(text):
    """Collapse all whitespace runs to single spaces and strip."""
    return _WS_RE.sub(" ", (text or "")).strip()


def normalized(text):
    """Whitespace-normalized lowercase text, used for snippet containment checks."""
    return normalize_ws(text).lower()
