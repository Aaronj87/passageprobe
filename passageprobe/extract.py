"""Document text extraction for TXT, Markdown, PDF, and DOCX uploads.

Validation is by extension AND content sniffing (magic bytes for PDF/DOCX,
UTF-8 decodability for text formats). A missing parser dependency disables
only that format, with a clear error; extraction never crashes the app.
"""
import io

MAX_UPLOAD_BYTES_DEFAULT = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXTENSIONS = {"txt", "md", "markdown", "pdf", "docx"}


class ExtractionError(Exception):
    pass


def sniff_and_validate(filename, data, max_bytes=MAX_UPLOAD_BYTES_DEFAULT):
    """Return the canonical format string or raise ExtractionError."""
    if not data:
        raise ExtractionError("Uploaded file is empty.")
    if len(data) > max_bytes:
        raise ExtractionError(
            f"File is {len(data)} bytes, over the {max_bytes} byte limit."
        )
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise ExtractionError(
            f"Unsupported file type '.{ext}'. Allowed: PDF, TXT, Markdown, DOCX."
        )
    if ext == "pdf":
        if not data[:5] == b"%PDF-":
            raise ExtractionError("File has a .pdf extension but is not a PDF (missing %PDF- header).")
        return "pdf"
    if ext == "docx":
        if not data[:2] == b"PK":
            raise ExtractionError("File has a .docx extension but is not a DOCX (not a ZIP package).")
        return "docx"
    # txt / md / markdown must decode as UTF-8 text.
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        raise ExtractionError("Text file is not valid UTF-8.")
    if b"\x00" in data[:4096]:
        raise ExtractionError("Text file contains NUL bytes; treating it as binary.")
    return "markdown" if ext in ("md", "markdown") else "txt"


def extract_text(fmt, data):
    """Extract text. Returns (text, pages) where pages is a list of
    per-page strings for PDFs, or None for other formats."""
    if fmt in ("txt", "markdown"):
        return data.decode("utf-8", errors="replace"), None
    if fmt == "pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            raise ExtractionError("PDF support needs the 'pypdf' package, which is not installed.")
        try:
            reader = PdfReader(io.BytesIO(data))
            pages = [(page.extract_text() or "") for page in reader.pages]
        except Exception as exc:  # corrupt PDF
            raise ExtractionError(f"Could not parse PDF: {exc}")
        return "\n\n".join(pages), pages
    if fmt == "docx":
        try:
            import docx  # python-docx
        except ImportError:
            raise ExtractionError("DOCX support needs the 'python-docx' package, which is not installed.")
        try:
            doc = docx.Document(io.BytesIO(data))
            paragraphs = [p.text for p in doc.paragraphs]
            for table in doc.tables:
                for row in table.rows:
                    paragraphs.append(" | ".join(c.text for c in row.cells))
        except Exception as exc:
            raise ExtractionError(f"Could not parse DOCX: {exc}")
        return "\n".join(paragraphs), None
    raise ExtractionError(f"Unknown format: {fmt}")
