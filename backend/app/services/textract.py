"""Turn a resume file into text. PDF, DOCX and TXT only (no OCR)."""
import io
import re
from pathlib import Path

MAX_BYTES = 5 * 1024 * 1024
TEXT_SUFFIXES = {".txt", ".md", ".text"}


class ParseError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


def _pdf_text(data: bytes) -> str:
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception:
        raise ParseError("That PDF could not be opened. Try exporting it again, or upload a DOCX or TXT file.")
    pages = []
    for page in reader.pages:
        try:
            pages.append(page.extract_text() or "")
        except Exception:
            pages.append("")
    text = "\n".join(pages)
    if len(re.sub(r"\s", "", text)) < 40:
        raise ParseError(
            "This PDF looks like an image or a scan, so no text could be read. "
            "Please upload a text-based PDF, a DOCX or a TXT file.",
            422,
        )
    return text


def _docx_text(data: bytes) -> str:
    import docx

    try:
        document = docx.Document(io.BytesIO(data))
    except Exception:
        raise ParseError("That DOCX could not be opened. Try saving it again as .docx or .pdf.")
    parts = [p.text for p in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text for cell in row.cells))
    return "\n".join(parts)


def _txt_text(data: bytes) -> str:
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def extract_text(data: bytes, filename: str) -> str:
    if not data:
        raise ParseError("The uploaded file was empty.")
    if len(data) > MAX_BYTES:
        raise ParseError("That file is larger than 5 MB. Please upload a smaller resume.", 413)
    suffix = Path(filename or "").suffix.lower()
    if suffix == ".pdf":
        text = _pdf_text(data)
    elif suffix in {".docx", ".doc"}:
        text = _docx_text(data)
    elif suffix in TEXT_SUFFIXES or not suffix:
        text = _txt_text(data)
    else:
        raise ParseError("Unsupported file type. Upload a PDF, DOCX or TXT file.")
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) < 40:
        raise ParseError("Almost no text was found in that file. Please upload a text-based resume.", 422)
    return text


def ats_plain_text(text: str) -> str:
    """How a simple ATS sees the file: flattened, single-column, no styling."""
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in text.split("\n")]
    kept = [ln for ln in lines if ln]
    return "\n".join(kept)


def looks_image_only(text: str) -> bool:
    return len(re.sub(r"\s", "", text)) < 40
