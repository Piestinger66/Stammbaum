# Ahnengrün – Design-Dokument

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
| Lokaler Zugriff | Sitzungsgeheimnis je Programmstart, eingetauscht gegen eine eigene Sitzungs-ID im Cookie + Pflicht-Header `X-Stammbaum` für Änderungen | Ohne Benutzer-Login: Andere lokale Prozesse und Windows-Konten bekommen ohne das Geheimnis nur 401; fremde Webseiten (auch andere localhost-Ports) scheitern an Origin-Prüfung und Header. Details: [Plan 15](plans/2026-11-17-plan15-sitzungsgeheimnis.md), `backend/stammbaum/security.py` (Security-Befunde F1, F2, F7). |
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
- **Export 7.0 und mit Fotos (Plan 16, 2026-11-18):** Wahl 5.5.1/7.0 und „Fotos mitgeben“ →
  `.ged`, `.zip` (5.5.1 + `photos/`) oder `.gdz` (GEDZIP, `gedcom.ged` + `photos/`). Ein Exporter
  mit Versions-Angabe (`services/gedcom_export.py`), Verpacken in `services/gedcom_package.py`.
  7.0: `SEX X`, Fotos als OBJE-Datensätze mit Medientyp und offiziellem `CROP`, kein `CONC`,
  `@` nur am Wertanfang verdoppelt. Ohne Fotos keine Foto-Verweise; Fotos anonymisierter Lebender
  nie im Archiv; nur gültige Fotonamen aus dem Fotoordner. Standard im Panel bleibt 5.5.1 ohne
  Fotos. Details: [Plan 16](plans/2026-11-18-plan16-gedcom7-export.md).
