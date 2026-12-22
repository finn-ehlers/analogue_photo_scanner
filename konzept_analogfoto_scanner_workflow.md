# Konzept und technische Spezifikation: Automatisierter Workflow zur Digitalisierung analoger Fotos

**Dokumenttyp:** Projektbriefing / Implementierungsspezifikation für
einen Coding-Agenten\
**Status:** Konzept, Scanner-Hardware noch nicht ausgewählt\
**Zielplattform:** Windows (primär), lokale Verarbeitung, Ausgabe auf
NAS\
**Leitidee:** Ein physischer Foto-Umschlag bzw. eine zusammengehörige
Fotosammlung wird zu genau einem digitalen Ordner. Dieser Ordner darf
aus beliebig vielen einzelnen Scanvorgängen entstehen.

------------------------------------------------------------------------

## 1. Ziel und Problemstellung

Es sollen viele analoge Papierfotos aus alten
Entwicklungs-/Foto-Umschlägen digitalisiert werden. Die Fotos sind
bereits physisch vorsortiert: **Ein Umschlag bzw. eine zusammengehörige
Sammlung entspricht einem digitalen Zielordner.**

Die Digitalisierung soll möglichst weitgehend automatisiert ablaufen.
Insbesondere soll vermieden werden, jedes Foto einzeln auf einen
Flachbettscanner legen, einen Scan auslösen und anschließend manuell
zuschneiden zu müssen.

Gewünschter Ablauf:

1.  Nutzer beginnt eine Sammlung und gibt einmalig einen Ordnernamen
    ein, optional ein ungefähres Aufnahmejahr bzw. weitere Hinweise.
2.  Nutzer legt mehrere Fotos gleichzeitig auf den Scanner.
3.  Nutzer startet einen Scan über die eigene Anwendung.
4.  Der Scan wird automatisch in einzelne Fotos zerlegt, zugeschnitten
    und möglichst korrekt ausgerichtet.
5.  Nutzer kann weitere Scanvorgänge durchführen. **Alle Scanvorgänge
    gehören weiterhin zur aktuell geöffneten Sammlung.**
6.  Wenn alle Fotos des Umschlags verarbeitet wurden, drückt der Nutzer
    „Sammlung abschließen".
7.  Die Anwendung verarbeitet/validiert alle Bilder, vergibt Dateinamen,
    schreibt erkannte Datumsinformationen in den Dateinamen und
    möglichst auch in Metadaten und legt die fertigen JPG-Dateien im
    passenden NAS-Ordner ab.
8.  Danach kann direkt die nächste Sammlung begonnen werden.

Die Bedienung soll sich auf wenige Aktionen beschränken: Sammlung
benennen, mehrfach scannen, Sammlung abschließen.

## 2. Zentrale Anforderungen

### 2.1 Funktionale Muss-Anforderungen

-   [ ] Windows-Desktop-Anwendung mit einfacher grafischer Oberfläche.
-   [ ] Sammlung/Ordner einmalig beginnen und benennen.
-   [ ] Eine Sammlung unterstützt **beliebig viele Scanvorgänge**.
-   [ ] Jeder Scanvorgang kann mehrere Fotos enthalten.
-   [ ] Automatische Erkennung einzelner Fotos innerhalb eines Scans.
-   [ ] Automatischer Zuschnitt auf die erkannten Fotokanten.
-   [ ] Automatische Orientierungskorrektur, soweit zuverlässig möglich.
-   [ ] Ausgabe als einzelne JPG-Dateien.
-   [ ] Eindeutige, fortlaufende Nummerierung innerhalb der Sammlung.
-   [ ] Optional erkanntes Aufnahmedatum zusätzlich in den Dateinamen
    aufnehmen.
-   [ ] Sammlung explizit abschließen; erst dann endgültig
    veröffentlichen/verschieben.
-   [ ] Verarbeitungsfehler und nicht erkannte Fotos sichtbar machen,
    statt Bilder stillschweigend zu verlieren.
-   [ ] Zielverzeichnis konfigurierbar (lokaler Ordner oder
    NAS-Freigabe).

### 2.2 Wichtige Qualitätsanforderungen

-   Möglichst wenig manuelle Bedienung.
-   Lokale Verarbeitung; private Familienfotos sollen nicht an
    Cloud-Dienste übertragen werden.
-   Keine automatische Überschreibung vorhandener Dateien.
-   Unterbrechungen oder Programmabstürze dürfen nicht zum Verlust
    bereits gescannter Bilder führen.
-   Nachvollziehbarkeit: Originalscans sollen bis zum erfolgreichen
    Abschluss verfügbar bleiben.
-   Die Anwendung soll zunächst mit einem einfachen Scanner-Prototyp
    funktionieren und später erweiterbar sein.

### 2.3 Bewusst nicht als Muss-Anforderung

-   Automatische Identifikation von Personen.
-   Vollautomatische inhaltliche Sortierung nach Ereignissen/Orten.
-   Vollautomatische Datumsbestimmung, wenn kein lesbarer Datumsstempel
    vorhanden ist.
