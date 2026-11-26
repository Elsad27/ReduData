from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class DocumentRecord:
    file_id: str
    filename: str
    filepath: str
    project: str
    topic: str
    file_size: int
    last_modified: datetime
    sha256_hash: str
    raw_text: str = ""
    # Werden durch src/analysis ergänzt:
    is_duplicate: bool = False
    duplicate_of: Optional[str] = None
    duplicate_type: Optional[str] = None  # "exact" | "semantic"
    version_status: str = "latest"        # "latest" | "outdated"
    newer_version_path: Optional[str] = None
    version_diff_summary: Optional[str] = None


@dataclass
class QueryKPIs:
    total_documents: int = 0
    duplicate_count: int = 0
    version_deviations: int = 0
    sources: list[str] = field(default_factory=list)