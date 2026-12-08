import logging
from dataclasses import dataclass, field
from langchain_core.documents import Document

import config
from src.models import DocumentRecord
from src.analysis.duplicates import DuplicatePair, DuplicateReport
from src.analysis.versions import VersionDeviation, VersionReport
from src.rag.llm_client import get_vector_store

logger = logging.getLogger(__name__)


@dataclass
class ProjectKPIs:
    project: str
    total_docs: int
    exact_duplicates: int
    semantic_duplicates: int
    outdated_versions: int
    similar_warnings: int

    @property
    def total_duplicates(self) -> int:
        return self.exact_duplicates + self.semantic_duplicates

    @property
    def clean_current_docs(self) -> int:
        return max(0, self.total_docs - self.total_duplicates - self.outdated_versions)


@dataclass
class RetrievalResult:
    project: str
    kpis: ProjectKPIs
    relevant_chunks: list[Document] = field(default_factory=list)
    duplicates: list[DuplicatePair] = field(default_factory=list)
    deviations: list[VersionDeviation] = field(default_factory=list)
    similar_warnings: list[DuplicatePair] = field(default_factory=list)


def list_projects(records: list[DocumentRecord]) -> list[str]:
    """Liefert alle erkannten Projektnamen alphabetisch sortiert."""
    return sorted({r.project for r in records})


def detect_project_from_query(query: str, available_projects: list[str]) -> str | None:
    """Ordnet z. B. 'Projekt A' automatisch dem Ordnernamen 'Projekt_A' zu."""
    norm_query = query.lower().replace("_", " ").replace("-", " ")
    for proj in available_projects:
        norm_proj = proj.lower().replace("_", " ").replace("-", " ")
        if norm_proj in norm_query:
            return proj
    return None


def retrieve_project_context(
    query: str,
    records: list[DocumentRecord],
    dup_report: DuplicateReport,
    ver_report: VersionReport,
    project: str | None = None,
    k: int = config.TOP_K_RESULTS,
) -> RetrievalResult:
    """
    Führt eine gefilterte semantische Suche in ChromaDB durch und bündelt
    alle Projekt-KPIs, Dubletten und Versionsabweichungen.
    """
    available = list_projects(records)
    selected_project = project or detect_project_from_query(query, available) or "Alle Projekte"

    if selected_project != "Alle Projekte":
        proj_records = [r for r in records if r.project == selected_project]
        exact_dups = [d for d in dup_report.exact_duplicates if d.project == selected_project]
        sem_dups = [d for d in dup_report.semantic_duplicates if d.project == selected_project]
        sim_warns = [d for d in dup_report.similar_warnings if d.project == selected_project]
        deviations = [v for v in ver_report.deviations if v.project == selected_project]
        chroma_filter = {"project": selected_project}
    else:
        proj_records = records
        exact_dups = dup_report.exact_duplicates
        sem_dups = dup_report.semantic_duplicates
        sim_warns = dup_report.similar_warnings
        deviations = ver_report.deviations
        chroma_filter = None

    kpis = ProjectKPIs(
        project=selected_project,
        total_docs=len(proj_records),
        exact_duplicates=len(exact_dups),
        semantic_duplicates=len(sem_dups),
        outdated_versions=len(deviations),
        similar_warnings=len(sim_warns),
    )

    # Pfade von Dubletten und veralteten Versionen sammeln, damit das LLM nur aktuelle Fakten sieht
    excluded_paths = {
        r.filepath
        for r in proj_records
        if r.is_duplicate or r.version_status == "outdated"
    }

    vector_store = get_vector_store()
    raw_chunks = vector_store.similarity_search(query, k=k * 2, filter=chroma_filter)
    chunks = [
        doc for doc in raw_chunks
        if doc.metadata.get("filepath") not in excluded_paths
    ][:k]

    logger.info(
        f"Retrieval für '{selected_project}': {len(chunks)} aktuelle Chunks "
        f"(aus {len(raw_chunks)} Treffern gefiltert)."
    )

    return RetrievalResult(
        project=selected_project,
        kpis=kpis,
        relevant_chunks=chunks,
        duplicates=exact_dups + sem_dups,
        deviations=deviations,
        similar_warnings=sim_warns,
    )