-   Cloud-Synchronisation oder Online-Fotoverwaltung.
-   Eine eigene Implementierung der eigentlichen
    Scanner-Treiberkommunikation oder der Foto-Segmentierung, sofern
    bestehende Werkzeuge diese zuverlässig erledigen.

------------------------------------------------------------------------

## 3. Vorgeschlagener Benutzer-Workflow

### 3.1 Sammlung beginnen

Die Hauptansicht soll eine neue Sammlung starten lassen.

Eingaben:

-   **Sammlungsname / Ordnername** (Pflicht), z. B. `Urlaub 1994`,
    `Familie Oma`, `Geburtstag 1987`.
-   **Geschätztes Aufnahmejahr** (optional), z. B. `1994` oder ein
    Zeitraum, falls sinnvoll.
-   Optional eine Notiz zur Sammlung.
-   Scanprofil (zunächst Standardprofil, später auswählbar).

Beim Start wird ein Arbeitsverzeichnis angelegt, beispielsweise:

``` text
<Arbeitsverzeichnis>/
  .work/
    Urlaub 1994_<session-id>/
      session.json
      scans/
      extracted/
      review/
      logs/
```

Der Sammlungsname sollte als Ordnername bereinigt werden (ungültige
Windows-Zeichen, abschließende Punkte/Leerzeichen etc.). Bei bereits
vorhandenem Zielordner muss die Anwendung nachfragen oder einen
eindeutigen Namen vorschlagen. Niemals still überschreiben.

### 3.2 Mehrere Scanvorgänge innerhalb einer Sammlung

Dies ist eine zentrale Anforderung und muss im Datenmodell und in der UI
von Anfang an berücksichtigt werden.

Beispiel:

-   Sammlung `Urlaub 1994` beginnen.
-   Scan 1: sechs Fotos auflegen und scannen.
-   Fotos vom Scanner nehmen, nächste Gruppe auflegen.
-   Scan 2: weitere sechs Fotos scannen.
-   Scan 3: restliche Fotos scannen.
-   Erst danach Sammlung abschließen.

Jeder Scan erhält eine eigene ID bzw. fortlaufende Nummer. Die einzelnen
Scan-Dateien bleiben zunächst getrennt erhalten. Die extrahierten Fotos
aller Scans werden in eine gemeinsame Sammlung aufgenommen und erhalten
am Ende eine **sammlungsweite** fortlaufende Nummerierung.

Wichtig: Die Nummerierung darf nicht bei jedem Scan wieder bei 001
beginnen.

### 3.3 Scan auslösen

Die Anwendung soll über einen Button `Scan starten` einen Scan über das
gewählte Gerät und Scanprofil auslösen.

Zu Beginn sollte ein möglichst einfacher und robuster Weg gewählt
werden. Kandidat ist **NAPS2** mit Kommandozeilensteuerung, sofern das
konkrete Scannermodell und der installierte Treiber unterstützt werden.

Vor der Implementierung muss geprüft werden: - Welche CLI-Befehle und
Parameter die installierte NAPS2-Version tatsächlich unterstützt. - Wie
ein bestimmter Scanner ausgewählt wird. - Wie Scanauflösung, Farbmodus,
Papiergröße/Scanfläche und Ausgabeformat gesetzt werden. - Wie
Fortschritt, Abbruch und Fehler erkannt werden. - Ob mehrere
Seiten/Bilder eines Scanvorgangs in eine Datei oder in mehrere Dateien
geschrieben werden.

Nicht ungeprüft von Beispielparametern aus älteren Versionen ausgehen.
Die CLI-Schnittstelle anhand der installierten Version bzw. offiziellen
Dokumentation verifizieren.

**Windows-Scanner-App:** Der Nutzer hat bereits erfolgreich mit der
Windows-Scanner-App gescannt. Das zeigt, dass der Scanner unter Windows
grundsätzlich nutzbar ist, garantiert aber nicht automatisch, dass NAPS2
denselben Treiberpfad verwenden kann. Vor der endgültigen Festlegung
muss das konkrete Modell getestet werden.

### 3.4 Fotos aus dem Scan extrahieren

Nach erfolgreichem Scan wird der Scan automatisch an eine
Foto-Segmentierung übergeben.

Zu untersuchende Kandidaten: - **ScanSplitter**: auf
Mehrfach-Foto-Erkennung, automatisches Zuschneiden, Rotation,
CLI-/Batch-Fähigkeit und Lizenz prüfen. - **OxiCut**: als alternative
Lösung zur Trennung mehrerer Fotos auf einem Scan prüfen. - **OpenCV**:
nur für ergänzende eigene Verarbeitung oder falls die vorhandenen
Werkzeuge nicht genügen.

Vor der Integration sind Projektstatus, aktuelle Verfügbarkeit, Lizenz,
Installationsweg, CLI/API und tatsächliche Erkennungsqualität anhand
repräsentativer Testscans zu verifizieren. Keine Funktion als verfügbar
voraussetzen, nur weil sie in einem Konzept oder einer älteren
Dokumentation erwähnt wird.

