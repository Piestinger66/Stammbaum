# Stammbaum – Design-Dokument

Stand: 2026-11-09 · Status: freigegeben (Planungssession 1)

Dieses Dokument hält die grundlegenden Entscheidungen fest – jeweils mit Begründung, damit sie
später nachvollziehbar bleiben. Die Feature-Liste mit Fortschritt steht in [ROADMAP.md](../ROADMAP.md),
die ursprünglichen Ideen in [Stammbaum_Ideen.md](../Stammbaum_Ideen.md).

---

## 1. Ziel und Rahmenbedingungen

Eine lokal laufende App zum Erfassen, Verwalten und Darstellen eines Familienstammbaums.

| Rahmenbedingung | Entscheidung | Begründung |
|---|---|---|
| Nutzer | Einzelnutzer, kein Login | Nur der Eigentümer arbeitet mit der App. Benutzerverwaltung wäre reiner Overhead. |
| Netzwerk | Server bindet nur an `127.0.0.1` | Von anderen Geräten im Netz nicht erreichbar – Security by design ohne Zusatzaufwand. |
| Datenmenge | bis ca. 200 Personen | Erlaubt einfache SVG-Darstellung ohne Performance-Tricks. |
| Bestandsdaten | keine (nur Notizen) | Eingabekomfort hat Vorrang vor Import. GEDCOM-Import erst in Phase 4. |
| Lizenz | MIT | „Feel free to use it“ – auch für Forks, z. B. eine spätere VPS-Variante. |
| Veröffentlichung | später evtl. öffentlich auf GitHub | Im Repo nur fiktive Testdaten, niemals Echtdaten. |

**Bekannte Grenze:** Da es keine Authentifizierung gibt, darf die App in dieser Form nicht auf
einem öffentlich erreichbaren Server betrieben werden. Wer eine VPS-Variante baut, muss Auth ergänzen
(wird in der README dokumentiert).

---

## 2. Datenstandard: GEDCOM

GEDCOM ist der De-facto-Standard für genealogische Daten (Ancestry, MyHeritage, FamilySearch,
Gramps, Ahnenblatt …). Verbreitet ist **5.5.1**, aktuell ist **7.0** (FamilySearch, 2021).

- Das interne Datenmodell orientiert sich an GEDCOM (Person + Familie), damit Import/Export
  später ohne Umbau möglich sind.
- **Export im MVP** (Datensicherung, kein Lock-in): GEDCOM 5.5.1, weil am breitesten unterstützt.
  7.0 folgt später.
- **Import** erst in Phase 4.

---

## 3. Architektur

**Entscheidung:** Python-Backend (FastAPI + SQLite) und Web-Frontend (Svelte + SVG).
Entwicklung und Nutzung zunächst im Browser; ein natives Programmfenster per **pywebview**
folgt als Roadmap-Punkt (Phase 2 zum Ausprobieren, Phase 4 im Installer).

### Geprüfte Alternativen

| Option | Bewertung |
|---|---|
| **A – FastAPI + Svelte im Browser** | gewählt als Basis |
| B – reines Python (NiceGUI/Reflex) | verworfen: interaktive Zeichenfläche (Verschieben, Einklappen, eigene Layouts) passt schlecht zu diesen Frameworks |
| C – Electron / Tauri | verworfen: Backend wäre JavaScript bzw. Rust statt Python; Electron zudem ~150 MB |
| **D – A + pywebview-Fenster** | Ziel für die Auslieferung; unterscheidet sich von A nur durch ein kleines Startprogramm |

### Spielregeln, damit A ↔ D jederzeit billig umschaltbar bleibt

1. **Frontend spricht ausschließlich per HTTP-API** mit dem Backend – keine pywebview-`js_api`-Brücke.
2. **Datei-Operationen** (Bild-Upload, Export speichern, Datenbank öffnen) laufen über eine
   kleine Abstraktionsschicht im Frontend: im Browser Upload/Download, in pywebview später
   native Dialoge.

### Programmfenster (Option D, Plan 4, 2026-11-11)

Start: `uv run --extra fenster stammbaum-fenster` (`backend/stammbaum/window.py`). pywebview ist eine
*optionale* Abhängigkeit (Extra `fenster`); unter Windows nutzt es das vorinstallierte Edge WebView2.

- Der Server läuft unverändert auf 127.0.0.1, nur auf einem **freien Port** und in einem
  Hintergrund-Thread; das Fenster öffnet erst, wenn er Anfragen annimmt. Fenster schließen beendet
  den Server. Host- und Origin-Schutz gelten unverändert.
