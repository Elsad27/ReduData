from typing import Iterator
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from src.rag.llm_client import get_llm
from src.rag.retriever import RetrievalResult

SUMMARY_PROMPT = ChatPromptTemplate.from_template(
    """Du bist ReduData, ein knapper Projektmanagement-Assistent für {project}.
Fasse NUR auf Basis der folgenden Dokumentauszüge die wichtigsten Projektfakten (Budget, Termine, Status, Risiken) auf Deutsch zusammen und gib 2 kurze Handlungsempfehlungen.
Erfinde nichts. Nenne Dateinamen in Klammern als Quelle. Maximal 6 Stichpunkte insgesamt.

ANFRAGE: {query}

DOKUMENTAUSZÜGE:
{context_text}

Antworte exakt in dieser Struktur:
### 1. Projektüberblick & Kerninfos
- ...

### 4. Handlungsempfehlung
- ...
"""
)


def _format_chunks(result: RetrievalResult) -> str:
    if not result.relevant_chunks:
        return "Keine relevanten Textauszüge gefunden."

    blocks = []
    # Max. 3 Chunks à 400 Zeichen -> schneller Prompt-Durchlauf auf CPU
    for doc in result.relevant_chunks[:3]:
        src = doc.metadata.get("filename", "Unbekannt")
        snippet = doc.page_content[:400].strip()
        blocks.append(f"[{src}]\n{snippet}")
    return "\n\n".join(blocks)


def _render_duplicates_section(result: RetrievalResult) -> str:
    lines = ["### 2. Dubletten & Aufräumvorschläge"]
    if not result.duplicates:
        lines.append("- Keine Dubletten erkannt.")
    else:
        for d in result.duplicates:
            lines.append(
                f"- **`{d.duplicate_path}`** ({d.match_type}, {d.similarity:.0%}) "
                f"→ Original: `{d.original_path}`"
            )
        lines.append(
            "- *Hinweis: Es erfolgt keine automatische Löschung – Dateien können manuell im Papierkorb-Workflow bereinigt werden.*"
        )
    return "\n".join(lines)


def _render_versions_section(result: RetrievalResult) -> str:
    lines = ["### 3. Versionsabweichungen"]
    if not result.deviations:
        lines.append("- Keine veralteten Dokumentversionen erkannt.")
    else:
        for v in result.deviations:
            lines.append(
                f"- **Veraltet:** `{v.old_path}` ({v.old_version_label}) "
                f"→ **Aktuell:** `{v.new_path}` ({v.new_version_label})"
            )
            lines.append(f"  - *Änderungen:* {v.diff_summary}")
    return "\n".join(lines)


def stream_report(query: str, result: RetrievalResult) -> Iterator[str]:
    """
    Hybrider One-Pager:
    - Deterministische Fakten (Dubletten & Versionen) werden fehlerfrei aus Python gerendert.
    - Semantische Zusammenfassung & Empfehlung werden vom lokalen LLM gestreamt.
    """
    # 1. Deterministische Fakten sofort ausliefern (TTFT < 0.1s für den Nutzer)
    yield f"## One-Pager: {result.project}\n\n"
    yield (
        f"**Kennzahlen:** {result.kpis.total_docs} Dokumente gesamt | "
        f"{result.kpis.total_duplicates} Dubletten | "
        f"{result.kpis.outdated_versions} veraltete Versionen\n\n"
    )
    yield _render_duplicates_section(result) + "\n\n"
    yield _render_versions_section(result) + "\n\n"

    # 2. KI-Teil (kompakt & gestreamt)
    chain = SUMMARY_PROMPT | get_llm() | StrOutputParser()
    yield from chain.stream(
        {
            "project": result.project,
            "query": query,
            "context_text": _format_chunks(result),
        }
    )


def generate_report(query: str, result: RetrievalResult) -> str:
    """Erzeugt den vollständigen One-Pager-Bericht als String."""
    return "".join(stream_report(query, result))