Die Anwendung soll pro Scan eine beliebige Anzahl erkannter Fotos
erhalten. Ein Foto darf nicht verloren gehen, nur weil es nicht
automatisch erkannt wurde.

### 3.5 Sammlung abschließen

Beim Klick auf `Sammlung abschließen`:

1.  Prüfen, ob gerade noch ein Scan oder eine Verarbeitung läuft.
2.  Alle Scan-Dateien der Sammlung vollständig verarbeiten.
3.  Sicherstellen, dass alle extrahierten Bilder in die sammlungsweite
    Liste aufgenommen wurden.
4.  Datumsstempel-OCR ausführen bzw. abschließen.
5.  Dateinamen vergeben.
6.  Metadaten schreiben.
7.  Ergebnisse in einem Kontrollschritt anzeigen.
8.  Nach Bestätigung die Sammlung atomar bzw. möglichst sicher in das
    endgültige Zielverzeichnis übernehmen.
9.  Arbeitsstatus und Protokoll aktualisieren.

Die Anwendung sollte auch ermöglichen, eine Sammlung später wieder zu
öffnen und weitere Scans hinzuzufügen, solange sie noch nicht endgültig
abgeschlossen wurde.

------------------------------------------------------------------------

## 4. Dateinamen und Nummerierung

### 4.1 Grundprinzip

Jedes Foto erhält eine fortlaufende Nummer innerhalb der Sammlung. Ein
erkanntes Datum wird optional zusätzlich in den Dateinamen aufgenommen.

Vorgeschlagenes Namensschema:

``` text
<Sammlungsname>_<laufende-Nummer>[_<Datum>].jpg
```

Beispiele:

``` text
Urlaub_1994_001_1994-08-14.jpg
Urlaub_1994_002.jpg
Urlaub_1994_003_1994-08-15.jpg
Urlaub_1994_004.jpg
```

Alternativ kann das Datum vor der Nummer stehen, wenn später eine
chronologische Sortierung wichtiger ist:

``` text
1994-08-14_Urlaub_1994_001.jpg
```

**Empfehlung:** Sammlungsname + Nummer zuerst, Datum optional danach.
Dadurch bleibt die ursprüngliche Reihenfolge des Umschlags sichtbar und
die Dateien bleiben innerhalb der Sammlung stabil sortierbar. Das Datum
sollte außerdem in den Metadaten gespeichert werden.

### 4.2 Nummerierungsregeln

-   Nummerierung startet bei `001` (bei Bedarf automatisch mehr
    Stellen).
-   Nummerierung gilt für die gesamte Sammlung, nicht pro Scan.
-   Standardmäßig Reihenfolge nach Scan-Reihenfolge und innerhalb eines
    Scans nach räumlicher Lesereihenfolge (z. B. oben links nach unten
    rechts), soweit die Segmentierungssoftware dies zuverlässig liefert.
-   Wenn die Erkennungssoftware eine andere Reihenfolge liefert, muss
    die Anwendung eine deterministische Sortierung sicherstellen.
-   Bei erneuter Verarbeitung dürfen bereits zugeordnete Nummern nicht
    unkontrolliert wechseln. Für einen ersten Prototyp kann die finale
    Nummerierung erst beim Abschluss erfolgen; später sollte eine
    stabile Zuordnung über Bild-/Segment-IDs möglich sein.

### 4.3 Datum im Dateinamen

Datum ist optional. Nur ein ausreichend plausibles, erkanntes Datum wird
angehängt.

Beispiele: - Erkannt: `1994-08-14` → Datum anhängen. - Nicht erkannt:
kein Datum anhängen. - Mehrdeutig oder unsicher: zunächst nicht
automatisch in den Dateinamen übernehmen; zur Prüfung markieren.

Keine erfundenen oder aus dem Scan-Zeitpunkt abgeleiteten Aufnahmedaten
verwenden.

------------------------------------------------------------------------

## 5. Datumsstempel erkennen (OCR)

### 5.1 Erwartung

Viele entwickelte Papierfotos haben einen eingeblendeten Datumsstempel,
häufig am unteren oder rechten Bildrand. Dieser soll nach dem
automatischen Zuschnitt pro Foto erkannt werden.

Beispiele möglicher Schreibweisen:

``` text
14.08.94
14 08 '94
08/14/1994
1994-08-14
```

Die tatsächlichen Formate hängen von Kamera, Fotolabor und Region ab.

### 5.2 Vorgeschlagene technische Umsetzung

-   OCR mit Tesseract als lokalem Werkzeug evaluieren.
-   Bildbereiche am unteren/rechten Rand priorisieren, aber nicht
    ausschließlich dort suchen.
-   Mehrere Vorverarbeitungen testen: Skalierung, Kontrast, Graustufen,
    Schwellenwertbildung und ggf. invertierte Darstellung.
-   OCR-Ergebnis mit regulären Ausdrücken bzw. einem Datumsparser auf
    gültige Datumswerte prüfen.
-   Zweistellige Jahreszahlen anhand eines konfigurierbaren plausiblen
    Zeitfensters interpretieren. Nicht pauschal jedes `94` ohne Kontext
    als 1994 annehmen.