- **Speichern:** Downloads per `<a download>` taugen im Fenster nicht. `create_app(save_dialog=…)`
  bekommt im Fenster einen nativen „Speichern unter“-Dialog; `GET /api/capabilities` meldet das dem
  Frontend, das dann `POST /api/files/save {kind}` statt des Downloads nutzt (Spielregel 1 bleibt:
  nur HTTP). Der Zielpfad kommt **ausschließlich aus dem Dialog**, nie aus der Anfrage (zusätzliche
  Felder → 422); ohne Dialog gibt es den Endpunkt nicht (404).
- **Spike-Ergebnis:** pywebview öffnet den WinForms-Dialog im aufrufenden Thread. Die Worker-Threads
  des Servers laufen im MTA-Modus – dort scheitert der Dialog, und pywebview meldet das still als
  „abgebrochen“. Deshalb öffnet `window.py` den Dialog in einem eigenen .NET-Thread im STA-Modus
  (nur öffentliche pywebview-API, keine Interna). Am echten Fenster vom Nutzer bestätigt.

### Projektstruktur

```
Stammbaum/
├── backend/stammbaum/
│   ├── domain/      # reine Python-Logik: unscharfe Daten, Plausibilitätsregeln
│   ├── db/          # SQLAlchemy-Modelle + Alembic-Migrationen
│   ├── services/    # Baum zusammenstellen, GEDCOM-Export
│   └── api/         # FastAPI-Router: /persons, /families, /tree, /export
├── frontend/src/
│   ├── lib/api/     # einziger Ort, der mit dem Backend spricht
│   ├── lib/tree/    # Layout-Berechnung + SVG-Rendering
│   └── components/  # Personenformular, Seitenleiste, Toolbar
├── seed/testfamilie.json
└── docs/
```

Tests liegen jeweils beim Teilsystem: `backend/tests/` (pytest) und im Frontend (Vitest).
Umsetzungspläne: `docs/plans/`.

`domain/` hängt weder von Datenbank noch Web ab und ist dadurch isoliert testbar.

### Datenfluss

1. Frontend lädt `GET /api/tree` – alle Personen und Familien in einem Aufruf.
2. **Layout wird im Frontend berechnet** (Ein-/Ausklappen und späteres freies Verschieben ohne Server-Umweg).
3. Änderungen als einzelne API-Aufrufe (`POST /persons`, `PUT /families/{id}`, …).

---

### Sprache

- **Oberfläche komplett deutsch:** Beschriftungen, Auswahlwerte (z. B. „Ehe“ statt `marriage`),
  Fehlermeldungen und Warnungen.
- **Code und API englisch:** Feldnamen, Bezeichner, Fehlercodes (Konvention, GEDCOM-nah).
- Alle Oberflächentexte liegen zentral in einer Datei im Frontend (`labels.de.ts`) – eine spätere
  Übersetzung braucht dann keinen Eingriff in die Komponenten.

---

## 4. Datenmodell

### Person
- Vorname(n), Nachname, **Geburtsname**, Titel
- Geschlecht: männlich / weiblich / divers / unbekannt (GEDCOM M/F/X/U)
- Geburt: unscharfes Datum + Ort · Tod: unscharfes Datum + Ort
- Beruf, Anmerkungen (Freitext)
- Foto: Datei im Datenordner, in der DB nur der Dateiname (Details: Abschnitt 6, „Fotos“)

### Familie (Verbindung zwischen Personen, wie GEDCOM `FAM`)
- Partner 1, Partner 2 – **beide optional** (z. B. „Vater unbekannt“)
- Art: Ehe / Partnerschaft / unbekannt
- Heirat: unscharfes Datum + Ort · Ende (z. B. Scheidung): unscharfes Datum
- Kinder, jeweils mit Beziehungsart: leiblich / adoptiert / Pflegekind (MVP-Default: leiblich)

**Warum Familie statt direkter Links an der Person:** Zweitehen, Halbgeschwister und Kinder aus
früheren Beziehungen lassen sich nur so sauber abbilden – und es entspricht GEDCOM.

### Unscharfes Datum (eigener Datentyp)
- Qualifier: exakt / um / vor / nach / zwischen
- Datum 1 und Datum 2 als Teildatum (nur Jahr · Jahr+Monat · vollständig)
- Daraus berechneter **Sortierschlüssel**, damit z. B. „um 1890“ korrekt einsortiert wird

### Bewusst nicht im MVP
- Orte als eigene Entität (Koordinaten, Kirchengemeinde) – im MVP Freitext, Migration später
- Quellenverwaltung – Phase 5
- Ansichten mit gespeicherten Positionen – Phase 3; Trennung „Personendaten ↔ Darstellung“ ist aber eingeplant

---

## 5. Validierung

Genealogische Daten sind lückenhaft und manchmal widersprüchlich. Daher:

- **Harte Fehler nur bei echten Unmöglichkeiten:** Person ist ihr eigener Vorfahre (Zyklus),
  Kind doppelt in derselben Familie.
