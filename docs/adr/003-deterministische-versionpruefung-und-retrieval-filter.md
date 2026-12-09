# ADR-003: Deterministische Versionsprüfung & Pre-LLM-Filterung veralteter Chunks

- **Status:** Akzeptiert
- **Datum:** 2026-12-09
- **Kontext:** In Projektordnern liegen oft alte Entwürfe (`v1`) neben finalen Versionen (`v2_final`). Werden alle Dokumente ungefiltert an das RAG-Retrieval übergeben, zieht die Vektorsuche Chunks aus veralteten Ständen und das LLM liefert veraltete Zahlen.

## Entscheidung
1. **Deterministische Versionsanalyse (`src/analysis/versions.py`):** Gruppierung über normalisierte Dateinamen, Sortierung nach Versionsnummer → Reifegrad (`final` > neutral > `entwurf`) → Änderungsdatum. Konkrete Änderungen werden per Python `difflib.SequenceMatcher` extrahiert.
2. **Pre-LLM-Filterung im Retriever (`src/rag/retriever.py`):** Vor der Übergabe an das LLM werden alle Chunks ausgefiltert, deren Quelldatei als `is_duplicate=True` oder `version_status="outdated"` markiert ist.

## Empirischer Nachweis aus dem Test
Ohne Pre-LLM-Filterung nannte `llama3.2:1b` im One-Pager das veraltete Vertragsbudget aus `v1` (**120.000 EUR**, Abschluss `31.03.2027`). Erst durch das Ausfiltern veralteter Chunks vor dem Prompt-Bau liefert der Bericht zuverlässig den aktuellen Stand aus `v2_final` (**145.000 EUR**, Abschluss `30.04.2027`).

## Konsequenzen
- **Positiv:** Kein LLM-Overhead für Versionsvergleiche (< 10 ms Laufzeit), 100 % nachvollziehbare Text-Diffs, deutlich höhere Faktenqualität im RAG-Output.
- **Negativ:** Abhängig von erkennbaren Namenskonventionen (`v1`, `v2`, `rev`, `final`, `entwurf`). Völlig abweichend benannte Nachfolger werden nur über Ähnlichkeits-Hinweise sichtbar.