-   Optional das beim Start angegebene geschätzte Jahr als
    Plausibilitätsinformation verwenden, aber nicht als Beweis.
-   OCR-Konfidenz, erkannter Text und normalisiertes Datum intern
    speichern.

### 5.3 Umgang mit Unsicherheit

Es darf keine falsche Datumsinformation unbemerkt in den Dateinamen
gelangen.

Vorgeschlagene Zustände: - `high`: gültiges Datum mit hoher
OCR-Sicherheit und plausibler Interpretation; kann automatisch
übernommen werden. - `medium`: plausibles Datum, aber Unsicherheit; in
der Prüfübersicht anzeigen. - `low/none`: nicht erkannt oder ungültig;
kein Datum in den Dateinamen schreiben.

Die Schwellenwerte müssen mit echten Fotos getestet und konfigurierbar
sein. OCR-Konfidenz allein reicht nicht: Ein syntaktisch korrektes, aber
falsches Datum muss durch Plausibilitätsregeln abgefangen werden.

### 5.4 Vorderseite und Rückseite unterscheiden

Ein auf der Vorderseite eingeblendeter Datumsstempel kann ein
Aufnahme-/Kameradatum sein. Ein Stempel oder Aufdruck auf der Rückseite
kann dagegen ein Entwicklungs-, Bestell- oder Labor-Datum sein.

Für den ersten Prototyp sollte nur die Vorderseite ausgewertet werden.
Rückseitenscans können später als separate Funktion ergänzt werden. Ein
rückseitiges Datum darf nicht automatisch als Aufnahmedatum
interpretiert werden.

### 5.5 Metadaten

Das erkannte Datum sollte -- soweit technisch sinnvoll -- auch in
EXIF/IPTC/XMP gespeichert werden, beispielsweise als `DateTimeOriginal`.
Dabei muss nachvollziehbar bleiben, dass es sich um ein OCR-erkanntes
Datum handelt. Wenn das Metadatenformat keine passende
Herkunftsinformation bietet, sollte die Herkunft in einer begleitenden
JSON-Datei dokumentiert werden.

Das tatsächliche Scan-Datum ist nicht das Aufnahmedatum und darf nicht
als solches eingetragen werden.

------------------------------------------------------------------------

## 6. Bildausrichtung und Zuschnitt

### 6.1 Automatischer Zuschnitt

Die Segmentierung soll jedes Foto anhand seiner sichtbaren Außenkanten
erkennen und möglichst eng zuschneiden.

Typische Herausforderungen: - Fotos mit weißem Rand auf weißem
Scannerhintergrund. - Glänzende Oberflächen und Reflexionen. - Schatten
oder ungleichmäßige Beleuchtung. - Fotos mit abgerundeten Ecken. - Sehr
eng nebeneinander liegende Fotos. - Überlappende Fotos (sollten
vermieden werden). - Unterschiedliche Formate und Seitenverhältnisse.

**Praktische Scanregel:** Fotos mit etwas Abstand zueinander auflegen,
nicht überlappen lassen und möglichst einen kontrastreichen, sauberen
Scannerhintergrund verwenden. Ob eine dunkle Abdeckung oder ein heller
Hintergrund besser ist, sollte mit dem konkreten Scanner und typischen
Fotos getestet werden.

### 6.2 Orientierung

Es sind zwei Fälle zu unterscheiden:

1.  **Geometrische Ausrichtung:** Schräg liegende Fotos werden anhand
    ihrer Kanten begradigt. Das sollte automatisiert möglich sein.
2.  **Inhaltliche Hoch-/Querformat-Orientierung:** Die Software muss
    erkennen, welche Seite oben ist. Das ist schwieriger. Ein Rechteck
    allein verrät nicht zuverlässig, ob ein Foto um 180° gedreht ist.

Für den ersten Prototyp: - Geometrische Schräglagenkorrektur automatisch
durchführen. - 90°-Drehungen möglichst anhand der Segmentierungssoftware
bzw. Bildanalyse erkennen. - 180°-Drehungen nicht als zuverlässig gelöst
betrachten. - Bei Unsicherheit eine einfache manuelle Drehfunktion in
der Prüfübersicht anbieten.

Der Nutzer kann Fotos beim Auflegen möglichst einheitlich ausrichten.
Eine feste Auflegeregel kann die Automatisierung verbessern, ersetzt
aber keine Prüfung.

### 6.3 Qualitätskontrolle

Mindestens folgende Probleme müssen sichtbar werden: - Kein Foto
erkannt. - Verdächtig kleines oder großes Segment. - Ungewöhnliches
Seitenverhältnis. - Foto liegt am Scanrand und könnte abgeschnitten
sein. - Zwei Fotos wurden als ein Segment erkannt. - Ein Foto wurde in
mehrere Segmente zerlegt. - Rotation/Ausrichtung unsicher.

Die Software soll problematische Bilder markieren und nicht einfach
stillschweigend exportieren.

------------------------------------------------------------------------

## 7. Scan-Einstellungen

Startwerte für normale Papierabzüge:

