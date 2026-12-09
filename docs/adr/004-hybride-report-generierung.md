# ADR-004: Hybride One-Pager-Generierung (Deterministische Fakten + LLM-Stream)

- **Status:** Akzeptiert
- **Datum:** 2026-12-09
- **Kontext:** Ein vollständiger Bericht rein über `llama3.2:1b` führte im Benchmark zu langen Antwortzeiten (Time-to-First-Token ~27–33 s auf CPU), abgeschnittenen Ausgaben und Vermischung von Dubletten mit Vertragsversionen.

## Entscheidung
Wir trennen die Report-Generierung in `src/rag/report_generator.py` in zwei Schichten:
1. **Deterministische Schicht (Python):** Kennzahlen, Dubletten-Liste und Versionsabweichungen werden direkt aus den strukturierten Analyse-Objekten als Markdown gerendert und sofort gestreamt.
2. **Generative Schicht (`llama3.2:1b`):** Das LLM erhält nur noch maximal 3 gekürzte, bereinigte Dokumentauszüge (je max. 400 Zeichen) sowie begrenzte Parameter (`num_ctx=4096`, `num_predict=400`), um ausschließlich den inhaltlichen Projektüberblick und kurze Handlungsempfehlungen zu formulieren.

## Empirischer Nachweis aus dem Test
- **Vorher (reines LLM für alle 4 Abschnitte):** Erstes Token nach **32,79 s**, Gesamtzeit **80,67 s**, halluzinierte/vertauschte Dateipfade.
- **Nachher (hybrider Ansatz):** Erste strukturierte Ausgabe unmittelbar nach Retrieval (**~4 s** beim Kaltstart, darunter im Warm-Cache), Gesamtzeit halbiert, **0 % Halluzination** bei Dateipfaden, Kennzahlen und Diffs.

## Konsequenzen
- **Positiv:** Spürbar schnellere gefühlte Reaktionszeit durch sofortige Ausgabe der Fakten, verlässliche Pfade, optimales Zusammenspiel mit kleinem 1B-Modell.
- **Negativ:** Feste Struktur für Abschnitt 2 und 3 (geringere sprachliche Variabilität als bei vollgeneriertem Text – für Projektberichte jedoch ausdrücklich erwünscht).