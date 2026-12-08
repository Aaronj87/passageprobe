"""Optional LLM answer mode via an OpenAI-compatible chat endpoint.

Configured ONLY through environment variables:
  PASSAGEPROBE_LLM_BASE_URL, PASSAGEPROBE_LLM_MODEL, PASSAGEPROBE_LLM_API_KEY

Off by default. Never used by the demo or the tests. When configured, the
assembled context (document text) is sent to that endpoint, which is why the
UI labels LLM mode and SECURITY.md warns about it: do not point this at an
external service with private documents unless that is an explicit,
informed choice.
"""
import json
import os
import urllib.request


def llm_configured():
    return bool(
        os.environ.get("PASSAGEPROBE_LLM_BASE_URL")
        and os.environ.get("PASSAGEPROBE_LLM_MODEL")
    )


def llm_model_name():
    return os.environ.get("PASSAGEPROBE_LLM_MODEL", "")


def generate_answer(query, context):
    """Ask the configured model to answer from the context only."""
    base = os.environ["PASSAGEPROBE_LLM_BASE_URL"].rstrip("/")
    model = os.environ["PASSAGEPROBE_LLM_MODEL"]
    key = os.environ.get("PASSAGEPROBE_LLM_API_KEY", "")
    prompt = (
        "Answer the question using only the numbered passages below. "
        "Cite the passage number for each statement, like [1]. If the "
        "passages do not contain the answer, say so.\n\n"
        f"Passages:\n{context}\n\nQuestion: {query}"
    )
    body = json.dumps(
        {"model": model, "messages": [{"role": "user", "content": prompt}]}
    ).encode("utf-8")
    req = urllib.request.Request(
        base + "/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return payload["choices"][0]["message"]["content"]