-   Auflösung: **600 DPI** als Standard.
-   Farbe: 24-Bit-Farbe bzw. RGB.
-   Ausgabeformat des Rohscans: verlustfrei, wenn vom Scanprogramm
    praktikabel (z. B. PNG/TIFF); alternativ hochwertige JPEG-Scans,
    falls dies die Integration deutlich vereinfacht.
-   Finales Einzelfotoformat: **JPEG, Qualität etwa 95 %**.
-   Automatische Bildverbesserung des Scannertreibers zunächst
    deaktivieren, damit keine unerwünschten Farb-/Kontraständerungen
    oder doppelten Korrekturen entstehen.
-   Scanfläche möglichst passend zum Scanner (z. B. A4), aber keine
    unnötigen Nachbearbeitungen.

Die genauen Einstellungen sind anhand des Scanners zu testen. 600 DPI
ist ein sinnvoller Ausgangspunkt, aber kein universelles Optimum. Für
kleine oder besonders wertvolle Fotos kann ein separates höher
auflösendes Profil vorgesehen werden.

### TIFF oder JPEG?

Für den Alltag und eine große Familienfotosammlung ist hochwertiges JPEG
in vielen Fällen ausreichend. TIFF ist als verlustfreies Archivmaster
sinnvoll, benötigt aber deutlich mehr Speicher.

Vorschlag: - Final exportierte Einzelbilder als JPEG. - Originale
vollständige Scans während des Arbeitsprozesses behalten. - Optional
später eine Einstellung `Rohscans langfristig archivieren` anbieten. -
Keine Pflicht, für jedes normale Foto zusätzlich eine TIFF-Datei zu
speichern.

------------------------------------------------------------------------

## 8. Architektur und Technologie

### 8.1 Vorgeschlagener Stack

  ----------------------------------------------------------------------------
  Bereich                 Vorschlag               Aufgabe
  ----------------------- ----------------------- ----------------------------
  Programmiersprache      Python 3                Orchestrierung und
                                                  Geschäftslogik

  GUI                     PySide6                 Windows-Desktop-Oberfläche

  Scanner                 NAPS2 CLI (zu           Scanner ansteuern
                          verifizieren)           

  Foto-Segmentierung      ScanSplitter oder       Fotos erkennen und
                          OxiCut (zu evaluieren)  separieren

  Bildverarbeitung        OpenCV                  Ergänzende Analyse,
                                                  Rotation, Qualitätschecks

  OCR                     Tesseract               Datumsstempel lesen

  Bilddateien             Pillow                  JPEG-Export und Metadaten

  Sitzungsdaten           JSON oder SQLite        Sammlungs-/Scanstatus

  Zielablage              Lokaler Pfad /          Fertige Sammlungen speichern
                          NAS-SMB-Pfad            
  ----------------------------------------------------------------------------

Die Anwendung soll externe Programme als klar gekapselte Komponenten
aufrufen. Keine Shell-Kommandos mit ungeprüften Nutzereingaben
zusammensetzen. Subprocess-Aufrufe mit Argumentlisten verwenden,
Ausgaben und Exit-Codes prüfen, Timeouts und Abbruch unterstützen.

### 8.2 Komponenten

Sinnvolle interne Module:

``` text
app/
  main.py
  ui/
    main_window.py
    collection_dialog.py
    review_widget.py
  core/
    collection_manager.py
    scan_manager.py
    processing_pipeline.py
    filename_builder.py
    metadata_writer.py
    session_store.py
  integrations/
    naps2_client.py
    scansplitter_client.py
    oxicut_client.py
    tesseract_client.py
  image/
    orientation.py
    quality_checks.py
    date_stamp.py
  config/
    settings.py
```

Nicht alle Module müssen sofort implementiert werden. Die Trennung soll
verhindern, dass Scannerlogik, UI und Bildverarbeitung in einer einzigen
großen Datei landen.

### 8.3 Datenmodell

Eine Sammlung enthält mehrere Scanvorgänge; jeder Scanvorgang enthält
mehrere extrahierte Fotos.

Vereinfachtes Beispiel:

``` json
{
  "collection_id": "uuid",
  "collection_name": "Urlaub 1994",
  "estimated_year": 1994,
  "status": "in_progress",
  "created_at": "ISO-8601 timestamp",
  "scans": [
    {
      "scan_id": "uuid",
      "scan_number": 1,
      "raw_scan_path": "scans/scan_001.tif",
      "status": "processed",
      "photos": [
        {
          "photo_id": "uuid",
          "segment_path": "extracted/scan_001/photo_001.jpg",
          "sequence_number": 1,
          "date_text_ocr": "14 08 '94",
          "date_normalized": "1994-08-14",
          "date_confidence": "high",
          "orientation_status": "corrected",
          "review_required": false
        }
      ]
    }
  ]
}
```

Das ist ein konzeptionelles Beispiel. Das endgültige Schema kann
angepasst werden. Wichtig sind stabile IDs und eine klare Trennung
zwischen Sammlung, Scan und extrahiertem Foto.

### 8.4 Sitzungs- und Fehlerbehandlung

