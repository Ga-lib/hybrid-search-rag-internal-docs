from pathlib import Path
from io import BytesIO
from zipfile import BadZipFile, ZipFile
from pypdf import PdfReader
from docx import Document as DocxDocument

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".md", ".txt"}

def extract_text(filename: str, content: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {suffix or 'no extension'}")
    if suffix == ".pdf":
        if not content.startswith(b"%PDF-"):
            raise ValueError("File content does not match the PDF extension.")
        try:
            text = "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(content)).pages)
        except Exception as exc:
            raise ValueError("PDF could not be parsed safely.") from exc
    elif suffix == ".docx":
        if not content.startswith(b"PK"):
            raise ValueError("File content does not match the DOCX extension.")
        try:
            with ZipFile(BytesIO(content)) as archive:
                names = set(archive.namelist())
                if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                    raise ValueError("Invalid DOCX document structure.")
            doc = DocxDocument(BytesIO(content))
            text = "\n".join(p.text for p in doc.paragraphs)
            for table in doc.tables:
                text += "\n" + "\n".join(" | ".join(cell.text for cell in row.cells) for row in table.rows)
        except (BadZipFile, KeyError, Exception) as exc:
            if isinstance(exc, ValueError):
                raise
            raise ValueError("DOCX could not be parsed safely.") from exc
    else:
        if b"\x00" in content:
            raise ValueError("Binary content is not accepted as text.")
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("Text documents must use UTF-8 encoding.") from exc
    text = text.strip()
    if not text:
        raise ValueError("No extractable text found. Scanned PDFs need OCR.")
    return text