- **Warnungen bei Unplausiblem:** Tod vor Geburt, Mutter bei Geburt jünger als ~12 Jahre usw.
  Ein fehlerhafter Kirchenbucheintrag soll sich zunächst so erfassen lassen, wie er dasteht.

---

## 6. Darstellung

- SVG-Rendering im Frontend (ausreichend für ~200 Personen; erleichtert späteren Bildexport).
- **Layout und Darstellung sind getrennt:** Die Zeichenfläche erhält nur ein `Layout` (Positionen
  von Karten und Familien-Knotenpunkten) und weiß nicht, wie es berechnet wurde. Damit sind
  Layout-Algorithmen austauschbar – für den Spike ebenso wie für spätere Darstellungsarten.
- **Layout: ELK.js** (Entscheidung nach Spike, 2026-11-09). Verglichen an der Testfamilie mit einem
  eigenen Generationen-Layout; `family-chart` vorab ausgeschieden (bringt eigene Darstellung mit,
  passt nicht zur Trennung Layout/Darstellung).
  - ELK: Familien als Blöcke, Kinder mittig unter den Eltern, kaum überlappende Linien, alle
    Ehepaare nebeneinander. Personen und Familien-Knotenpunkte sind Knoten eines geschichteten Graphen.
  - Eigenes Layout: stabil, aber linksbündig und mit überlappenden Linien – hätte viel Nacharbeit gebraucht.
  - **Bekannte Schwäche:** ELK ordnet bei jeder Änderung neu an (gemessen: 18 von 20 Karten
    verschieben sich, wenn ein Kind hinzukommt). Die Option `considerModelOrder` hilft nachweislich
    nicht. Abhilfe: gespeicherte Positionen in Phase 3.
  - **Kosten:** ~1,5 MB (gzip ~450 kB), wird erst bei Bedarf geladen. Lizenz EPL-2.0 (schwaches
    Copyleft): als unveränderte Bibliothek mit MIT vereinbar; Hinweis in der README.

### Fotos (Plan 3, 2026-11-10)

- **Ablage als Dateien** in `data/photos/` statt als BLOB in SQLite (Entscheidung des Nutzers):
  Originale bleiben in voller Auflösung, die DB bleibt schlank, GEDCOM kann auf die Datei
  verweisen (`1 OBJE / 2 FILE photos/…`). Dafür ist die **Sicherung jetzt ein ZIP** (DB + Fotos).
- Je Foto zwei Dateien: Original und quadratisches Vorschaubild (160 px, JPEG) für die Karte.
  Ein zufälliger Token im Dateinamen wechselt bei jedem Upload → kein veraltetes Bild im Cache.
- **Sicherheit:** Format am Inhalt erkannt (Pillow; JPEG/PNG/WebP), höchstens 20 MB und
  50 Megapixel (Schutz vor Dekompressionsbomben), Größe schon beim Lesen des Request-Bodys
  begrenzt. Metadaten (EXIF inkl. GPS, XMP) werden entfernt – dafür wird neu kodiert (JPEG/WebP
  Qualität 95, PNG verlustfrei); die EXIF-Ausrichtung wird vorher angewendet. Dateipfade werden
  nur aus einem festen Namensmuster gebildet, nie aus Nutzereingaben.
- Upload als roher Request-Body (`PUT …/photo`) statt Formular → kein `python-multipart` nötig.
- Karten sind dafür 250 statt 180 px breit; ohne Foto zeigen sie die Initialen.
- **Bildausschnitt fürs Vorschaubild** (Nachtrag 2026-11-10, nach Test mit echten Porträts: bei
  Querformat war das Gesicht im 56-px-Kreis kaum zu erkennen): quadratisch, in Pixeln des
  Originals in der DB gespeichert (`photo_crop_left/top/size`), im Formular per Rahmen wählbar
  (Maus, Pfeiltasten, Mausrad, Regler; Vorschau rund und groß). Das Original bleibt unverändert.
  Startausschnitt beim Upload: 2/3 der kürzeren Seite, mittig, oben mit 10 % Abstand – bei
  Porträts liegt das Gesicht eher oben als in der Bildmitte. Jede Änderung vergibt einen neuen
  Token (Cache). Automatische Gesichtserkennung bewusst nicht: großes Paket (OpenCV), bei alten
  Fotos unzuverlässig.

### Zweige ein- und ausblenden (Plan 3)

Je Karte ein Schalter für Vorfahren (oben) und Nachkommen (unten), rechts statt mittig, weil
mittig die Linien ansetzen. Weil der Stammbaum ein Graph ist, gilt eine graphbasierte Regel
(`frontend/src/lib/tree/collapse.ts`):

