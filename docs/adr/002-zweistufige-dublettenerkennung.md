# ADR-002: Zweistufige Dublettenerkennung mit Versions-Schutz

- **Status:** Akzeptiert
- **Datum:** 2026-12-09
- **Kontext:** Projektordner enthalten sowohl exakte Dateikopien (z. B. Backups) als auch inhaltlich sehr ähnliche Dokumente (z. B. Monatsberichte oder verschiedene Vertragsversionen). Fehlalarme bergen das Risiko, relevante Dokumente zum Löschen vorzuschlagen.

## Entscheidung
Die Dublettenerkennung erfolgt zweistufig pro Projekt und ohne automatische Löschung:
1. **Stufe 1 – Exakte Dubletten (SHA-256):** Bit-identische Dateien werden deterministisch mit 100 % Genauigkeit erkannt. Eine Pfad-Heuristik (`kopie`, `backup`, `archiv`) wählt automatisch das Original.
2. **Stufe 2 – Semantische Dubletten (`bge-m3` Cosine-Similarity):**
   - `>= 0.97`: Semantische Dublette
   - `0.80 – < 0.97`: Reiner Ähnlichkeits-Hinweis (kein Löschvorschlag)
3. **Versions-Schutz:** Dateipaare mit identischem Basisnamen und Versions-Tags (`v1`, `v2`, `final`, `entwurf`) werden explizit von Stufe 2 ausgeschlossen und an die Versionsprüfung übergeben.

## Empirischer Nachweis aus dem Test
Bei einem ursprünglichen Schwellenwert von `0.95` erreichten `Vertrag_ProjektA_v1.txt` und `Vertrag_ProjektA_v2_final.txt` eine Ähnlichkeit von **95,4 %** und wurden fälschlich als semantische Dublette markiert. Durch Anhebung auf `0.97` plus Versions-Schutz wurden beide Verträge korrekt als Versionspaar getrennt und Monatsberichte (83,0 %) als Hinweis eingestuft.

## Konsequenzen
- **Positiv:** Keine Fehlalarme bei Vertragsversionen oder wiederkehrenden Berichten; sofortige Hash-Prüfung ohne GPU.
- **Negativ:** Leicht umformulierte Kopien unterhalb von 97 % Ähnlichkeit erscheinen nur als Hinweis statt als harter Löschvorschlag (bewusst konservativer Trade-off für Datensicherheit).