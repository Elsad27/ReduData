import logging
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

import config
from src.models import DocumentRecord
from src.rag.llm_client import get_vector_store

logger = logging.getLogger(__name__)


def _build_metadata(record: DocumentRecord, chunk_index: int) -> dict:
    """Erstellt Chroma-kompatible Metadaten (keine None-Werte erlaubt)."""
    return {
        "file_id": record.file_id,
        "filename": record.filename,
        "filepath": record.filepath,
        "project": record.project,
        "topic": record.topic,
        "file_size": record.file_size,
        "last_modified": record.last_modified.isoformat(),
        "sha256_hash": record.sha256_hash,
        "is_duplicate": record.is_duplicate,
        "duplicate_of": record.duplicate_of or "",
        "duplicate_type": record.duplicate_type or "",
        "version_status": record.version_status,
        "newer_version_path": record.newer_version_path or "",
        "version_diff_summary": record.version_diff_summary or "",
        "chunk_index": chunk_index,
    }


def index_documents(
    records: list[DocumentRecord],
    collection_name: str = config.CHROMA_COLLECTION,
    force_reindex: bool = False,
) -> dict[str, int]:
    """
    Indexiert DocumentRecords in ChromaDB.
    Überspringt unveränderte Dateien (gleicher filepath + sha256_hash), sofern force_reindex=False.
    """
    vector_store = get_vector_store(collection_name)
    collection = vector_store._collection

    if force_reindex and collection.count() > 0:
        existing_ids = collection.get(include=[])["ids"]
        if existing_ids:
            collection.delete(ids=existing_ids)
            logger.info(f"Collection '{collection_name}' geleert ({len(existing_ids)} Chunks entfernt).")

    # Bereits indexierte (filepath -> sha256_hash) ermitteln
    existing_hashes: dict[str, str] = {}
    if collection.count() > 0:
        stored = collection.get(include=["metadatas"])
        for meta in stored.get("metadatas") or []:
            if meta and "filepath" in meta and "sha256_hash" in meta:
                existing_hashes[meta["filepath"]] = meta["sha256_hash"]

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
    )

    stats = {"indexed_files": 0, "skipped_files": 0, "total_chunks": 0}

    for record in records:
        if not record.raw_text.strip():
            logger.warning(f"Leerer Textinhalt übersprungen: {record.filepath}")
            stats["skipped_files"] += 1
            continue

        # Inkrementelle Prüfung: Datei unverändert?
        if not force_reindex and existing_hashes.get(record.filepath) == record.sha256_hash:
            stats["skipped_files"] += 1
            continue

        # Falls Datei existiert, aber geändert wurde -> alte Chunks dieses Pfads entfernen
        if record.filepath in existing_hashes:
            old_entries = collection.get(where={"filepath": record.filepath}, include=[])
            if old_entries["ids"]:
                collection.delete(ids=old_entries["ids"])

        chunks = splitter.split_text(record.raw_text)
        docs = [
            Document(page_content=chunk, metadata=_build_metadata(record, idx))
            for idx, chunk in enumerate(chunks)
        ]
        ids = [f"{record.file_id}::chunk_{idx}" for idx in range(len(chunks))]

        vector_store.add_documents(documents=docs, ids=ids)
        stats["indexed_files"] += 1
        stats["total_chunks"] += len(chunks)
        logger.info(f"Indexiert: {record.filepath} ({len(chunks)} Chunks)")

    return stats