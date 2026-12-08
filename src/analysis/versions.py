import difflib
import logging
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from src.models import DocumentRecord

logger = logging.getLogger(__name__)

VERSION_TAG_PATTERN = re.compile(
    r"(?:[_\-\s]+(?:v\d+(?:\.\d+)?|rev\d+|final|entwurf|draft))+",
    re.IGNORECASE,
)
VERSION_NUM_PATTERN = re.compile(r"(?:v|rev)(\d+)(?:\.(\d+))?", re.IGNORECASE)


@dataclass
class VersionDeviation:
    old_path: str
    new_path: str
    project: str
    old_version_label: str
    new_version_label: str
    diff_summary: str


@dataclass
class VersionReport:
    deviations: list[VersionDeviation] = field(default_factory=list)

    @property
    def total_outdated(self) -> int:
        return len(self.deviations)


def _extract_version_info(filename: str) -> tuple[str, bool, tuple[int, int], int, str]:
    """
    Liefert:
    - normalisierten Basisnamen (ohne Versions-Tags)
    - ob überhaupt ein Versions-Tag vorhanden war
    - Versionsnummer als Tupel (major, minor)
    - Reifegrad-Score (-1=Entwurf/Draft, 0=neutral, 1=Final)
    - lesbares Versions-Label (z. B. 'v2 (final)')
    """
    stem = Path(filename).stem
    normalized = VERSION_TAG_PATTERN.sub("", stem).strip("_- ").lower()
    has_tag = normalized != stem.lower()

    num_match = VERSION_NUM_PATTERN.search(stem)
    if num_match:
        major = int(num_match.group(1))
        minor = int(num_match.group(2)) if num_match.group(2) else 0
        version_num = (major, minor)
        label = f"v{major}.{minor}" if minor else f"v{major}"
    else:
        version_num = (0, 0)
        label = "Basis"

    lower_stem = stem.lower()
    if "final" in lower_stem:
        maturity = 1
        label = f"{label} (final)" if label != "Basis" else "final"
    elif "entwurf" in lower_stem or "draft" in lower_stem:
        maturity = -1
        label = f"{label} (Entwurf)" if label != "Basis" else "Entwurf"
    else:
        maturity = 0

    return normalized, has_tag, version_num, maturity, label


def _summarize_diff(old_text: str, new_text: str, max_changes: int = 5) -> str:
    """Erstellt eine kompakte, menschenlesbare Übersicht der Zeilen-Änderungen."""
    old_lines = [line.strip() for line in old_text.splitlines() if line.strip()]
    new_lines = [line.strip() for line in new_text.splitlines() if line.strip()]

    matcher = difflib.SequenceMatcher(None, old_lines, new_lines)
    changes: list[str] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if tag == "replace":
            old_part = " / ".join(old_lines[i1:i2])
            new_part = " / ".join(new_lines[j1:j2])
            changes.append(f"Geändert: '{old_part}' -> '{new_part}'")
        elif tag == "delete":
            removed = " / ".join(old_lines[i1:i2])
            changes.append(f"Entfernt: '{removed}'")
        elif tag == "insert":
            added = " / ".join(new_lines[j1:j2])
            changes.append(f"Hinzugefügt: '{added}'")

        if len(changes) >= max_changes:
            break

    if not changes:
        return "Keine inhaltlichen Textabweichungen erkannt."
    return " | ".join(changes)


def detect_versions(records: list[DocumentRecord]) -> VersionReport:
    """
    Erkennt zusammengehörige Dokumentversionen pro Projekt, markiert veraltete Stände
    und speichert die konkreten Textabweichungen direkt in den DocumentRecord-Objekten.
    """
    report = VersionReport()

    # Standardwerte zurücksetzen
    for rec in records:
        rec.version_status = "current"
        rec.newer_version_path = None
        rec.version_diff_summary = None

    # Exakte/semantische Dubletten nicht doppelt als Versionen werten
    active_records = [r for r in records if not r.is_duplicate]

    # Nach (Projekt, Basisname) gruppieren
    groups: dict[tuple[str, str], list[tuple[DocumentRecord, bool, tuple[int, int], int, str]]] = defaultdict(list)
    for rec in active_records:
        base_name, has_tag, ver_num, maturity, label = _extract_version_info(rec.filename)
        groups[(rec.project, base_name)].append((rec, has_tag, ver_num, maturity, label))

    for (project, _), items in groups.items():
        if len(items) < 2:
            continue

        # Nur als Versionsgruppe behandeln, wenn mindestens eine Datei ein Versions-Tag trägt
        if not any(item[1] for item in items):
            continue

        # Sortieren: höchste Versionsnummer, dann Reifegrad (final > neutral > entwurf), dann Änderungsdatum
        items_sorted = sorted(
            items,
            key=lambda x: (x[2], x[3], x[0].last_modified, x[0].filepath),
        )

        newest_rec, _, _, _, newest_label = items_sorted[-1]
        newest_rec.version_status = "current"

        for old_rec, _, _, _, old_label in items_sorted[:-1]:
            diff_summary = _summarize_diff(old_rec.raw_text, newest_rec.raw_text)
            old_rec.version_status = "outdated"
            old_rec.newer_version_path = newest_rec.filepath
            old_rec.version_diff_summary = diff_summary

            report.deviations.append(
                VersionDeviation(
                    old_path=old_rec.filepath,
                    new_path=newest_rec.filepath,
                    project=project,
                    old_version_label=old_label,
                    new_version_label=newest_label,
                    diff_summary=diff_summary,
                )
            )
            logger.info(
                f"Veraltete Version erkannt: {old_rec.filepath} ({old_label}) "
                f"-> ersetzt durch {newest_rec.filepath} ({newest_label})"
            )

    return report