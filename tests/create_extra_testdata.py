from pathlib import Path
from docx import Document

import config


def write_text_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")


def write_docx_file(path: Path, title: str, paragraphs: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    doc.add_heading(title, level=1)
    for p in paragraphs:
        doc.add_paragraph(p)
    doc.save(path)


def write_simple_pdf(path: Path, lines: list[str]) -> None:
    """Erzeugt ohne Zusatzpakete ein sauberes PDF-1.4 mit WinAnsiEncoding für Umlaute."""
    path.parent.mkdir(parents=True, exist_ok=True)

    def _escape(text: str) -> str:
        return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    stream_cmds = ["BT", "/F1 11 Tf", "50 780 Td", "16 TL"]
    for idx, line in enumerate(lines):
        escaped = _escape(line)
        stream_cmds.append(f"({escaped}) Tj" if idx == 0 else f"T* ({escaped}) Tj")
    stream_cmds.append("ET")
    stream_bytes = "\n".join(stream_cmds).encode("latin-1", errors="replace")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        b"/Encoding /WinAnsiEncoding >>\nendobj\n",
        f"5 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
        + stream_bytes
        + b"\nendstream\nendobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    pdf.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "ascii"
        )
    )
    path.write_bytes(pdf)


def main() -> None:
    root = config.DATA_ROOT

    # --- PROJEKT B: Multi-Projekt + Semantische Dublette (TXT vs. DOCX) + PDF ---
    status_b_lines = [
        "Statusbericht Projekt B - ERP-Anbindung (Stand: 20.11.2026)",
        "Projektleitung: Sarah Becker",
        "Gesamtbudget: 85.000 EUR netto, bisher abgerufen: 34.000 EUR (40%).",
        "Geplanter Go-Live: 15.06.2027.",
        "Aktueller Fortschritt: REST-Schnittstelle zum Warenwirtschaftssystem erfolgreich getestet.",
        "Offenes Risiko: Lieferverzug beim externen Dienstleister für das Rechte- und Rollenkonzept.",
        "Nächster Meilenstein: Integrationstest in der Staging-Umgebung am 18.01.2027.",
    ]
    write_text_file(
        root / "Projekt_B" / "Berichte" / "Statusbericht_ProjektB_Nov2026.txt",
        "\n".join(status_b_lines),
    )

    # Minimale Umformulierung + anderes Format (.docx) -> anderer SHA-256, aber semantische Dublette (>= 97%)
    write_docx_file(
        root / "Projekt_B" / "Berichte" / "Statusbericht_ProjektB_Nov2026_Export.docx",
        "Export: Statusbericht Projekt B - ERP-Anbindung (20.11.2026)",
        status_b_lines[1:],
    )

    write_simple_pdf(
        root / "Projekt_B" / "Protokolle" / "Meeting_Protokoll_ProjektB_Nov2026.pdf",
        [
            "Meeting-Protokoll Projekt B (Datum: 24.11.2026)",
            "Teilnehmer: Sarah Becker, Lukas Weber, IT-Betrieb",
            "Beschluss 1: Staging-Server wird bis 15.12.2026 durch IT-Betrieb bereitgestellt.",
            "Beschluss 2: Wöchentlicher Abstimmungstermin mit dem Dienstleister jeden Dienstag.",
            "Risiko: Fehlende Testdaten aus der Buchhaltung könnten den Integrationstest verzögern.",
            "Verantwortlich für Testdaten-Export: Lukas Weber bis 05.01.2027.",
        ],
    )

    write_text_file(
        root / "Projekt_B" / "Vertraege" / "Spezifikation_ProjektB.txt",
        """Technische Spezifikation Projekt B - ERP-Schnittstelle
Datenformat: JSON über HTTPS mit OAuth2-Authentifizierung.
Synchronisationsintervall: Alle 15 Minuten für Auftrags- und Bestandsdaten.
Verfügbarkeit: Mindestens 99,5% im Regelbetrieb (Montag bis Freitag, 06:00 - 20:00 Uhr).
Datenschutz: Alle Belegdaten verbleiben auf internen Servern im Rechenzentrum Stuttgart.""",
    )

    # --- PROJEKT C: Sauberes Referenzprojekt (Happy Path: 0 Dubletten, 0 veraltete Versionen) ---
    write_text_file(
        root / "Projekt_C" / "Berichte" / "Projektsteckbrief_ProjektC.txt",
        """Projektsteckbrief Projekt C - Digitale Zeiterfassung
Projektleitung: Tim Weber
Genehmigtes Budget: 42.000 EUR netto.
Projektlaufzeit: 01.02.2027 bis 30.09.2027.
Ziel: Ablösung der manuellen Excel-Stundenzettel in der Fertigung durch NFC-Terminals.""",
    )

    write_docx_file(
        root / "Projekt_C" / "Protokolle" / "Kickoff_Protokoll_ProjektC.docx",
        "Kickoff-Protokoll Projekt C (04.12.2026)",
        [
            "Anwesend: Tim Weber, Betriebsrat, Fertigungsleitung.",
            "Thema 1: Hardware-Auswahl für zwei NFC-Terminals am Halleneingang.",
            "Thema 2: Betriebsvereinbarung zur Arbeitszeiterfassung wird bis Ende Januar geprüft.",
            "Nächster Schritt: Angebotsvergleich von drei Terminal-Anbietern bis 18.12.2026.",
        ],
    )

    print(f"Testdaten erfolgreich unter {root} angelegt.")


if __name__ == "__main__":
    main()