-   Nach jedem Scan und jedem Verarbeitungsschritt den Status speichern.
-   Bei Programmstart unvollständige Sammlungen erkennen und
    Wiederaufnahme anbieten.
-   Rohscans erst löschen, wenn der Nutzer dies ausdrücklich aktiviert
    und die finale Ablage erfolgreich geprüft wurde.
-   Bei nicht erreichbarem NAS lokal weiterarbeiten und später erneut
    exportieren können.
-   Export möglichst in temporäres Zielverzeichnis schreiben und erst
    nach erfolgreicher Fertigstellung umbenennen/verschieben.
-   Doppelte Dateinamen verhindern.
-   Fehler mit verständlicher Meldung und Logdatei dokumentieren.

------------------------------------------------------------------------

## 9. Vorgeschlagene Benutzeroberfläche

Die Hauptansicht soll bewusst einfach bleiben.

### Zustand A: Keine aktive Sammlung

-   Button `Neue Sammlung`.
-   Anzeige des konfigurierten Scanners und Zielpfads.
-   Einstellungen/Scanprofil.

### Zustand B: Sammlung aktiv

Anzeigen: - Sammlungsname. - Optional geschätztes Aufnahmejahr. - Anzahl
bisheriger Scanvorgänge. - Anzahl erfolgreich erkannter Fotos. - Anzahl
Fotos mit Prüfbedarf. - Speicherort/Arbeitsstatus.

Aktionen: - **`Scan starten`** -- neuen Scanvorgang innerhalb derselben
Sammlung starten. - **`Letzten Scan erneut verarbeiten`** -- falls
Segmentierungseinstellungen geändert wurden. - **`Vorschau / Prüfen`**
-- bisher erkannte Fotos anzeigen. - **`Sammlung abschließen`** --
gesamte Sammlung finalisieren. - **`Sammlung pausieren`** -- Status
speichern und später fortsetzen.

### Zustand C: Prüfübersicht

-   Thumbnail-Grid aller Fotos.
-   Nummer bzw. vorläufige Reihenfolge.
-   Erkannter Datumsstempel und Konfidenz.
-   Warnhinweise bei unsicherer Erkennung.
-   Manuell drehen (90° links/rechts, ggf. 180°).
-   Zuschnitt bei Bedarf korrigieren.
-   Foto als fehlerhaft markieren oder Segment löschen.
-   Möglichkeit, ein fehlendes Foto manuell aus einem Rohscan
    auszuschneiden, falls die automatische Erkennung es übersehen hat.

### Zustand D: Abschluss

Zusammenfassung: - Anzahl Scanvorgänge. - Anzahl exportierter Fotos. -
Anzahl Fotos mit erkanntem Datum. - Anzahl Fotos ohne Datum. - Anzahl
ungeklärter Warnungen.

Vor dem endgültigen Export soll die Anwendung deutlich auf noch
ungeprüfte problematische Bilder hinweisen. Der Nutzer darf bewusst
trotzdem fortfahren können, sofern keine Datenverluste drohen.

------------------------------------------------------------------------

## 10. Ordnerstruktur auf dem NAS

Vorschlag:

``` text
NAS/
  Fotos/
    Analog/
      Urlaub_1994/
        Urlaub_1994_001_1994-08-14.jpg
        Urlaub_1994_002.jpg
        Urlaub_1994_003_1994-08-15.jpg
        collection.json
      Familie_Oma/
        Familie_Oma_001.jpg
        Familie_Oma_002.jpg
        collection.json
```

`collection.json` kann optionale Informationen enthalten: -
Ursprünglicher Sammlungsname. - Geschätztes Jahr. - Scan-Datum. - Anzahl
Fotos. - Zuordnung von OCR-Text und erkanntem Datum. - Quelle/Status des
Datums. - Scanparameter und Softwareversionen. - Hinweise zu manuellen
Korrekturen.

Der Nutzer soll den Ordnernamen frei vergeben können. Für Dateinamen
muss er in eine sichere Form umgewandelt werden. Originaleingabe kann in
der JSON-Datei erhalten bleiben.

------------------------------------------------------------------------

## 11. Scanner-Hardware und Kompatibilität

Der Scanner steht noch nicht fest. Ein vorhandener Scanner wurde bereits
erfolgreich über die Windows-Scanner-App verwendet. Das konkrete Modell
und die Treiberunterstützung müssen noch ermittelt werden.

Vor der Auswahl oder dem Kauf eines Scanners sind folgende Punkte
wichtig:

1.  Unterstützt NAPS2 das Gerät unter Windows über einen verfügbaren
    Treiber (z. B. WIA/TWAIN)?
2.  Kann der Scanner die gesamte Glasfläche zuverlässig mit 600 DPI in
    Farbe erfassen?
3.  Ist ein Flachbettscanner ausreichend schnell und zuverlässig?
4.  Kann eine dunkle Abdeckung verwendet werden, um weiße Fotokanten
    besser vom Hintergrund zu unterscheiden?
5.  Ist die Scanfläche groß genug, um mehrere Fotos gleichzeitig
    aufzulegen?
