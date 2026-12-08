import logging
import re
from pathlib import Path

from pypdf import PdfReader
from docx import Document as DocxDocument

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


def clean_text(text: str) -> str:
    """Bereinigt ungültige Unicode-Surrogates, behält aber Umlaute (ä, ö, ü, ß)."""
    if not text:
        return ""
    text = re.sub(r"[\ud800-\udfff]", "", text)
    text = re.sub(r"\r\n?", "\n", text)
    return text.strip()


def parse_file(filepath: Path) -> str:
    """Extrahiert den Textinhalt aus PDF, DOCX, TXT oder MD."""
    ext = filepath.suffix.lower()

    try:
        if ext in {".txt", ".md"}:
            raw = filepath.read_text(encoding="utf-8", errors="replace")
            return clean_text(raw)

        if ext == ".pdf":
            reader = PdfReader(str(filepath))
            pages = [page.extract_text() or "" for page in reader.pages]
            return clean_text("\n\n".join(pages))

        if ext == ".docx":
            doc = DocxDocument(str(filepath))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            return clean_text("\n".join(paragraphs))

        logger.warning(f"Nicht unterstütztes Dateiformat übersprungen: {filepath}")
        return ""

    except Exception as e:
        logger.error(f"Fehler beim Parsen von {filepath}: {e}")
        return ""