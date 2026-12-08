import logging
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

import config
from src.models import DocumentRecord
from src.rag.llm_client import get_embedding_model

logger = logging.getLogger(__name__)

COPY_HINTS = ("kopie", "copy", "backup", "bak", "archiv", "alt", "old", "duplikat")
VERSION_TAG_PATTERN = re.compile(
    r"(?:[_\-\s]+(?:v\d+(?:\.\d+)?|rev\d+|final|entwurf|draft))+",
    re.IGNORECASE,
)


@dataclass
class DuplicatePair:
    original_path: str
    duplicate_path: str
    project: str
    match_type: str  # "exact", "semantic", "similar"
    similarity: float


@dataclass
class DuplicateReport:
    exact_duplicates: list[DuplicatePair] = field(default_factory=list)
    semantic_duplicates: list[DuplicatePair] = field(default_factory=list)
    similar_warnings: list[DuplicatePair] = field(default_factory=list)

    @property
    def total_duplicates(self) -> int:
        return len(self.exact_duplicates) + len(self.semantic_duplicates)


def _original_priority(record: DocumentRecord) -> tuple[int, int, str]:
    """
    Sortierschlüssel zur Wahl des Originals bei identischem Inhalt.
    Bevorzugt Dateien ohne Kopie-/Backup-Hinweis im Pfad und mit kürzerem Pfad.
    """
    lower_path = record.filepath.lower()
    has_copy_hint = 1 if any(hint in lower_path for hint in COPY_HINTS) else 0
    return (has_copy_hint, len(record.filepath), record.filepath)


def _normalize_version_stem(filename: str) -> tuple[str, bool]:
    """Entfernt Versions-Tags (z. B. _v1, _v2_final) und meldet, ob ein Tag vorhanden war."""
    stem = Path(filename).stem
    normalized = VERSION_TAG_PATTERN.sub("", stem).strip("_- ").lower()
    has_version_tag = normalized != stem.lower()
    return normalized, has_version_tag


def _is_version_pair(rec_a: DocumentRecord, rec_b: DocumentRecord) -> bool:
    """Erkennt, ob zwei Dateien verschiedene Versionen desselben Dokuments sind."""
    base_a, tag_a = _normalize_version_stem(rec_a.filename)
    base_b, tag_b = _normalize_version_stem(rec_b.filename)
    return base_a == base_b and (tag_a or tag_b)


def _cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    norm_a = np.linalg.norm(vec_a)
    norm_b = np.linalg.norm(vec_b)
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return float(np.dot(vec_a, vec_b) / (norm_a * norm_b))


def detect_duplicates(
    records: list[DocumentRecord],
    check_semantic: bool = True,
) -> DuplicateReport:
    """
    Führt eine zweistufige Dublettenerkennung pro Projekt durch und
    aktualisiert die Felder der übergebenen DocumentRecord-Objekte direkt.
    """
    report = DuplicateReport()

    for rec in records:
        rec.is_duplicate = False
        rec.duplicate_of = None
        rec.duplicate_type = None

    by_project: dict[str, list[DocumentRecord]] = defaultdict(list)
    for rec in records:
        by_project[rec.project].append(rec)

    for project, proj_records in by_project.items():
        # --- STUFE 1: Exakte Dubletten über SHA-256 ---
        by_hash: dict[str, list[DocumentRecord]] = defaultdict(list)
        for rec in proj_records:
            by_hash[rec.sha256_hash].append(rec)

        unique_records: list[DocumentRecord] = []
        for _, group in by_hash.items():
            group_sorted = sorted(group, key=_original_priority)
            original = group_sorted[0]
            unique_records.append(original)

            for dup in group_sorted[1:]:
                dup.is_duplicate = True
                dup.duplicate_of = original.filepath
                dup.duplicate_type = "exact"
                report.exact_duplicates.append(
                    DuplicatePair(
                        original_path=original.filepath,
                        duplicate_path=dup.filepath,
                        project=project,
                        match_type="exact",
                        similarity=1.0,
                    )
                )
                logger.info(f"Exakte Dublette erkannt: {dup.filepath} == {original.filepath}")

        # --- STUFE 2: Semantische Ähnlichkeit via bge-m3 Embeddings ---
        if not check_semantic:
            continue

        text_records = [r for r in unique_records if r.raw_text.strip()]
        if len(text_records) < 2:
            continue

        embedding_model = get_embedding_model()
        texts = [r.raw_text[:4000] for r in text_records]
        vectors = [np.array(v, dtype=np.float32) for v in embedding_model.embed_documents(texts)]

        for i in range(len(text_records)):
            if text_records[i].is_duplicate:
                continue
            for j in range(i + 1, len(text_records)):
                if text_records[j].is_duplicate:
                    continue

                sim = _cosine_similarity(vectors[i], vectors[j])
                version_pair = _is_version_pair(text_records[i], text_records[j])

                if sim >= config.DUPLICATE_SIMILARITY_THRESHOLD and not version_pair:
                    pair_sorted = sorted([text_records[i], text_records[j]], key=_original_priority)
                    orig, dup = pair_sorted[0], pair_sorted[1]
                    dup.is_duplicate = True
                    dup.duplicate_of = orig.filepath
                    dup.duplicate_type = "semantic"
                    report.semantic_duplicates.append(
                        DuplicatePair(
                            original_path=orig.filepath,
                            duplicate_path=dup.filepath,
                            project=project,
                            match_type="semantic",
                            similarity=round(sim, 4),
                        )
                    )
                    logger.info(
                        f"Semantische Dublette ({sim:.2%}): {dup.filepath} ~ {orig.filepath}"
                    )

                elif sim >= config.SIMILAR_WARNING_THRESHOLD:
                    report.similar_warnings.append(
                        DuplicatePair(
                            original_path=text_records[i].filepath,
                            duplicate_path=text_records[j].filepath,
                            project=project,
                            match_type="similar",
                            similarity=round(sim, 4),
                        )
                    )
                    logger.info(
                        f"Ähnliches Dokument (Hinweis, {sim:.2%}): "
                        f"{text_records[i].filepath} <-> {text_records[j].filepath}"
                    )

    return report