6.  Gibt es Treiberfunktionen, die automatisch drehen, zuschneiden oder
    Farben verändern und eventuell deaktiviert werden sollten?

Für diesen Workflow ist ein Flachbettscanner naheliegend, weil mehrere
Fotos gleichzeitig auf das Glas gelegt werden können. Ein automatischer
Fotoeinzug kann bei großen Mengen schneller sein, ist aber für alte,
empfindliche, gewellte oder beschädigte Fotos möglicherweise ungeeignet.

**Vor einer Hardwareentscheidung sollte ein kleiner Kompatibilitätstest
mit dem konkreten Gerät stattfinden.** Die erfolgreiche Nutzung der
Windows-Scanner-App ist ein gutes Zeichen, aber kein Beleg für die
Kompatibilität mit NAPS2.

------------------------------------------------------------------------

## 12. Praktische Scanregeln für gute Automatisierung

Die Software kann viel ausgleichen, aber ein reproduzierbarer Scanaufbau
verbessert die Erkennung erheblich.

-   Fotos flach auflegen.
-   Fotos nicht überlappen lassen.
-   Einen kleinen Abstand zwischen den Fotos lassen.
-   Möglichst einheitliche Ausrichtung verwenden.
-   Nicht zu dicht an den äußersten Scanrand legen.
-   Bei weißen Fotos/weißen Rändern einen kontrastreichen Hintergrund
    bzw. eine geeignete Scannerabdeckung testen.
-   Fotos möglichst nicht auf stark reflektierenden oder verschmutzten
    Flächen scannen.
-   Vor der Massenverarbeitung eine repräsentative Testgruppe mit
    unterschiedlichen Fotoformaten, Rändern und Zuständen verwenden.

Ein einheitliches Auflegen kann die Reihenfolge und Orientierung
vereinfachen. Es kann aber nicht garantieren, dass die Software eine
180°-Drehung inhaltlich korrekt erkennt.

------------------------------------------------------------------------

## 13. Entwicklungsplan / MVP

Die Entwicklung sollte inkrementell erfolgen. Zuerst muss der
Ende-zu-Ende-Kern funktionieren; OCR und Komfortfunktionen kommen
danach.

### Phase 0 -- Machbarkeit prüfen

-   [ ] Scanner-Modell und Windows-Treiber identifizieren.
-   [ ] NAPS2 installieren und einen Testscan per GUI durchführen.
-   [ ] NAPS2 CLI mit dem konkreten Gerät testen.
-   [ ] Mehrere Fotos auf einmal scannen.
-   [ ] ScanSplitter und OxiCut hinsichtlich aktueller Verfügbarkeit,
    Lizenz, CLI/API und Qualität vergleichen.
-   [ ] Repräsentative Testscans mit weißen, dunklen, glänzenden,
    kleinen und unterschiedlich ausgerichteten Fotos erstellen.
-   [ ] Erkennungsqualität und Geschwindigkeit vergleichen.

**Ergebnis:** Entscheidung über Scanner-Ansteuerung und
Segmentierungswerkzeug.

### Phase 1 -- Minimaler Ende-zu-Ende-Prototyp

-   [ ] Kleine PySide6-Anwendung.
-   [ ] Sammlung benennen.
-   [ ] Mehrere Scanvorgänge einer Sammlung zuordnen.
-   [ ] Scan per NAPS2 CLI starten.
-   [ ] ScanSplitter/OxiCut aufrufen.
-   [ ] Extrahierte Bilder in einer temporären Sammlung speichern.
-   [ ] Sammlung abschließen und Bilder als fortlaufend nummerierte JPGs
    exportieren.
-   [ ] Keine OCR, keine komplexe Bildbearbeitung, zunächst einfache
    Fehlerbehandlung.

**Abnahmekriterium:** Drei Scanvorgänge mit mehreren Fotos werden zu
einer Sammlung zusammengeführt und als einzelne, eindeutig nummerierte
JPGs exportiert.

### Phase 2 -- Vorschau und Korrekturen

-   [ ] Thumbnail-Übersicht.
-   [ ] Automatische Qualitätswarnungen.
-   [ ] Manuelle Rotation.
-   [ ] Zuschnitt korrigieren bzw. Segmentierung erneut ausführen.
-   [ ] Fehlende Fotos manuell aus dem Rohscan übernehmen.
-   [ ] Wiederaufnahme einer unterbrochenen Sammlung.

**Abnahmekriterium:** Typische Erkennungsfehler können ohne externe
Bildbearbeitungssoftware behoben werden.

### Phase 3 -- Datumsstempel-OCR

-   [ ] Tesseract integrieren.
-   [ ] Datumsregionen und Vorverarbeitung testen.
-   [ ] Mehrere Datumsformate erkennen.
-   [ ] Jahresinterpretation konfigurierbar machen.
-   [ ] OCR-Konfidenz und Plausibilitätsprüfung.
-   [ ] Datum optional an Dateinamen anhängen.
-   [ ] Datum in Metadaten und `collection.json` dokumentieren.
-   [ ] Unsichere Erkennungen in der Prüfübersicht anzeigen.

