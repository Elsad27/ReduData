# ADR-001: Lokaler RAG-Stack (Ollama, ChromaDB, Streamlit) statt Cloud-APIs

- **Status:** Akzeptiert
- **Datum:** 2026-12-09
- **Kontext:** ReduData analysiert interne Projektordner (Verträge, Statusberichte, Protokolle). Sensible Unternehmensdaten dürfen das lokale System nicht verlassen; gleichzeitig soll das System ohne laufende API-Kosten und ohne Internetabhängigkeit demonstrierbar sein.

## Entscheidung
Wir nutzen einen vollständig lokalen Stack:
- **LLM:** `llama3.2:1b` über Ollama (lokal, geringer RAM-Bedarf)
- **Embeddings:** `bge-m3` über Ollama (starke Mehrsprachigkeit für deutsche Dokumente)
- **Vektordatenbank:** ChromaDB im Docker-Container mit inkrementeller Indexierung (SHA-256-Abgleich)
- **UI:** Streamlit für schnelles Prototyping mit nativem Token-Streaming (`st.write_stream`)

## Verworfene Alternativen
- **Cloud-LLMs (OpenAI / Anthropic):** Datenschutzrisiko bei vertraulichen Projektdaten, laufende API-Kosten, Netzwerklatenz.
- **Größere lokale Modelle (z. B. 8B/70B):** Auf Standard-Laptops ohne dedizierte GPU zu langsam für interaktive Suchanfragen.

## Konsequenzen
- **Positiv:** 100 % Datenschutz (Offline-fähig), keine API-Kosten, reproduzierbares Docker-Setup.
- **Negativ:** Kleinere 1B-Modelle neigen bei langen Prompts zu Ungenauigkeiten und höherer CPU-Latenz → erfordert strikte Prompt-Optimierung und Auslagerung deterministischer Logik in Python (siehe ADR-003 und ADR-004).