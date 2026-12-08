import hashlib
import logging
from datetime import datetime
from pathlib import Path

import config
from src.models import DocumentRecord
from src.ingestion.parser import SUPPORTED_EXTENSIONS, parse_file

logger = logging.getLogger(__name__)


def compute_sha256(filepath: Path) -> str:
    """Berechnet den SHA-256-Hash einer Datei blockweise (speicherschonend für große Dateien)."""
    hasher = hashlib.sha256()
    with filepath.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def extract_project_and_topic(filepath: Path, root_dir: Path) -> tuple[str, str]:
    """Leitet Projekt und Thema aus dem relativen Pfad unterhalb von root_dir ab."""
    rel_parts = filepath.relative_to(root_dir).parts
    project = rel_parts[0] if len(rel_parts) >= 2 else "Allgemein"
    topic = rel_parts[1] if len(rel_parts) >= 3 else "Allgemein"
    return project, topic


def scan_directory(root_dir: Path = config.DATA_ROOT) -> list[DocumentRecord]:
    """Scannt die bestehende Ordnerstruktur rekursiv ohne sie zu verändern."""
    if not root_dir.exists():
        logger.warning(f"Datenverzeichnis nicht gefunden: {root_dir}")
        return []

    records: list[DocumentRecord] = []

    for path in sorted(root_dir.rglob("*")):
        if not path.is_file():
            continue
        if path.name.startswith(".") or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        rel_path_str = path.relative_to(root_dir).as_posix()
        project, topic = extract_project_and_topic(path, root_dir)
        stat = path.stat()
        sha256 = compute_sha256(path)
        raw_text = parse_file(path)

        record = DocumentRecord(
            file_id=f"{rel_path_str}::{sha256[:12]}",
            filename=path.name,
            filepath=rel_path_str,
            project=project,
            topic=topic,
            file_size=stat.st_size,
            last_modified=datetime.fromtimestamp(stat.st_mtime),
            sha256_hash=sha256,
            raw_text=raw_text,
        )
        records.append(record)

    logger.info(f"{len(records)} Dokumente in {root_dir} gescannt.")
    return records