- **Import (Plan 12, 2026-11-14):** GEDCOM 5.5/5.5.1 wird immer zu einem **neuen** Stammbaum
  (Zusammenführen mit einem bestehenden = Dubletten-Thema, später). Details und alle Abweichungen:
  [Plan 12](plans/2026-11-14-plan12-gedcom-import.md). Die Entscheidungen:
  - **Drei Schichten, je für sich testbar:** `services/gedcom_read.py` (Bytes → Zeichensatz →
    Knotenbaum, weiß nichts von Personen), `services/gedcom_import.py` (Knoten → Personen,
    Familien, Bericht), `TreeManager.create_from_gedcom` + `POST /api/trees/from-gedcom` (Bau in
    einem Arbeitsordner, bei Fehlern bleibt kein Baumordner zurück). Daten lesen und schreiben
    beide in `services/gedcom_dates.py`, damit die Rundreise stimmt. Keine fremde
    GEDCOM-Bibliothek: die Python-Pakete waren unvollständig oder veraltet, ANSEL fehlte.
  - **Nichts geht still verloren:** Was kein Feld hat (Taufe, Wohnort, Quellen zu Ereignissen
    ohne eigenes Feld, weitere Namen,
    unlesbare Daten, Bezugspersonen …), wird eine Zeile in den Anmerkungen („Taufe: 12.03.1890 in
    Augsburg“). Familien haben keine Anmerkungen – deren Angaben stehen bei beiden Partnern. Nur
    Technisches (CHAN, RIN, _UID …) wird übergangen. Der **Importbericht** zählt die Zeilen je
    Art, zählt die übernommenen Fotos und nennt unlesbare Daten, Fotos, die nicht gingen (mit
    Grund), und Fehler der Datei.
  - **Großzügig lesen:** Zeichensätze UTF-8, UTF-16, ANSEL (eigene Tabelle), Windows-1252,
    IBM-850, Mac Roman; alle Zeilenenden inkl. nur CR; Zeilen ohne GEDCOM-Aufbau werden an den
    Wert davor angehängt; HTML-Notizen werden Text; Verweise ins Leere und Zyklen werden
    übersprungen und gemeldet statt abzubrechen.
  - **Namen:** Widersprechen sich Text („Joseph Tag /Torture/“) und Teile (GIVN, SPFX + SURN),
    gewinnt die Angabe mit mehr Wörtern, bei Gleichstand die Teile.
  - **Fotos (Plan 14, 2026-11-15):** In der Datei stehen nur Verweise (`OBJE`/`FILE`); die
    Bytes kommen aus einem Archiv – **GEDZIP** (`.gdz`, GEDCOM 7.0: `gedcom.ged` ganz oben)
    oder ein normales **ZIP** mit genau einer `.ged` – oder, im Programmfenster, aus dem
    **Ordner neben einer losen `.ged`**. ZIP wird am Inhalt erkannt, nicht an der Endung.
    Entscheidungen des Nutzers:
    - **Ein Hauptbild je Person** (die App hat genau ein Foto): `_PRIM Y` (Ancestry, MyHeritage,
      RootsMagic), sonst das erste Bild. Bildausschnitt aus 7.0-`CROP` (ins Quadrat
      umgerechnet), sonst Standard. Alle übrigen Dateien – auch an Ereignissen und Familien –
      werden „Datei: …“-Zeilen in den Anmerkungen. Scheitert das Hauptbild, gibt es bewusst
      **kein Ausweichen** auf das nächste Bild (sonst landet still ein Urkunden-Scan als
      Porträt); der Grund steht im Bericht.
    - **Nur JPEG, PNG, WebP** – wie beim Hochladen; TIFF/GIF/BMP/PDF werden notiert. Geprüft
      wird mit derselben Fotoprüfung wie beim Hochladen (20 MB, 50 Megapixel, Bombenschutz,
      Metadaten weg), gespeichert nur unter selbst erzeugtem Namen.
    - **Wie der Server den Ordner erfährt:** Der Öffnen-Dialog (`pick-gedcom`) merkt sich den
      Pfad serverseitig und gibt der Oberfläche nur eine **Einmal-Kennung** (`picks.py`:
      zufällig, einmal nutzbar, 10 Minuten, nur im Speicher). Die Oberfläche schickt nie einen
      Pfad – sonst könnte jeder Aufrufer den Server beliebige Dateien lesen lassen. Eine im
      Browser hochgeladene `.ged` hat keinen Ordner: Fotos nur aus einem ZIP.
    - **Sicherheit** (`services/gedcom_media.py`): Aus dem Archiv wird nichts entpackt, Einträge
      werden gedeckelt gelesen (Bilder 20 MB, `.ged` 100 MB – egal, was der ZIP-Kopf behauptet),
      höchstens 10 000 Einträge, verschlüsselte Einträge erkannt. Im Ordner zählt nur, was nach
      dem Auflösen im Ordner der `.ged` liegt – geprüft **erst rein textlich**, dann mit
      `resolve()`: Schon ein Dateizugriff auf `\\server\…` schickt unter Windows ggf. den
      Anmelde-Hash (NTLM) an fremde Server (Befund der automatischen Sicherheitsprüfung, behoben).
      Adressen im Netz werden nie geladen. Ein Foto bricht den Import nie ab.
    - 7.0 schreibt `FILE` als URI („Bront%C3%AB.jpg“): In den Anmerkungen steht der lesbare
      Name; beim Lesen werden beide Formen versucht (in 5.5 kann „%“ wörtlich sein).
    Details: [Plan 14](plans/2026-11-15-plan14-gedcom-fotos.md).
  - **Rundreise:** Eigene Kennzeichen im Export (`_SB_SEX`, `_SB_KIND`, `_SB_FIELD`, `DEAT Y`,
    `_SB_CROP` = Bildausschnitt) machen Export → Import verlustfrei (geprüft mit der
    Testfamilie; mit Fotos über ein ZIP aus Export + `photos/`).
  - **GEDCOM 7.0 (Plan 13, 2026-11-14):** Der Import liest auch 7.0 (aktuell 7.0.x; 7.1 ist
    angekündigt, soll 7.0-Daten aber nicht umdeuten). Die Version kommt aus `HEAD.GEDC.VERS`
    (`GedcomFile.version`) – nötig, weil 7.0 `@@` nur am Wertanfang als `@` liest. `@VOID@`
    („bewusst kein Verweis“) ist kein Fehler. Kalender als Wort (`GREGORIAN …`) wird gelesen,
    andere Kalender und „v. Chr.“ bleiben Originaltext. Neue Angaben – geteilte Notizen
    (`SNOTE`), „fand nicht statt“ (`NO`), externe Kennungen (`EXID`, Nutzerwunsch: in die
    Anmerkungen), Rollen von Bezugspersonen, Umschriften (`TRAN`), Koordinaten, `PHRASE`,
    Uhrzeit, Gewissheit von Eltern-Verknüpfungen – landen als lesbare deutsche Zeilen in den
    Anmerkungen. **Wiederheirat** in *einer* GEDCOM-Familie wird in zwei Familien desselben
    Paares geteilt (so führt die App sie selbst; Nutzerentscheidung). Export als 7.0 und GEDZIP
    (`.gdz`) seit Plan 16. Details: [Plan 13](plans/2026-11-14-plan13-gedcom7-import.md).
  - **Getestet mit** (Stand 2026-11-15), siehe [Abschnitt 8](#gedcom-import-getestet-mit).
- **Datenschutz-Filter (Plan 9, 2026-11-13):** Der GEDCOM-Export anonymisiert Lebende
  standardmäßig (auch die API ohne Parameter): Platzhalter „Lebend /Nachname/“ mit Geschlecht und
  Verknüpfungen, alles andere fällt weg; Familien mit lebendem Partner ohne Heirats-/
  Scheidungsdaten. Lebend = kein Sterbedatum, kein Häkchen „verstorben“ und spätester möglicher
  Geburtstag höchstens 100 Jahre her (oder unbekannt) – im Zweifel geschützt. Die Regel lebt nur
  im Backend (`domain/living.py`). Bildexport bewusst ohne Filter.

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

Start: `uv run stammbaum-fenster` (`backend/stammbaum/window.py`). Seit 2026-11-28 ist das
Programmfenster der Standardstart und pywebview eine feste Abhängigkeit (vorher Extra `fenster`;
das leere Extra bleibt für alte Verknüpfungen). Unter Windows nutzt es das vorinstallierte Edge WebView2.

- **Zweiter Start (2026-11-28):** Die laufende Instanz schreibt ihre Prozessnummer nach
  `data/stammbaum.pid` (neben der Sperre `stammbaum.lock`). Ein zweiter Start holt deren Fenster
  mit `bring_to_front` nach vorne (AttachThreadInput-Trick, notfalls kurz „immer oben“). Nur wenn
  es keins gibt (Browserbetrieb, Fenster öffnet sich noch), erscheint der Hinweis „bereits geöffnet“.
- **Cache (2026-11-28):** `index.html` wird mit `Cache-Control: no-cache` ausgeliefert, damit nach
  einem Programm-Update sofort die neue Oberfläche lädt; `assets/` (Hash im Dateinamen) mit
  `immutable` (`main.FrontendFiles`).

- **Programmsymbol (2026-11-13):** eine Quelle `backend/stammbaum/assets/stammbaum.ico`
  (`config.ICON_PATH`) für Desktop-Verknüpfung, Fenster (`webview.start(icon=…)` – wirkt unter
  WinForms, obwohl die pywebview-Doku nur GTK/QT nennt) und Browser-Tab (`GET /favicon.ico`, im
  Entwicklungsmodus per Vite-Proxy). Eigene App-ID `Stammbaum.Programm`
  (`SetCurrentProcessExplicitAppUserModelID`), sonst sortiert Windows das Fenster unter
  `pythonw.exe` ein. Grenze: Der Task-Manager zeigt weiterhin „Python“ – das ändert erst eine
  eigene `.exe` (Installer).
- Der Server läuft unverändert auf 127.0.0.1, nur auf einem **freien Port** und in einem
  Hintergrund-Thread; das Fenster öffnet erst, wenn er Anfragen annimmt. Fenster schließen beendet
  den Server. Host- und Origin-Schutz gelten unverändert.
- **Speichern:** Downloads per `<a download>` taugen im Fenster nicht. `create_app(save_dialog=…)`
  bekommt im Fenster einen nativen „Speichern unter“-Dialog; `GET /api/capabilities` meldet das dem
  Frontend, das dann `POST /api/files/save {kind}` statt des Downloads nutzt (Spielregel 1 bleibt:
  nur HTTP). Der Zielpfad kommt **ausschließlich aus dem Dialog**, nie aus der Anfrage (zusätzliche
  Felder → 422); ohne Dialog gibt es den Endpunkt nicht (404).
- **Öffnen** (Wunschliste 7, 2026-11-14): `create_app(open_dialog=…)`; `POST /api/files/pick-zip
  ?start=backups|deleted` öffnet den nativen Öffnen-Dialog im Datenordner (Startordner nur aus
  dieser festen Auswahl) und liefert die gewählte Datei zurück, wenn sie mit der ZIP-Signatur
  beginnt; Abbruch → 204. Das Frontend reicht sie dann wie eine im Browser gewählte Datei an die
  bisherigen Upload-Endpunkte – Prüfung und Wiederherstellen bleiben ein einziger Weg. Der
  Umweg über die Bytes kostet bei einer lokalen ZIP-Datei nichts Spürbares.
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
│   ├── services/    # Baum zusammenstellen, GEDCOM-Export und -Import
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

**Migrationen und Fremdschlüssel (seit 2026-11-13):** Die App schaltet `PRAGMA foreign_keys`
pro Verbindung ein, damit `ON DELETE` greift. Migrationen laufen dagegen **ohne**
Fremdschlüssel (`migrations/env.py`): SQLite ändert Spalten oft per Tabellen-Neuaufbau
(kopieren, alte Tabelle mit `DROP TABLE` löschen, umbenennen), und dieses `DROP TABLE` würde
sonst die Löschregeln auslösen. Genau das ist mit der Migration `495e7ac3419e` passiert: Kinder-
Zuordnungen und Kartenpositionen waren weg, Partner leer. Nach jeder Migration prüft
`PRAGMA foreign_key_check` die Verweise; der Test `test_migrations_keep_linked_rows` sichert das ab.

### Mehrere Stammbäume (Plan 10, seit 2026-11-13)

**Entscheidung:** je Baum ein eigener Ordner `data/baeume/<slug-kennung>/` mit genau der früheren
Ablage (`stammbaum.db`, `photos/`, `backups/`) plus `baum.json` (Name). Verworfen: eine Datenbank
mit Baum-Spalte (jede Abfrage müsste filtern, eine vergessene Stelle mischt Bäume; große Migration
auf echten Daten) und Neustart des Programms bei jedem Wechsel (langsam, umständlich im
Browser-Betrieb). Die Bäume sind **völlig getrennt** – keine gemeinsamen Personen.

- **Ordnerverwaltung** in `trees.py` (nur Dateisystem): Liste, anlegen, umbenennen (erst
  `baum.json`, dann folgt der Ordner per `sync_folder` – siehe unten), zuletzt geöffnet
  (`data/programm.json`), einmaliger Umzug der alten Ablage. Baum-IDs werden nur nach Muster
  `^[a-z0-9-]{1,40}$` **und** Lage direkt unter `baeume/` angenommen (Schutz gegen Pfad-Tricks).
- **Geöffneter Baum** in `workspace.py`: `Workspace` (unveränderlich: Pfade, Engine,
  Sessionmaker) und `TreeManager` in `app.state.trees`. Ein Wechsel öffnet (und migriert) den
  neuen Baum vollständig, erst dann wird umgeschaltet; scheitert das Öffnen, bleibt der alte
  offen. Jede Anfrage holt sich den Workspace **einmal** (`api/deps.get_workspace`, gemerkt in
  `request.state`) – Session und Pfade einer Anfrage gehören immer zum selben Baum, auch wenn
  währenddessen gewechselt wird. `app.state.engine` gibt es bewusst nicht mehr.
- **Übergreifend** in `data/`: Doppelstart-Sperre (weiter ein laufendes Programm), Logs,
  `programm.json`, `geloeschte-baeume/`.
- **Löschen** nur für nicht geöffnete Bäume, Name muss eingetippt werden; erst ZIP-Sicherung nach
  `geloeschte-baeume/`, dann Papierkorb (`send2trash`). **Aus Sicherung anlegen** nutzt dieselbe
  Prüfkette wie das Wiederherstellen (`restore.prepare_checked_copy`).
- **Frontend:** Menü am Baumnamen oben links (`TreeMenu`), Formulare als Panel rechts
  (`TreePanel`). Nach einem Wechsel lädt die Seite neu – nichts vom alten Baum (Verlauf, Auswahl,
  Ansicht) bleibt im Speicher. Fenstertitel setzt das Backend über pywebview (in einem Thread,
  weil pywebview beim Setzen auf das geladene Fenster wartet).
- **Ordnername folgt dem Baumnamen** (Wunschliste 6, 2026-11-14): Neue ID = `slugify(Name)` +
  alte Kennung. Den geöffneten Baum schließt `TreeManager.rename` kurz (`engine.dispose()` – die
  Engine bleibt danach benutzbar), benennt den Ordner um und öffnet ihn wieder (Nutzerwahl
  „sofort, sonst vormerken“). Sperrt Windows eine Datei (laufende Anfrage, Explorer im Ordner),
  bleibt der Ordner; `sync_folder` zieht ihn beim nächsten Start oder Wechsel nach. Gemerkt wird
  dafür nichts – der richtige Ordnername ergibt sich jederzeit aus Name und Kennung. Belegter
  Zielname → Ordner bleibt. Die Baum-ID im Frontend ist danach eine andere; es lädt die Liste
  ohnehin neu, `programm.json` zieht mit.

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
- Geburt: unscharfes Datum + Ort · Tod: unscharfes Datum + Ort (Verweise ins Ortsverzeichnis)
- „verstorben“ (Häkchen, für Verstorbene ohne bekanntes Sterbedatum; nur für den
  Datenschutz-Filter, keine Anzeige auf der Karte)
- Beruf, Anmerkungen (Freitext)
- Foto: Datei im Datenordner, in der DB nur der Dateiname (Details: Abschnitt 6, „Fotos“)

### Familie (Verbindung zwischen Personen, wie GEDCOM `FAM`)
- Partner 1, Partner 2 – **beide optional** (z. B. „Vater unbekannt“)
- Art: Ehe / Partnerschaft / unbekannt
- Heirat: unscharfes Datum + Ort (Verweis ins Ortsverzeichnis) · Ende (z. B. Scheidung): unscharfes Datum
- Kinder, jeweils mit Beziehungsart: leiblich / adoptiert / Pflegekind (MVP-Default: leiblich)

**Warum Familie statt direkter Links an der Person:** Zweitehen, Halbgeschwister und Kinder aus
früheren Beziehungen lassen sich nur so sauber abbilden – und es entspricht GEDCOM.

### Quellen und Belege (Plan 18, 2026-11-21)
- **Quelle** (`source`): Titel (Pflicht), Autor, Archiv, Signatur, Link (nur `http(s)`, im
  Schema geprüft), Notiz – einmal angelegt, vielfach verwendet (wie GEDCOM `SOUR`-Datensatz).
- **Beleg** (`citation`): Quelle + genau **eine** Person oder Familie (CHECK-Constraint) + Angabe
  (`fact`: Person `general|name|birth|death|occupation`, Familie `general|marriage|end`) +
  Fundstelle + Notiz + Reihenfolge. Belege verschwinden mit Person/Familie (ON DELETE CASCADE);
  eine verwendete Quelle lässt sich nicht löschen (RESTRICT, vorher fachliche Meldung).
- **Scan** (`citation_image`): Bilder je Beleg (max. 50), Prüfung wie beim Personenfoto, Original
  in voller Auflösung + Vorschau 320 px. Ablage im Fotoordner als `sc<Beleg>-<Token>.<ext>` – so
  kommen Scans ohne Sonderweg in jede Sicherung; verwaiste Dateien räumt `remove_orphan_scans`
  nach dem Löschen weg.
- **Bedienung:** „📎 n“ je Angabe im Formular, Belege werden sofort gespeichert (unabhängig vom
  Formular); Übersicht „Quellen“ mit „Verwendet bei …“. Nutzerentscheidungen: Beleg je Angabe,
  Quelle + Fundstelle, Scans als Bilder (kein PDF), Symbol je Feld.
- **GEDCOM:** Belege als `SOUR @S..@` + `PAGE`/`NOTE` unter der Angabe; Link als `_SB_URL`,
  Beleg ohne passende Angabe am Datensatz mit `_SB_FACT`. Import macht aus `SOUR`-Datensätzen und
  Text-Quellen echte Quellen; andere Ereignisse und `SOUR @VOID@` bleiben Zeilen in den
  Anmerkungen.
- **Datenschutz-Filter:** keine Belege von Lebenden und ihren Familien; außerdem nur Quellen,
  auf die ein exportierter Beleg verweist (Titel könnten Lebende nennen – Sicherheitsprüfung).
- Bewusst nicht in Version 1: PDF, Belege für Kind-Beziehungen, Qualitätsbewertung (`QUAY`),
  Umwandeln alter „Quelle: …“-Zeilen.

### Orte (Plan 19, 2026-11-22)
- **Ort** (`place`): Name (Pflicht, ≤ 200), Kirchengemeinde, Breite/Länge (nur gemeinsam,
  −90…90 / −180…180, CHECK-Constraint), Notiz. Person (`birth_place_id`, `death_place_id`) und
  Familie (`marriage_place_id`) verweisen darauf (RESTRICT – Löschen nur ungenutzter Orte).
- **Name eindeutig** über `name_key` = Leerraum vereinheitlicht + `casefold` (UNIQUE; SQLite
  kann `casefold` nicht, der Service pflegt den Schlüssel). Gleichnamige Orte unterscheidet der
  Name selbst – Nutzerentscheidung, damit das Formular weiter nur einen Namen schickt.
- **Schnittstelle verträglich:** Person/Familie liefern `birth_place` usw. weiter als Text (aus
  dem Ort gelesen) plus `*_place_id`; beim Speichern findet `resolve_place` den Ort über den
  Schlüssel oder legt ihn an. Karte, Suche, Bild-Export brauchten deshalb keine Änderung.
- **Übernahme:** Migration `26a14c3d44a9` macht aus den Ortstexten Orte (gleicher Schlüssel → ein
  Ort, Schreibweise des ersten Vorkommens). Vor jeder Migration einer vorhandenen Datenbank legt
  `workspace.backup_before_update` eine Sicherung `…-vor-update.zip` an.
- **Bedienung:** Ortsfeld mit Vorschlägen (`PlaceInput.svelte`, combobox), Übersicht „Orte“ mit
  „Verwendet bei …“, Zusammenführen (vorher Sicherung `…-vor-zusammenfuehren.zip`) und Link
  „Auf Karte zeigen“ zu OpenStreetMap. Nutzerentscheidung: keine eingebaute Karte – die App lädt
  nichts aus dem Internet; der Link wird nur aus geprüften Zahlen gebaut.
- **GEDCOM:** an jedem `PLAC` von Geburt, Tod, Heirat `MAP`/`LATI`/`LONG`, Kirchengemeinde als
  `NOTE Kirchengemeinde: …` + `_SB_PARISH`, Ortsnotiz als `NOTE`. Import füllt den Ort (erster
  Wert gewinnt, Abweichungen im Bericht); Koordinaten ohne Regex gelesen, Länge begrenzt.
- Bewusst nicht in Version 1: Ortshierarchie (Ort ⊂ Kreis ⊂ Land), eingebaute Karte, Geocoding,
  Belege an Orten, Orte für weitere Ereignisse (Taufe, Wohnort – bleiben Text in den Anmerkungen).

### Rechercheaufgaben (Plan 20, 2026-11-25)
- **Aufgabe** (`research_task`): Titel (Pflicht, ≤ 300), offen/erledigt, „erledigt am“ (setzt
  das Programm beim Abhaken, Wieder-Öffnen löscht es), „wo suchen“ (≤ 300), Priorität
  `high|normal|low` (CHECK-Constraint), Notiz (≤ 5000), Anlegezeitpunkt. Gehört zu **einer
  Person** (`person_id`, ON DELETE CASCADE) oder ist **allgemein** (`person_id` NULL). Keine
  Aufgaben an Familien. Eigene Tabelle statt Text in den Anmerkungen (Nutzerwahl „Weg A“).
- **Sortierung** überall gleich (Service, nicht Oberfläche): offen vor erledigt, Priorität, dann
  Anlegezeitpunkt und Id.
- **Schnittstelle:** `/api/research` (Liste, Filter `?open=true`, anlegen, ändern, löschen),
  `/api/persons/{id}/research`. `GET /api/tree` liefert je Person `open_tasks` aus einer
  GROUP-BY-Abfrage – die Karte braucht keine Zusatzabfrage.
- **Bedienung:** Abschnitt „Recherche“ im Personenformular und Übersicht „Recherche“ in der
  Seitenleiste mit gemeinsamen Bausteinen (`TaskItem`, `TaskEditor`); Aufgaben werden sofort
  gespeichert, die Zahl offener Aufgaben wird direkt in die Baumdaten übernommen (kein
  Neuladen, das ungespeicherte Formulareingaben verwerfen würde); angefangene Aufgaben zählen
  für die Nachfrage „ungespeichert“. Kartenzeichen „🔍 n“ als Kapsel auf der Oberkante (ändert
  die Kartenhöhe nicht, fehlt im Bild-Export), abschaltbar je Stammbaum
  (`Appearance.show_research`).
- **GEDCOM:** `1 _SB_TASK <Titel>` an der Person bzw. Datensatz `0 @T1@ _SB_TASK <Titel>`, darunter
  `_SB_PRIO high|low`, `_SB_DONE <JJJJ-MM-TT>|Y`, `_SB_WHERE`, `NOTE`; in 5.5.1 und 7.0 gleich,
  andere Programme übergehen es. Import ohne Regex, Längen gekürzt (voller Text in die Notiz),
  unbekannte Priorität → normal, unlesbares Datum → erledigt ohne Datum (Bericht).
- **Datenschutz-Filter:** keine Aufgaben Lebender und **keine allgemeinen Aufgaben** – deren
  Freitext könnte Lebende nennen (wie bei den Quellentiteln).
- Bewusst nicht in Version 1: Aufgaben an Familien, weitere Status (in Arbeit, wartet),
  Fälligkeitsdatum, Verweis auf Quellen, Erinnerungen.

### Unscharfes Datum (eigener Datentyp)
- Qualifier: exakt / um / vor / nach / zwischen
- Datum 1 und Datum 2 als Teildatum (nur Jahr · Jahr+Monat · vollständig)
- Daraus berechneter **Sortierschlüssel**, damit z. B. „um 1890“ korrekt einsortiert wird

### Bewusst nicht im MVP
- ~~Orte als eigene Entität (Koordinaten, Kirchengemeinde)~~ → umgesetzt in Plan 19 (siehe „Orte“)
- ~~Quellenverwaltung – Phase 5~~ → umgesetzt in Plan 18 (siehe „Quellen und Belege“)
- Ansichten mit gespeicherten Positionen – Phase 3 (umgesetzt in Plan 5, siehe Abschnitt 6)

---

## 5. Validierung

Genealogische Daten sind lückenhaft und manchmal widersprüchlich. Daher:

- **Harte Fehler nur bei echten Unmöglichkeiten:** Person ist ihr eigener Vorfahre (Zyklus),
  Kind doppelt in derselben Familie.
- **Warnungen bei Unplausiblem:** Tod vor Geburt, Mutter bei Geburt jünger als ~12 Jahre usw.
  Ein fehlerhafter Kirchenbucheintrag soll sich zunächst so erfassen lassen, wie er dasteht.
- **Leere Familien räumen sich auf** (2026-11-11): Wird eine Person gelöscht und bleibt eine
  Familie ohne Partner mit höchstens einem Kind zurück, wird sie mitgelöscht – sie sagt nichts
  mehr aus. Mit zwei oder mehr Kindern bleibt sie (Geschwister, Eltern unbekannt).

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
    nicht. Abhilfe: gespeicherte Positionen (Plan 5) – ELK rechnet nur noch auf Anforderung.
  - **Paare als Block** (Wunschliste 8, 2026-11-14): Bei Ahnenschwund (Cousin-Ehe in der
    Testfamilie) riss ELK zwei Paare bis zu 827 px auseinander; keine ELK-Einstellung half.
    Lösung: über Partnerschaften verbundene Personen gehen als **ein** Knoten an ELK
    (`couples.ts`: Kette bei Wiederheirat, sonst Stern um die Person mit den meisten Partnern),
    mit festen Anschlüssen je Person (`FIXED_POS`, oben Eltern, unten Knotenpunkt). Gemessen an
    der Testfamilie – bisher / Block / Block + `LINEAR_SEGMENTS` + `thoroughness 50`: getrennte
    Paare 2 / 0 / 0, Breite 3328 / 3090 / 2580 px, Kreuzungen 0 / 1 / 0, schlimmster
    Kinderversatz 701 / 1259 / 424 px, Summe Kinderversatz 3831 / 5315 / 4347 px. Nutzerwahl:
    Block + linear.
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
- **Kartenhöhe dynamisch** (Plan 17, 2026-11-21): `lib/tree/cardContent.ts` berechnet Namenszeilen
  (Umbruch an Leerzeichen, höchstens 2, dann „…“), Infozeilen (Geburtsname, `*` Datum Ort,
  `†` Datum Ort, Beruf) und die Höhe (mindestens `CARD_H` = 80 px). `PersonNode.h` trägt die
  Höhe ins Layout (Linien, Knotenpunkte, Überlappung, Rahmenauswahl). ELK bekommt für alle
  Blöcke die Höhe der höchsten Karte → gleichmäßige Reihen, Karten oben bündig. Das Foto bleibt
  fest oben (y = 40), damit Fotos und Namen einer Reihe auf gleicher Höhe liegen.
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
gehört zur Ansicht und liegt in der Datenbank (bis Plan 4: `localStorage`). Seit Plan 5 blendet
Klappen nur Karten aus, ohne dass sich etwas verschiebt.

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
  Browser wie im Programmfenster (eigener Browser-Speicher). Seit Plan 5 enthält `appearance` nur
  noch die Farben – welche Darstellung zu sehen ist, legt die Ansicht fest.
  Ein Test hält Darstellungen und Farbfelder in Frontend und Backend gleich.
- **Klassisch:** wie bisher. **Baum mit Ästen:** ELK-Richtung `UP` (älteste Generation unten),
  80 statt 40 px Ebenenabstand, geschwungene Astlinien (Bezier), deren Breite mit der Generation
  abnimmt (10 → 2 px), Blattkarten, Herbstgelb/Grün statt zweier Grüntöne für weiblich/männlich,
  Klapp-Schalter gespiegelt (Vorfahren unten). Kein gezeichneter Stamm, keine Krone.
- **Verspielt** ist zurückgestellt, bis Klassisch und Äste im Gebrauch sind.
- Die Farbe von Toolbar und Panels ist bewusst nicht einstellbar.

---

### Berichte als PDF (Plan 22, 2026-12-07)

**Entscheidung (Nutzerwahl):** Das **Backend** baut die Berichte (Weg 1). Verworfen: PDF im
Frontend mit jsPDF (wie der Bildexport) – Seitenumbruch, Fußnoten und Schriften wären dort
mühsam, und die Anonymisierung gehört dorthin, wo auch der GEDCOM-Export sie macht.

- **Aufbau** in `services/reports/`: `index.py` (`TreeIndex`) lädt den Baum einmal und wendet
  die Optionen an, `content.py` baut daraus reine Datenobjekte (`Report` → `Section` → `Entry`
  → `Line`, schon anonymisiert, nummeriert, mit Fußnoten), `text.py` formuliert Daten und Orte
  auf Deutsch, `pdf.py` setzt das Ergebnis mit **fpdf2**. Was anonymisiert ist, erreicht den
  PDF-Satz gar nicht.
- **Nummern:** Ahnenliste nach **Kekule** per Breitensuche, Nachkommenliste nach **d'Aboville**
  per Tiefensuche mit eigenem Stapel (keine Rekursion). Wer schon vorkam, erscheint nur als
  „siehe Nr. …“ ohne erneute Vor-/Nachfahren – das fängt Ahnenschwund und auch Kreise aus
  fehlerhaften Importen ab. Generationen 1–99; Lasttest mit 2.000 Personen < 2 s.
- **Anonymisierung:** Regel aus `domain/living.py` wie beim GEDCOM-Export, Standard aber **aus**
  (Berichte sind meist für die Familie). Belege Lebender und von Familien mit lebendem Partner
  bleiben ganz draußen, auch als Fußnote.
- **Schrift:** Noto Sans Regular/Bold/Italic (SIL Open Font License, Lizenz in
  `assets/fonts/OFL.txt`). Sie hat kein „⚭“ – die Ehe wird als **zwei gezeichnete Ringe**
  gesetzt (Nutzerwahl), mitten im Text als „oo“.
- **Sicherheit:** Fremde Texte (GEDCOM-Importe) nur als Klartext über `write`/`cell`/
  `multi_cell`, nie `write_html` oder Markdown. Fotos nur über `photos.photo_file()`, mit Pillow
  geöffnet, auf den Ausschnitt zugeschnitten und verkleinert neu als JPEG eingebettet;
  unlesbare Bilder entfallen still. API `GET /api/reports/{kind}` (Download) und
  `POST /api/reports/{kind}/save` (nativer Dialog; Zielpfad nur aus dem Dialog) mit
  `extra="forbid"`, hinter Sitzung, Origin-Prüfung und Pflicht-Header.
- **Nicht in Version 1:** Familienblatt, Querformat, eigene Schriften/Farben, Namens- und
  Ortsregister, Berichte über mehrere Personen, Rechercheaufgaben im Bericht.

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
| Automatische Tests | GitHub Actions | bei jedem Push auf `main` und jedem Pull-Request |
| Paket-Updates | Dependabot | wöchentlich, als Pull-Request |

**Automatische Tests (2026-11-28, nach der Veröffentlichung):** `.github/workflows/tests.yml`
führt auf `windows-latest` zwei Jobs aus – Backend (`uv sync --locked`, ruff check/format,
pytest) und Frontend (`npm ci`, vitest, svelte-check, Build). Nur Windows, weil das die einzige
getestete Plattform ist. Sicherheit: `permissions: contents: read`, kein `pull_request_target`
(Pull-Requests Fremder laufen ohne Zugriff aufs Repo), `persist-credentials: false`, keine
Geheimnisse. `.github/dependabot.yml` schlägt wöchentlich gebündelte Updates für uv, npm und die
Actions vor; nichts wird automatisch gemergt.

### GEDCOM-Import: getestet mit

Stand 2026-11-15 (Plan 12, 13 und 14).

1. **Kleine Testfälle in den Tests selbst** (`tests/test_gedcom_read.py`, `test_gedcom_dates.py`,
   `test_gedcom_import.py`): je Thema ein paar Zeilen GEDCOM im Stil verschiedener Programme –
   Namen, Daten, Ereignisse, Zeichensätze inkl. ANSEL und UTF-16, Fehlerfälle. Keine echten
   Personendaten.
2. **Rundreise:** Testfamilie (`seed/testfamilie.json`) → Export → Import → Vergleich aller Felder
   und Verknüpfungen – verlustfrei. Fotos eigens: Export + `photos/` als ZIP → Import → alle
   Fotos mit demselben Bildausschnitt (`tests/test_gedcom_import_photos.py`). Seit Plan 16 beide
   Rundreisen für 5.5.1 und 7.0, dazu über die API mit `.zip`/`.gdz` (`tests/test_gedcom_package.py`).
3. **Öffentliche Prüfdateien** aus der Sammlung
   [findmypast/gedcom-samples](https://github.com/findmypast/gedcom-samples) auf GitHub. Die
   Sammlung nennt keine Lizenz, deshalb liegen die Dateien **nicht im Repo**, sondern nur lokal in
   `testdata/gedcom/` (gitignored); `tests/test_gedcom_samples.py` läuft, wenn sie da sind, sonst
   wird er übersprungen. Wer nachtesten will, lädt sie von dort herunter.

| Datei (Ordner in der Sammlung) | Größe | Was sie prüft | Ergebnis |
|---|---|---|---|
| `Torture Test/TGC55C.ged` | 68 KB | GEDCOM 5.5, fast alle Tags, ANSEL, Zeilenende nur CR | 15 Personen, 7 Familien, keine Fehler |
| `Torture Test/TGC55CLF.ged` | 71 KB | wie oben, Zeilenende CR+LF | dito |
| `Torture Test/TGC551.ged` | 67 KB | wie TGC55C, aber nur ein Name je Person (für Programme, die an zwei Namen scheitern), nur CR | dito |
| `Torture Test/TGC551LF.ged` | 69 KB | wie oben, Zeilenende CR+LF | dito |
| `Queen.ged` | 2,5 MB | Export aus MyHeritage: europäische Königshäuser, HTML-Notizen, viele unscharfe und vorchristliche Daten | 4683 Personen, 2863 Familien in ca. 1 s; ~620 Verweise ins Leere (Fehler der Datei, Teilexport) im Bericht |

Der „Torture Test“ (H. Eichmann 1997, J. A. Nairn 1999–2000) ist die bekannte Prüfsuite für
GEDCOM-5.5-Programme. Die Bild-, Ton- und Dokumentdateien der Suite wurden nicht geladen; ihre
Verweise stehen als „Datei: …“ in den Anmerkungen.

4. **Offizielle GEDCOM-7.0-Testdateien** von FamilySearch, dem Herausgeber des Standards:
   [FamilySearch/GEDCOM.io, Ordner testfiles/gedcom70](https://github.com/FamilySearch/GEDCOM.io/tree/main/testfiles/gedcom70)
   (auch unter gedcom.io/testfiles/gedcom70). Alle 23 `.ged`-Dateien, zusammen ca. 125 KB; das
   Repo nennt keine Lizenz → ebenfalls nur lokal, in `testdata/gedcom70/`. Seit Plan 14 (mit
   Zustimmung des Nutzers, 2026-11-15) auch die beiden GEDZIP-Dateien (`.gdz`, ZIP mit
   Mediendateien, zusammen ca. 81 KB). Ergebnis: alle Dateien vollständig, keine Fehler im
   Bericht, keine unübersetzten Kürzel in den Anmerkungen.

| Datei | Was sie prüft | Ergebnis / Besonderheit |
|---|---|---|
| `maximal70.ged` (+ `-tree1`, `-tree2`, `-lds`, `-memories1`, `-memories2`) | fast alle Angaben und Aufzählungswerte von 7.0 | 6 Personen, 2 Familien; zwei Daten in Erweiterungs-Kalendern bleiben Originaltext |
| `minimal70.ged` | kleinste gültige 7.0-Datei | keine Personen → als neuer Baum abgelehnt („enthält keine Personen“) |
| `date.ged` | alle Datumsformen inkl. Kalender, v. Chr., Zeiträume | 42 Daten gelesen, alle stimmig; der Rest (andere Kalender, v. Chr., verkehrte Zeiträume) als Originaltext |
| `escapes.ged` | neue `@@`-Regel | „@@@@@“ wird zu „@@@@“, „a@@b“ bleibt |
| `notes-1.ged` | Notizen und geteilte Notizen (`SNOTE`) | keine Personen (nur Quellen/Einsender) |
| `voidptr.ged` | `@VOID@`-Verweise | kein Fehler im Bericht |
| `remarriage1.ged` / `remarriage2.ged` | Wiederheirat in einer bzw. in getrennten Familien | beide ergeben dasselbe: drei Ehen (zweimal dasselbe Paar, einmal eine andere Frau), richtig datiert |
| `same-sex-marriage.ged` | gleichgeschlechtliches Paar | Familie zweier Männer, Art „unbekannt“ (Datei ohne Heirat) |
| `xref.ged` | ungewöhnliche Verweis-Kennungen | 7 Personen |
| `extensions.ged`, `extension-record.ged` | eigene Erweiterungen anderer Programme | Erweiterungen mit Wert in den Anmerkungen |
| `age.ged`, `lang.ged`, `filename-1.ged`, `long-url.ged`, `obje-1.ged`, `warnings70.ged` | Altersangaben, Sprachen, Dateinamen, lange Zeilen, Medien, Grenzfälle | ohne Fehler; Mediendateien (ohne Archiv) mit Grund im Bericht; leere Familie in `warnings70.ged` übersprungen |
| `maximal70.gdz` | GEDZIP: `maximal70` mit Mediendateien (Porträt, MP3, Text) | 6 Personen, **1 Foto** (`media/CharlotteBrontë.jpg`, in der Datei URI-kodiert); MP3, Text und Adressen im Netz als „Datei: …“ in den Anmerkungen; nichts „nicht übernommen“ |
| `minimal70.gdz` | kleinstes GEDZIP | keine Personen → abgelehnt wie `minimal70.ged` |

5. **Echter Fenster-Dialog** (vom Nutzer bestätigt, 2026-11-15): lose `.ged` aus „einem anderen
   Programm“ mit Fotos daneben (`testdata/fenster-test/`, gitignored) – Windows-Pfad mit
   Leerzeichen, absoluter Pfad mit `_PRIM Y` neben einer PDF-Urkunde, Verweis `..\geheim.jpg`
   nach außen. Ergebnis: 2 Fotos richtig zugeordnet (das PNG per `_PRIM`, nicht die PDF), der
   Verweis nach außen abgelehnt und nicht gelesen.

---

## 9. Ahnenforschung mit Claude – Einschätzung

Nur eingeschränkt möglich: Websuche und öffentliche Seiten ja; Kirchenbuch-Portale (Matricula,
Archion) bieten überwiegend nicht durchsuchbare Scans (oft Kurrentschrift), FamilySearch erfordert
Registrierung/Login. Daher kein Kernfeature – stattdessen „Rechercheaufgaben“ zum Festhalten, was
noch zu suchen ist (umgesetzt in Plan 20, siehe „Rechercheaufgaben“ in Abschnitt 4).

### Ansichten und gespeicherte Positionen (Plan 5, 2026-11-11)

- **Ansicht** = Name, Darstellung (Klassisch/Äste), Klapp-Zustand und je Person eine Kartenposition.
  Mehrere benannte Ansichten (anlegen, umbenennen, duplizieren, löschen; die letzte bleibt).
  Tabellen `view` und `view_position` (Fremdschlüssel mit `ON DELETE CASCADE`: gelöschte
  Personen verlieren ihre Positionen von selbst). Die Farben bleiben global je Darstellung.
- **Alles fest** (Entscheidung des Nutzers): Beim ersten Anzeigen übernimmt die Ansicht die
  ELK-Positionen *aller* Personen, danach bewegt sich nichts mehr von selbst. ELK rechnet immer
  über den ganzen Baum, auch über eingeklappte Zweige. Knopf **„Neu anordnen“** lässt ELK alles
  neu setzen (rückgängig machbar).
- **Neue Personen** (`placeMissing` in `frontend/src/lib/tree/positions.ts`): neben dem Partner,
  sonst eine Ebene unter/über den Eltern (mittig), sonst über/unter einem Kind, sonst rechts neben
  allem. Ist der Platz belegt, wird abwechselnd rechts und links der nächste freie Platz in derselben
  Reihe gesucht. Ergebnis immer auf dem 10-px-Raster.
- **Gespeichert wird `x`, `y` und `generation`.** Die Generation steuert die Astbreite und lässt
  sich nach freiem Verschieben nicht mehr aus der Zeile ablesen; neue Personen erben sie vom
  Verwandten (Kind +1, Partner gleich, Elternteil −1).
- **Familien-Knotenpunkte werden berechnet**, nicht gespeichert: waagerecht mittig zwischen den
  Partnern, senkrecht in der Mitte zwischen Eltern und Kindern (ohne Kinder oder wenn ein Kind
  nicht zwischen den Generationen liegt: halber Ebenenabstand). So folgen die Linien jeder
  verschobenen Karte.
- **Verschieben:** Karte ziehen (Schwelle 4 px, darunter bleibt es ein Klick), Einrasten am
  10-px-Raster, mit Alt frei. Gespeichert wird beim Loslassen. **Strg+Z / Strg+Y** (auch
  Strg+Umschalt+Z) für Verschiebungen und „Neu anordnen“, nur in der laufenden Sitzung, nicht in
  Eingabefeldern.
- **Darstellung wechseln** spiegelt die Anordnung senkrecht und streckt bzw. staucht die Abstände
  auf den Ebenenabstand der neuen Darstellung – die eigene Anordnung bleibt erhalten.
- **Linien mehrerer Familien in einer Reihe** (Klassisch, `familyPaths`): Überlappen sich die
  waagerechten Kindlinien verschiedener Familien, bekommt jede eine eigene Spur (8 px Abstand,
  symmetrisch um die Mitte, nur innerhalb überlappender Gruppen). Liegt ein fremder Knotenpunkt
  genau über einer Kinderkarte, rückt deren Anschluss 30 px zur eigenen Familie. Unter 10 px
  Versatz Knotenpunkt ↔ Kind wird gerade gezeichnet. Anlass: Ein über Ernst platzierter neuer
  Elternteil von Helga ließ Ernst als sein Kind erscheinen (Nutzerfrage 2026-11-11).
- **Bekannte Grenzen:** Linien werden nicht um Karten herumgeführt (zieht man ein Kind über die
  Eltern, laufen sie unschön). Ist eine Reihe dicht belegt, landet eine neue Karte u. U. weit
  außen. Gruppen verschieben folgt in Plan 6.