1. Einklappen schneidet Kanten: Nachkommen = Familie→Kind-Kanten der eigenen Familien,
   Vorfahren = Kanten zu den Herkunftsfamilien. Jede Schnittkante zeigt zur abgeschnittenen Seite.
2. Sichtbar sind die Teile des Graphen, in die keine Schnittkante hineinzeigt. Dadurch
   verschwinden auch Eingeheiratete samt ihren Eltern und verschachtelt eingeklappte Zweige.
3. Widerspruch (z. B. Opa-Nachkommen und Vater-Vorfahren): die zuletzt geklappte Person gewinnt.
4. Gibt es einen zweiten Weg (Heirat unter Verwandten), verbirgt der Schnitt nichts („+0“).

Das Ergebnis ist ein gefilterter `Tree` – Layout und Zeichnung bleiben unverändert. Der Zustand
liegt im `localStorage` des Browsers (Phase 3 überführt ihn in gespeicherte Ansichten). Bekannt:
ELK ordnet nach jedem Klappen neu an.

### Suche (Plan 3)

Im Browser über Vor-, Nach- und Geburtsname sowie Titel; Groß-/Kleinschreibung, Akzente und
Umlaute egal (ä → a, ß → ss). „Mueller“ findet „Müller“ bewusst nicht (zu viele Fehltreffer).
Ein Treffer klappt verdeckende Zweige auf (nur die nötigen), wählt die Person aus und zentriert sie.
`Strg+F` öffnet die App-Suche statt der Browsersuche.

### Darstellungen und Farben (Plan 4, 2026-11-11)

- **Darstellung = Form, Farben = Feinschliff** (Entscheidung des Nutzers): Jede Darstellung legt
  Layout-Richtung, Ebenenabstand, Linien- und Kartenform fest und bringt Standardfarben mit. Die
  8 Farbfelder (Hintergrund, Karte, Karte männlich/weiblich, Kartenrahmen, Linien, Markierung,
  Schrift) sind je Darstellung anpassbar; gespeichert werden **nur Abweichungen** vom Standard.
  Die Farben wirken als CSS-Variablen auf der ganzen Seite (`frontend/src/lib/theme/styles.ts`).
- **Speicherung im Backend** statt `localStorage`: Tabelle `setting` (Schlüssel → JSON),
  `GET/PUT /api/settings/appearance`. So stecken die Einstellungen im Sicherungs-ZIP und gelten im
  Browser wie im Programmfenster (eigener Browser-Speicher). Phase 3 kann die Tabelle mitnutzen.
  Ein Test hält Darstellungen und Farbfelder in Frontend und Backend gleich.
- **Klassisch:** wie bisher. **Baum mit Ästen:** ELK-Richtung `UP` (älteste Generation unten),
  80 statt 40 px Ebenenabstand, geschwungene Astlinien (Bezier), deren Breite mit der Generation
  abnimmt (10 → 2 px), Blattkarten, Herbstgelb/Grün statt zweier Grüntöne für weiblich/männlich,
  Klapp-Schalter gespiegelt (Vorfahren unten). Kein gezeichneter Stamm, keine Krone.
- **Verspielt** ist zurückgestellt, bis Klassisch und Äste im Gebrauch sind.
- Die Farbe von Toolbar und Panels ist bewusst nicht einstellbar.

---

## 7. Testdaten

`seed/testfamilie.json` – eine **fiktive** Familie, 20 Personen über 4 Generationen, gezielt mit
Sonderfällen:

- zweite Ehe mit Halbgeschwistern
- unverheiratetes Paar mit Kind
- Person mit unbekanntem Elternteil
- unscharfe Daten („um 1890“, „vor 1920“, nur Jahr) und fehlende Daten
- lebende und verstorbene Personen
- abweichender Geburtsname, Titel, verschiedene Berufe

Ein Seed-Skript lädt die Datei in eine frische Datenbank.

---

## 8. Tests und Werkzeuge

| Bereich | Werkzeug | Schwerpunkt |
|---|---|---|
| Backend | pytest | `domain/` (unscharfe Daten, Regeln) und GEDCOM-Export gründlich; API gegen Test-DB |
| Frontend | Vitest | Layout (gegen die Testfamilie), Linien, Zoom, Schnellaktionen, Formatierung |
| Python-Pakete | uv | schnell, Lockfile |
| Frontend-Build | Vite + Node | nur zur Entwicklung; ausgeliefert werden statische Dateien |

---

## 9. Ahnenforschung mit Claude – Einschätzung

Nur eingeschränkt möglich: Websuche und öffentliche Seiten ja; Kirchenbuch-Portale (Matricula,
Archion) bieten überwiegend nicht durchsuchbare Scans (oft Kurrentschrift), FamilySearch erfordert
Registrierung/Login. Daher kein Kernfeature – allenfalls später „Rechercheaufgaben je Person“ (Phase 5).
