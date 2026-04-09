import io

SUPPORTED_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/msword",
    "text/plain",
    "text/markdown",
    "text/csv",
    "text/x-python",
    "application/json",
}


def extract_text(file_obj, content_type: str) -> str:
    """
    Extract plain text from an uploaded file.
    Returns an empty string if extraction fails or the type is unsupported.
    """
    try:
        if content_type == "application/pdf":
            return _extract_pdf(file_obj)

        if content_type in (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/msword",
        ):
            return _extract_docx(file_obj)

        if content_type.startswith("text/") or content_type == "application/json":
            return _extract_text_file(file_obj)

    except Exception:
        pass

    return ""


def _extract_pdf(file_obj) -> str:
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(file_obj.read()))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _extract_docx(file_obj) -> str:
    from docx import Document
    doc = Document(io.BytesIO(file_obj.read()))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def _extract_text_file(file_obj) -> str:
    raw = file_obj.read()
    for enc in ("utf-8", "latin-1", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")
