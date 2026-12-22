# Analoge Foto-Sammlung

Windows-Anwendung zum schnellen Digitalisieren analoger Papierfotos. Ein physischer Umschlag wird zu genau einem digitalen Ordner. Innerhalb einer Sammlung sind beliebig viele Scanvorgänge möglich; die Nummerierung läuft sammlungsweit durch.

Die App steuert Scanner und Bildverarbeitung, statt Treiber oder Segmentierung selbst neu zu erfinden.

## Ablauf

1. **Neue Sammlung** benennen, optional ein ungefähres Jahr angeben.
2. Mehrere Fotos auf den Scanner legen (Abstand lassen, nicht überlappen).
3. **Scan starten** – oder eine vorhandene Scan-Datei importieren.
4. Weitere Gruppen scannen, solange der Umschlag nicht leer ist.
5. In der Übersicht drehen, unsichere Erkennungen prüfen, fehlende Fotos manuell ausschneiden.
6. **Sammlung abschließen** – nummerierte JPEGs plus `collection.json` landen im Zielordner (lokal oder NAS).

## Technik

| Bereich | Umsetzung |
| --- | --- |
| GUI | PySide6 |
| Scanner | [NAPS2](https://www.naps2.com/) CLI (`NAPS2.Console.exe`) |
| Foto-Trennung | OpenCV (austauschbarer Schritt, Rohscans bleiben erhalten) |
| Datumsstempel | Tesseract, falls installiert; unsichere Werte kommen nicht in den Dateinamen |
| Export | JPEG Qualität 95, fortlaufende Nummer, optionales Datum, EXIF nur bei sicherem OCR-Datum |

Dateinamen:

```text
Urlaub_1994_001_1994-08-14.jpg
Urlaub_1994_002.jpg
```

## Installation

Voraussetzungen: Python 3.11+, Windows.

```bat
run.bat
```

Oder manuell:

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m app
```

### Scanner (NAPS2)

1. [NAPS2](https://www.naps2.com/) installieren.
2. Einmal in der NAPS2-Oberfläche einen Testscan machen.
3. In dieser App unter **Einstellungen** den Pfad zu `NAPS2.Console.exe` setzen (Standard: `C:\Program Files\NAPS2\NAPS2.Console.exe`).
4. Treiber `wia` oder `twain` wählen und **Geräte laden**.
5. Optional ein in NAPS2 gespeichertes Profil eintragen.

Ohne Scanner kann jede Bilddatei eines Flachbettscans importiert werden.

### Datums-OCR (optional)

[Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) installieren und den Pfad in den Einstellungen setzen. Ohne Tesseract funktioniert der Rest der Pipeline unverändert.

## Einstellungen

- Arbeitsverzeichnis für unfertige Sammlungen
- Export-/NAS-Pfad
- 600 DPI, Farbe, A4 als Startwerte
- Rohscans optional mitexportieren

Unfertige Sammlungen werden nach einem Absturz beim nächsten Start angeboten. Vorhandene Exportordner werden nicht überschrieben.

## Entwicklung

```bat
python -m pytest
```

Das Konzept steht in `konzept_analogfoto_scanner_workflow.md`.
