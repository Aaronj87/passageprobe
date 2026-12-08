"""Character-based chunking with word-boundary snapping.

Method (see METHODOLOGY.md): the document is cut into windows of at most
``chunk_size`` characters. Each window end snaps back to the last whitespace
boundary inside the window when that boundary is at least half way through
the window, so chunks do not end mid-word. The next window starts
``chunk_size - overlap`` characters after the previous window start, snapped
forward to a word boundary. Offsets are exact character offsets into the
source text, so a chunk can always be located in its document.
"""


def chunk_text(text, chunk_size=500, overlap=80):
    """Split text into chunks. Returns a list of dicts with index, start, end, text."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and < chunk_size")
    text = text or ""
    n = len(text)
    if n == 0:
        return []
    step = chunk_size - overlap
    chunks = []
    start = 0
    idx = 0
    while start < n:
        end = min(start + chunk_size, n)
        if end < n:
            # Snap end back to the last whitespace at or before end,
            # if that keeps at least half the window.
            snap = text.rfind(" ", start + chunk_size // 2, end + 1)
            if snap > start:
                end = snap
        piece = text[start:end]
        if piece.strip():
            chunks.append(
                {"index": idx, "start": start, "end": end, "text": piece}
            )
            idx += 1
        if end >= n:
            break
        nxt = start + step
        if nxt <= start:
            nxt = end
        # Snap the next start forward to just after a space when possible.
        if nxt < n and text[nxt] != " ":
            sp = text.find(" ", nxt, min(nxt + 40, n))
            prev = text.rfind(" ", max(start, nxt - 40), nxt)
            if sp != -1 and (prev == -1 or (sp - nxt) <= (nxt - prev)):
                nxt = sp + 1
            elif prev != -1:
                nxt = prev + 1
        if nxt <= start:  # pathological input guard
            nxt = end
        start = nxt
    return chunks