**Abnahmekriterium:** Ein erkanntes, plausibles Datum wird korrekt
normalisiert und optional in den Dateinamen übernommen. Unsichere Daten
werden nicht stillschweigend verwendet.

### Phase 4 -- NAS-Integration und Robustheit

-   [ ] Zielpfad konfigurierbar.
-   [ ] Lokale Zwischenablage bei NAS-Ausfall.
-   [ ] Sicherer Export ohne Überschreiben.
-   [ ] Protokollierung.
-   [ ] Wiederaufnahme nach Absturz.
-   [ ] Optional Rohscans langfristig archivieren.

### Phase 5 -- Komfort und optionale Erweiterungen

-   [ ] Mehrere Scanprofile.
-   [ ] Einstellbare JPEG-Qualität und DPI.
-   [ ] Optionales TIFF-Archivmaster.
-   [ ] Batch-Umbenennung bzw. nachträgliche Korrektur von
    Sammlungstiteln.
-   [ ] Optional Rückseiten separat scannen.
-   [ ] Optional Integration in digiKam bzw.
    Metadaten-/Schlagwortworkflow.

------------------------------------------------------------------------

## 14. Offene technische Fragen für den implementierenden Agenten

Diese Punkte sollen nicht geraten, sondern durch kleine Tests
beantwortet werden:

1.  Welches konkrete Scannermodell wird verwendet?
2.  Welche NAPS2-CLI-Parameter unterstützt die installierte Version?
3.  Ist ScanSplitter aktuell installierbar und über CLI/API zuverlässig
    steuerbar?
4.  Ist OxiCut eine bessere oder ergänzende Alternative?
5.  Welches Rohscanformat liefert die beste Kombination aus Qualität,
    Dateigröße und Verarbeitungskompatibilität?
6.  Wie gut funktioniert die Fotoerkennung bei weißen Abzügen und weißen
    Rändern?
7.  Kann die Segmentierungssoftware eine stabile Reihenfolge der
    erkannten Fotos liefern?
8.  Welche Orientierungsfehler kann sie automatisch erkennen und welche
    benötigen manuelle Korrektur?
9.  Welche Datumsstempel-Formate kommen in den tatsächlichen Fotos vor?
10. Wie zuverlässig ist Tesseract bei diesen Stempeln und welche
    Vorverarbeitung hilft?
11. Welche Metadatenbibliothek eignet sich für das Schreiben von
    `DateTimeOriginal`, ohne andere Metadaten unbeabsichtigt zu
    zerstören?

------------------------------------------------------------------------

## 15. Leitlinien für den Coding-Agenten

-   Nicht sofort eine große Anwendung bauen. Zuerst einen kleinen
    Ende-zu-Ende-Prototyp erstellen.
-   Scanner- und Segmentierungswerkzeuge anhand aktueller Dokumentation
    und realer Testscans verifizieren.
-   Externe Programme über klar definierte Adapter kapseln.
-   Mehrere Scanvorgänge pro Sammlung von Anfang an unterstützen. Das
    ist eine Kernanforderung, kein späteres Feature.
-   Rohscans aufbewahren, bis die endgültigen Bilder erfolgreich
    exportiert und geprüft wurden.
-   Keine stillschweigende Datenlöschung oder Überschreibung.
-   Unsichere OCR- oder Orientierungsergebnisse markieren, nicht als
    sichere Fakten behandeln.
-   Dateinummerierung sammlungsweit und deterministisch implementieren.
-   Alle Bildverarbeitungsoperationen nachvollziehbar protokollieren.
-   Benutzeroberfläche einfach halten: Der Nutzer soll primär scannen
    und die Sammlung abschließen.
-   Alle Fotos lokal verarbeiten; keine Cloud-Abhängigkeit einführen.
-   Das Projekt so strukturieren, dass Segmentierungssoftware später
    ausgetauscht werden kann.

## 16. Kurzfassung des gewünschten Endprodukts

Eine kleine Windows-Anwendung mit einer sehr einfachen Bedienlogik:

1.  **Sammlung beginnen:** Nutzer gibt einen Namen ein, optional ein
    geschätztes Jahr.
2.  **Scan starten:** Mehrere Fotos gleichzeitig scannen.
3.  **Weitere Scans:** Beliebig oft wiederholen; alle Scans bleiben Teil
    derselben Sammlung.
4.  **Automatische Verarbeitung:** Einzelbilder erkennen, zuschneiden,
    ausrichten und Datumsstempel auslesen.
5.  **Prüfen:** Nur unsichere oder fehlerhafte Ergebnisse müssen manuell
    korrigiert werden.
6.  **Sammlung abschließen:** Einzelne JPG-Dateien mit fortlaufender
    Nummer und optionalem Datum im Dateinamen erzeugen und in den
    passenden NAS-Ordner exportieren.
7.  **Nächste Sammlung:** Von vorne beginnen.

**Das wichtigste Designprinzip:** Die Anwendung ist ein Orchestrator für
einen wiederholbaren Batch-Workflow. Sie soll Scanner und spezialisierte
Bildverarbeitung nutzen, statt diese komplexen Funktionen vollständig
selbst nachzubauen.
