import time
import streamlit as st

import config
from src.ingestion.scanner import scan_directory
from src.ingestion.vector_store import index_documents
from src.analysis.duplicates import detect_duplicates
from src.analysis.versions import detect_versions
from src.rag.retriever import list_projects, retrieve_project_context
from src.rag.report_generator import stream_report

st.set_page_config(
    page_title="ReduData – Dokumenten- & Projektanalyse",
    page_icon="📂",
    layout="wide",
)


@st.cache_resource(show_spinner="Scanne Dokumente, prüfe Dubletten & synchronisiere ChromaDB...")
def load_pipeline():
    records = scan_directory(config.DATA_ROOT)
    dup_report = detect_duplicates(records)
    ver_report = detect_versions(records)
    index_stats = index_documents(records)
    return records, dup_report, ver_report, index_stats


records, dup_report, ver_report, index_stats = load_pipeline()
projects = list_projects(records)

# --- SIDEBAR ---
with st.sidebar:
    st.title("📂 ReduData")
    st.caption("Lokale RAG- & Redundanzanalyse")

    selected_project = st.selectbox(
        "Projekt-Filter",
        options=["Automatisch erkennen", "Alle Projekte"] + projects,
        index=0,
    )

    st.divider()
    st.subheader("Systemstatus")
    st.write(f"**Ordner:** `{config.DATA_ROOT.name}/`")
    st.write(f"**LLM:** `{config.LLM_MODEL}`")
    st.write(f"**Embeddings:** `{config.EMBEDDING_MODEL}`")
    st.write(
        f"**Index:** {index_stats['indexed_files']} neu, "
        f"{index_stats['skipped_files']} aus Cache"
    )

    if st.button("🔄 Ordner neu scannen", use_container_width=True):
        st.cache_resource.clear()
        st.rerun()

# --- HAUPTBEREICH ---
st.title("ReduData – Projekt- & Dokumentenanalyse")
st.caption(
    "Durchsuche Projektordner semantisch, erkenne Dubletten sowie veraltete Versionen "
    "und erstelle sofort einen One-Pager-Bericht."
)

# Suchleiste
col_input, col_btn = st.columns([5, 1])
with col_input:
    query = st.text_input(
        "Suchanfrage",
        value="Zeige alle relevanten Infos zu Projekt A",
        label_visibility="collapsed",
        placeholder="z. B. Wie hoch ist das aktuelle Budget in Projekt A?",
    )
with col_btn:
    run_search = st.button("Analysieren", type="primary", use_container_width=True)

if run_search or query:
    proj_filter = None if selected_project == "Automatisch erkennen" else selected_project

    t0 = time.perf_counter()
    result = retrieve_project_context(
        query=query,
        records=records,
        dup_report=dup_report,
        ver_report=ver_report,
        project=proj_filter,
    )
    t_retrieval = time.perf_counter() - t0

    # --- KPI-LEISTE ---
    st.subheader(f"Projekt-Kennzahlen: `{result.project}`")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Dokumente gesamt", result.kpis.total_docs)
    k2.metric("Aktuell & bereinigt", result.kpis.clean_current_docs)
    k3.metric("Erkannte Dubletten", result.kpis.total_duplicates)
    k4.metric("Veraltete Versionen", result.kpis.outdated_versions)

    st.divider()

    # --- TABS FÜR BERICHT & DETAILS ---
    tab_report, tab_dups, tab_vers, tab_sources = st.tabs(
        [
            "📄 One-Pager-Bericht",
            f"🗑️ Dubletten ({len(result.duplicates)})",
            f"🔀 Versionsabweichungen ({len(result.deviations)})",
            f"🔎 Aktuelle Quellen ({len(result.relevant_chunks)})",
        ]
    )

    with tab_report:
        t_stream_start = time.perf_counter()
        st.write_stream(stream_report(query, result))
        t_total = time.perf_counter() - t0
        st.caption(
            f"⏱️ Retrieval: {t_retrieval:.2f}s | Gesamtzeit inkl. LLM-Stream: {t_total:.2f}s"
        )

    with tab_dups:
        if not result.duplicates:
            st.success("Keine Dubletten in diesem Projekt gefunden.")
        else:
            st.info(
                "Es erfolgt keine automatische Löschung. Alle Vorschläge erfordern eine manuelle Freigabe."
            )
            for d in result.duplicates:
                with st.container(border=True):
                    st.markdown(f"**Dublette:** `{d.duplicate_path}`")
                    st.markdown(
                        f"**Original:** `{d.original_path}` · "
                        f"**Typ:** `{d.match_type}` · **Ähnlichkeit:** `{d.similarity:.0%}`"
                    )

        if result.similar_warnings:
            st.markdown("#### Ähnliche Dokumente (nur Hinweis, keine Dublette)")
            for w in result.similar_warnings:
                st.write(
                    f"- `{w.original_path}` ↔ `{w.duplicate_path}` ({w.similarity:.1%})"
                )

    with tab_vers:
        if not result.deviations:
            st.success("Alle gefundenen Dokumente sind auf dem aktuellen Stand.")
        else:
            for v in result.deviations:
                with st.container(border=True):
                    st.markdown(
                        f"**Veraltet:** `{v.old_path}` ({v.old_version_label}) "
                        f"→ **Aktuell:** `{v.new_path}` ({v.new_version_label})"
                    )
                    st.markdown(f"**Änderungen:** {v.diff_summary}")

    with tab_sources:
        st.caption("Nur aktuelle, bereinigte Chunks – Dubletten und veraltete Versionen sind ausgefiltert.")
        for idx, doc in enumerate(result.relevant_chunks, start=1):
            src = doc.metadata.get("filepath", "Unbekannt")
            with st.expander(f"Quelle {idx}: {src}", expanded=(idx == 1)):
                st.text(doc.page_content)