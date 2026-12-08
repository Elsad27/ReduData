from pathlib import Path
from docx import Document as DocxDocument

ROOT = Path(__file__).resolve().parent.parent / "data" / "root"


def write_txt(rel_path: str, content: str) -> None:
    path = ROOT / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")


def write_docx(rel_path: str, title: str, paragraphs: list[str]) -> None:
    path = ROOT / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = DocxDocument()
    doc.add_heading(title, level=1)
    for p in paragraphs:
        doc.add_paragraph(p)
    doc.save(path)


def main() -> None:
    # --- PROJEKT A: 1. Vertrag v1 (veraltet) ---
    write_txt(
        "Projekt_A/Vertraege/Vertrag_ProjektA_v1.txt",
        """
        Rahmenvertrag Projekt A (Version 1 - Entwurf, Stand: 15.09.2026)
        Auftraggeber: Musterbau GmbH | Projektleiter: Markus Müller
        Gesamtbudget: 120.000 EUR netto.
        Geplanter Projektabschluss (Meilenstein Final): 31.03.2027.
        Lieferumfang: Automatisierte Dokumentenanalyse und lokale Datenbankanbindung.
        Zahlungsziel: 30 Tage nach Rechnungsstellung.
        """,
    )

    # --- PROJEKT A: 2. Vertrag v2 (aktuell, mit Budget- & Terminabweichung!) ---
    write_txt(
        "Projekt_A/Vertraege/Vertrag_ProjektA_v2_final.txt",
        """
        Rahmenvertrag Projekt A (Version 2 - Final, Stand: 10.11.2026)
        Auftraggeber: Musterbau GmbH | Projektleiter: Markus Müller
        Gesamtbudget: 145.000 EUR netto (Erhöhung um 25.000 EUR wegen Zusatzmodul Sicherheit).
        Geplanter Projektabschluss (Meilenstein Final): 30.04.2027 (um 1 Monat verschoben).
        Lieferumfang: Automatisierte Dokumentenanalyse, lokale Datenbankanbindung und Papierkorb-Schutz.
        Zahlungsziel: 14 Tage nach Rechnungsstellung.
        """,
    )

    # --- PROJEKT A: 3. Statusbericht + 4. EXAKTE DUBLETTE im anderen Ordner ---
    status_text = """
    Statusbericht Projekt A – November 2026
    Fortschritt: 65 % der Meilensteine erreicht.
    Offene Risiken: Unterschiedliche Dateiformate (PDF, DOCX, TXT) in den Fachabteilungen.
    Nächster Schritt: Pilotbetrieb mit dem Projektteam ab KW 50.
    Verantwortlich: Markus Müller.
    """
    write_txt("Projekt_A/Berichte/Statusbericht_Nov2026.txt", status_text)
    write_txt("Projekt_A/Archiv/Kopie_Statusbericht_Nov2026.txt", status_text)

    # --- PROJEKT A: 5. Besprechungsprotokoll als DOCX + 6. EXAKTE DUBLETTE ---
    meeting_paragraphs = [
        "Datum: 12.11.2026 | Teilnehmer: Markus Müller, Team BEL",
        "Beschluss 1: Die bestehende Ordnerstruktur (root -> Projekt -> Thema) muss unverändert bleiben.",
        "Beschluss 2: Antwortzeit des Systems soll maximal 3 Sekunden ab Anfrage betragen.",
        "Beschluss 3: Erkannte Dubletten werden niemals automatisch gelöscht, sondern nur zur Löschung vorgeschlagen.",
    ]
    write_docx("Projekt_A/Berichte/Meeting_Protokoll_Nov.docx", "Besprechungsprotokoll Projekt A", meeting_paragraphs)
    # Exakte Byte-Kopie für Hash-Test:
    src_docx = ROOT / "Projekt_A/Berichte/Meeting_Protokoll_Nov.docx"
    dst_docx = ROOT / "Projekt_A/Vertraege/Meeting_Protokoll_Nov_backup.docx"
    dst_docx.parent.mkdir(parents=True, exist_ok=True)
    dst_docx.write_bytes(src_docx.read_bytes())

    # --- PROJEKT A: 7. Ähnliche Datei (kein Duplikat! Test gegen False Positives) ---
    write_txt(
        "Projekt_A/Berichte/Statusbericht_Okt2026.txt",
        """
        Statusbericht Projekt A – Oktober 2026
        Fortschritt: 40 % der Meilensteine erreicht.
        Offene Risiken: Noch keine finale Entscheidung zur Vektordatenbank getroffen.
        Nächster Schritt: Architektur-Workshop am 12.11.2026.
        Verantwortlich: Markus Müller.
        """,
    )

    # --- PROJEKT B: Abgrenzungstest für Projekt-Filter ---
    write_txt(
        "Projekt_B/Konzept/ProjektB_Uebersicht.txt",
        """
        Projekt B – Neubau Lagerhalle Süd
        Gesamtbudget: 850.000 EUR. Projektleitung: Anna Weber.
        Dieses Dokument gehört NICHT zu Projekt A und darf bei einer Abfrage zu Projekt A nicht erscheinen.
        """,
    )

    print(f"Testdaten erfolgreich in {ROOT} erstellt.")


if __name__ == "__main__":
    main()