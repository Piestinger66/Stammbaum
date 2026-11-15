# Plan 14: Fotos beim GEDCOM-Import + GEDZIP (2026-11-15, fertig)

> **Für ausführende Agenten:** Schritt für Schritt umsetzen (TDD), nach jedem Schritt Kontrollpunkt
> mit dem Nutzer. **Commits und Pushes nur nach Freigabe** (CLAUDE.md).

**Ziel:** Beim GEDCOM-Import kommt das Foto einer Person mit – aus einem Archiv (`.gdz` oder
`.zip`) oder aus dem Ordner neben einer losen `.ged`. Grundsatz bleibt Plan 12/13: neuer
Stammbaum, nichts geht still verloren (Anmerkungen + Importbericht).

**Nicht** Teil dieses Plans (YAGNI): Mediengalerie / mehrere Fotos je Person, TIFF/GIF/BMP,
Familienfotos, Medien aus dem Netz (`http://…` wird nie geladen, nur notiert), Export als 7.0
oder GEDZIP.

## Entscheidungen (Nutzer, 2026-11-15)

| Frage | Entscheidung |
|---|---|
| Woher kommen die Fotos? | **Archiv** (`.gdz` oder normales `.zip` mit `.ged` + Bildern) **oder Nachbarordner** einer losen `.ged`, die über den Fenster-Dialog gewählt wurde. Hochgeladene lose `.ged` (ohne Dialog): Fotos nur im Bericht. |
| Mehrere Medien je Person | **Ein Hauptbild:** `_PRIM Y` (Ancestry/MyHeritage u. a.), sonst das erste Bild. Bildausschnitt aus 7.0-`CROP`, sonst Standard. Alle übrigen Dateien als „Datei …“ in die Anmerkungen der Person und in den Bericht. |
| Bildformate | **Nur JPEG, PNG, WebP** – wie beim Hochladen. Andere Formate → Anmerkung + Bericht. |
| Wie erfährt der Server den Ordner der `.ged`? | **Einmal-Kennung:** `pick-gedcom` merkt sich den Pfad serverseitig und gibt nur eine zufällige Kennung heraus. Der Browser schickt nie einen Pfad. |

## Aufbau

**1. Medienquelle – neu `backend/stammbaum/services/gedcom_media.py`**

Schnittstelle `MediaSource` mit `read(ref: str) -> bytes | None` (`None` = nicht gefunden) und
`describe_missing(ref) -> str` für den Bericht. Drei Umsetzungen:

- `ZipMedia(zip_path)` – `.gdz` und `.zip`:
  - GEDCOM-Datei: `gedcom.ged` im Wurzelordner (GEDZIP-Regel); fehlt sie, die **einzige**
    `.ged` im Archiv; keine oder mehrere → `DomainError("gedcom_zip_no_ged" / "gedcom_zip_many_ged")`.
  - Verweise relativ zum Ordner der `.ged` im Archiv; `%xx` dekodieren (7.0-`FILE` ist eine URI),
    `\` → `/`, führendes `./` weg. Verweise mit Schema (`http:`, `https:`, `ftp:` …) → `None`
    (werden nie geladen). `file:`-URIs und absolute Pfade gelten im Archiv als nicht gefunden
    (kein Raten über Dateinamen).
  - **Nichts wird entpackt.** Einträge nur per Namen gelesen, gedeckelt (siehe Sicherheit).
- `FolderMedia(ged_path)` – lose `.ged` aus dem Fenster-Dialog:
  - Basis = Ordner der `.ged`. Relative Verweise dazu auflösen; absolute Pfade (auch
    `file:///C:/…`) nur, wenn sie **in der Basis oder darunter** liegen.
  - Prüfung: `(basis / ref).resolve()` muss `is_relative_to(basis.resolve())` sein und eine
    Datei sein (fängt `..` und Symlinks nach außen ab).
- `NoMedia` – hochgeladene `.ged`: liefert immer `None`; Bericht: „nicht gefunden (Datei ohne
  Ordner hochgeladen – zum Mitnehmen der Fotos über ‚Datei wählen‘ im Programmfenster öffnen
  oder als ZIP/GEDZIP)“.

Außerdem dort: `open_import_source(path) -> (gedcom_bytes, MediaSource)` erkennt ZIP am Inhalt
(`PK\x03\x04`), nicht an der Endung.

**2. Import – `services/gedcom_import.py`**

- `_photo(node, owner)` sammelt nur noch Verweise je Person: `MediaRef(file, form, primary,
  crop)` (aus `FILE`, `FORM`/`FILE.FORM`, `_PRIM`, `CROP` mit `TOP/LEFT/HEIGHT/WIDTH`).
  Familien- und Ereignismedien wie bisher nur notieren (jetzt zusätzlich in die Anmerkungen).
- Nach dem Anlegen der Personen (Ids nötig für den Dateinamen): `attach_photos(session,
  people_refs, source, photo_dir, report)`:
  - Hauptbild wählen: erstes mit `_PRIM Y`, sonst erstes, dessen Endung oder `FORM`
    jpg/jpeg/png/webp ist; sonst kein Foto.
  - Bytes über `source.read`, dann **bestehende Prüfung** `photos.load_clean` (20 MB,
    50 Megapixel, Bombenschutz, EXIF weg). Fehlschlag → Grund in Anmerkung + Bericht, kein
    Foto (bewusst kein Ausweichen auf das nächste Bild – sonst landet still ein Urkunden-Scan
    als Porträt).
  - Speichern über neue Funktion `photos.store_photo(person, image, ext, icc, crop, photo_dir)`
    **ohne commit** (`save_photo` nutzt sie danach selbst → kein doppelter Code).
  - Alle übrigen Verweise der Person → „Datei: <Name>“ in die Anmerkungen (Grund dahinter, falls
    es das Hauptbild war: „nicht gefunden“, „kein JPEG/PNG/WebP“, „zu groß“, „kein gültiges Bild“).
- `CROP` (7.0, in Pixeln; `TOP`/`LEFT` Versatz, `HEIGHT`/`WIDTH` Größe; fehlende Werte =
  bis zum Bildrand) →
  quadratischer Ausschnitt: Seite = min(Breite, Höhe), mittig im Rechteck, an Bildgrenzen
  geklemmt, mindestens `MIN_CROP`; sonst `default_crop`.
- `ImportReport` bekommt `photos: int` (übernommen) – Pydantic `GedcomReportOut` und
  Frontend-Zusammenfassung „Fotos übernommen: n“.

**3. Endpunkte und Oberfläche**

- `POST /api/files/pick-gedcom`: Dialog-Typen `.ged`, `.gdz`, `.zip` (Filterbeschreibung ohne
  Bindestrich – pywebview!). Antwort `{token, name}` statt Dateiinhalt.
  Ablage `PickStore` (neu, `backend/stammbaum/pick_store.py` oder in `api/files.py`):
  Speicher-Dict `token → (Pfad, Ablaufzeit)`, `secrets.token_urlsafe(16)`, **einmal nutzbar**,
  **10 Minuten** gültig, höchstens wenige Einträge (älteste fliegen raus), Thread-Lock.
- `POST /api/trees/from-gedcom?name=…&pick=<token>`: mit `pick` liest der Server die Datei selbst
  (Größe gegen `MAX_UPLOAD_BYTES` prüfen); ohne `pick` Upload wie bisher (`.ged` oder ZIP, am
  Inhalt erkannt). Unbekannte/abgelaufene Kennung → 410 `pick_expired` „Bitte die Datei erneut
  auswählen.“
- `TreeManager.create_from_gedcom(name, source_path, *, folder_media: bool)` → baut über
  `open_import_source`; Fotos landen im Arbeitsordner `photo_dir` (wird mit umbenannt – passt
  schon).
- Frontend: `lib/api/files.ts` `pickGedcom()` → `{token, name} | null`; `TreePanel.svelte`
  hält Kennung **oder** Datei (Upload/Ziehen); Name-Vorschlag wie heute aus dem Dateinamen
  (`nameFromFile` auch für `.gdz`/`.zip`); `reportSummary` zeigt Fotos. Upload-Feld nimmt
  `.ged,.gdz,.zip`.

## Sicherheit

- Archiv: höchstens `MAX_UPLOAD_BYTES` (1 GB, wie heute), höchstens **10 000 Einträge**.
- Jeder Eintrag wird **gedeckelt gelesen** (`zf.open(info).read(limit + 1)`): Bild > 20 MB
  bzw. `.ged` > **100 MB** echter Größe → abgelehnt, auch wenn der Kopf (`file_size`) lügt
  (ZIP-Bombe). Verschlüsselte Einträge → nicht gefunden.
- Kein Schreiben unter Archiv-Namen auf die Platte → kein „Zip Slip“. Gespeichert wird nur das
  geprüfte, neu kodierte Bild unter selbst erzeugtem Namen `<id>-<hex>.<ext>`.
- Ordner: `resolve()` + `is_relative_to`; nur Dateien, keine Geräte/Ordner; Lesen gedeckelt.
- Kennung: zufällig, einmalig, kurzlebig, nur im Speicher; der Pfad kommt **nur** aus dem
  nativen Dialog.

## Fehlerverhalten

- Ein einzelnes Foto bricht den Import **nie** ab → Anmerkung + Bericht.
- Kaputtes ZIP, keine/mehrere `.ged` → klare Meldung, kein Baum (wie heute bei kaputter `.ged`).
- Abgelaufene Kennung → „Bitte die Datei erneut auswählen.“

## Schritte

| # | Inhalt | Kontrollpunkt |
|---|---|---|
| 1 | `photos.store_photo` (ohne commit) herausziehen, `save_photo` nutzt sie; `crop_from_gedcom(image_width, image_height, *, top, left, height, width)` – **erledigt 2026-11-15** | bestehende Foto-Tests grün + neue Crop-Tests |
| 2 | `gedcom_media.py`: `ZipMedia`, `FolderMedia`, `NoMedia`, `open_import_source` – Tests: Pfadauflösung, `%20`, `\`, `..`, absolute Pfade, Symlink nach außen (falls unter Windows möglich, sonst überspringen), URLs, ZIP-Bombe mit gefälschter Größe, Eintragszahl, `gedcom.ged` vor anderen, keine/mehrere `.ged`, verschlüsselter Eintrag – **erledigt 2026-11-15** | Tests grün |
| 3 | Import: Verweise sammeln, Hauptbild wählen (`_PRIM`, Reihenfolge, Formate), `attach_photos`, Anmerkungen, `report.photos` – Rundreise: eigener Export + `photos/` als ZIP → Fotos mit Ausschnitt zurück – **erledigt 2026-11-15** | Tests grün |
| 4 | Endpunkte: `PickStore`, `pick-gedcom` → `{token, name}`, `from-gedcom` mit `pick` und ZIP-Upload, `create_from_gedcom` mit Quelle, Schema `GedcomReportOut.photos` – **erledigt 2026-11-15** | Tests grün |
| 5 | Oberfläche: `pickGedcom`, TreePanel (Kennung oder Datei, `.gdz/.zip`), `reportSummary` – vitest; Browser auf leerem Testordner (ZIP-Upload) – **erledigt 2026-11-15** | Browser geprüft |
| 6 | Prüfdateien: die beiden offiziellen 7.0-`.gdz` von FamilySearch GEDCOM.io laden (**nur nach Zustimmung**, lokal `testdata/gedcom70/`), Prüfdateien-Test um `.gdz` erweitern; echter Fenster-Dialog mit loser `.ged` + Nachbarordner **durch den Nutzer** – **erledigt 2026-11-15** | Nutzer bestätigt |
| 7 | Doku: design.md (Abschnitt 2 Entscheidungen, Abschnitt 8 „getestet mit“), Anleitung „GEDCOM importieren“ (Fotos, ZIP/GEDZIP, warum über ‚Datei wählen‘), README, ROADMAP (GEDZIP-Import abhaken) – **erledigt 2026-11-15** | Nutzer liest gegen |

## Abweichungen

- **Schritt 1:** `store_photo(person, data, photo_dir, crop=default_crop)` – `crop` ist eine
  Funktion (Breite, Höhe) → `Crop`, weil die Bildgröße erst nach `load_clean` feststeht
  (EXIF-Drehung!). `save_photo` = `store_photo` + commit. `crop_from_gedcom`: negative Werte,
  Rechteck außerhalb oder kleiner als `MIN_CROP` → Standardausschnitt statt Fehler.
  593 pytest.
- **Schritt 2:** Schnittstelle etwas anders als im Entwurf: `read(ref)` liefert Bytes oder wirft
  `MediaUnavailable(reason)` (statt `None` + `describe_missing`) – so kommt der genaue Grund
  („nicht gefunden“, „zu groß“, „außerhalb des Ordners“, „im Archiv verschlüsselt“, „Adresse im
  Netz“) direkt in Anmerkung und Bericht. `open_import_source(path, folder=…)` ist ein
  Kontextmanager `(gedcom_bytes, media)` (das Archiv bleibt bis zum Ende des Imports offen).
  Zusätzlich: Verweise werden wie geschrieben **und** %-dekodiert versucht (7.0 = URI, in 5.5 kann
  „%“ wörtlich sein); im Archiv Groß-/Kleinschreibung egal (Windows-Programme); macOS-Begleit-
  dateien (`__MACOSX/`, `._name`) zählen nicht als `.ged`. 631 pytest (Symlink-Test wird unter
  Windows ohne Rechte übersprungen).
- **Sicherheitsbefund zu Schritt 2 (automatische Prüfung nach dem Push, behoben in Schritt 3):**
  `FolderMedia` rief `resolve()` vor der Ordnerprüfung auf – ein Verweis `\\server\freigabe\x.jpg`
  hätte unter Windows eine Verbindung geöffnet und ggf. den Anmelde-Hash (NTLM) an einen fremden
  Server geschickt. Jetzt erst rein textlich (`os.path.normpath`) prüfen, ob der Pfad im Ordner
  liegt; erst dann `resolve()` (Verknüpfungen) und nochmals prüfen. Test mit Spion auf `resolve`
  für UNC, `//…`, `file://server/…`, `D:datei`.
- **Schritt 3:**
  - Anmerkung kurz, Bericht ausführlich: gescheitertes Hauptbild → Anmerkung „Datei: x (Foto
    nicht übernommen)“, Grund nur im Bericht („Foto „x“ – nicht gefunden“). Der lange Grund für
    hochgeladene Dateien gehörte nicht in jede Personen-Anmerkung.
  - Weitere Dateien: Personen → „Datei: name (Titel)“ in die Anmerkungen (zählt als Art „Datei“,
    nicht mehr unter „nicht übernommen“); Ereignisse → „Geburt: Datei: …“; Familien → bei beiden
    Partnern „Datei (mit …): …“. OBJE ohne FILE (5.5-BLOB) → „Datei: (ohne Namen)“.
  - Mehrere FILE in einem OBJE-Datensatz = mehrere Verweise. FORM entscheidet vor der Endung.
  - **Export ergänzt:** `2 _SB_CROP links oben Größe` unter dem OBJE der Person, damit die
    Rundreise den Ausschnitt behält (Import: `_SB_CROP` vor 7.0-`CROP`; passt er nicht ins Bild →
    Standardausschnitt). `photos.crop_fits` aus `set_crop` herausgezogen.
  - `import_gedcom(session, file, *, media=None, photo_dir=None)` – ohne beides wie hochgeladen.
  - 647 pytest.
- **Schritt 4:** `PickStore` in eigener Datei `backend/stammbaum/picks.py` (`app.state.picks`).
  `pick-gedcom` → `{token, name}` (nur Dateiname, nie Pfad). `from-gedcom`: **erst Name prüfen,
  dann Kennung verbrauchen** – sonst wäre die Auswahl weg, nur weil der Name vergeben ist;
  Kennung unbekannt/abgelaufen oder Datei inzwischen weg → 410 `pick_expired`; zu groß → 413.
  `TreeManager.create_from_gedcom(name, path, *, folder=False)`; `_build_from_gedcom` öffnet die
  Quelle (ZIP-Fehler kommen als eigene Meldung, nicht als „Import fehlgeschlagen“). Bis Schritt 5
  erwartet die Oberfläche noch die Datei von `pick-gedcom` – „Datei wählen“ im Fenster geht
  dazwischen nicht. 657 pytest.
- **Schritt 5:** `pickGedcom` → `PickedGedcom {token, name}`; TreePanel hält `File | PickedGedcom`
  (Sicherung nimmt weiter nur `File`). `createTreeFromGedcom(name, source, fetchFn)` – Kennung
  als `pick`-Parameter ohne Body, sonst Datei als Body (neuer Test `lib/api/trees.test.ts`).
  Fotos stehen in der Überschrift des Berichts („…, dazu 2 Fotos.“) statt in einem eigenen
  Abschnitt. Hinweistext und Dateifeld nennen ZIP/GEDZIP und den Nachbarordner im Fenster.
  Namensvorschlag schneidet auch `.gdz`/`.zip` ab. 221 vitest, svelte-check 0 Fehler.
  Browser (leerer Testordner): GEDZIP mit Porträt („lena%20portrait.jpg“), Urkunde (PDF) und
  fehlendem Foto → „Angelegt: 2 Personen und 0 Familien, dazu 1 Foto.“, Karte zeigt das Foto,
  Anmerkungen „Datei: fotos/urkunde.pdf“ bzw. „… (Foto nicht übernommen)“, Bericht nennt
  „nicht gefunden“. Nicht geprüft: echter Fenster-Dialog (Schritt 6, Nutzer).
- **Schritt 6:** Offizielle GEDZIP-Dateien von FamilySearch (GEDCOM.io, testfiles/gedcom70:
  `maximal70.gdz` 83 064 Bytes, `minimal70.gdz` 157 Bytes) nach Zustimmung des Nutzers
  (2026-11-15) lokal in `testdata/gedcom70/`. `test_gedcom_samples.py` prüft sie mit Fotos:
  maximal70 → 6 Personen, 1 Foto (`media/CharlotteBront%C3%AB.jpg`), nichts „nicht übernommen“,
  MP3/Text/Netzadressen in den Anmerkungen; minimal70 enthält keine Person (die App lehnt das wie
  jede leere Datei ab). **Dabei gefunden:** 7.0-Dateinamen standen URI-kodiert in den
  Anmerkungen („Bront%C3%AB“) → bei 7.0 jetzt dekodiert angezeigt („Brontë“), bei 5.5 wörtlich.
  Fenster-Test: Ordner `testdata/fenster-test/Familie Fenster/` (lose .ged mit Windows-Pfaden,
  Leerzeichen, absolutem Pfad + `_PRIM`, PDF, Verweis `..\geheim.jpg` nach außen).
  **Vom Nutzer am echten Programmfenster bestätigt (2026-11-15):** „Angelegt: 3 Personen und 1
  Familie, dazu 2 Fotos.“; Erna (JPEG mit Leerzeichen/Backslash) und Hans (PNG per `_PRIM`, nicht
  die PDF) mit Foto, Lisa ohne – „liegt außerhalb des Ordners der GEDCOM-Datei“. 660 pytest.
- **Schritt 7:** design.md Abschnitt 2 (Fotos-Entscheidungen inkl. Sicherheit und NTLM-Befund,
  `_SB_CROP` in der Rundreise) und Abschnitt 8 (Rundreise mit Fotos, beide `.gdz`, Fenster-Test).
  Anleitung: Einleitung „GEDCOM importieren“ nennt ZIP/GEDZIP; neuer Unterabschnitt **„Fotos
  beim Import“** (Archiv oder Ordner, Hauptbild, Formate, kein Ausweichen, Sicherheit) am Ende des
  Abschnitts; Bericht-Beschreibung und „Dateien aus dieser App“ angepasst. README (Prüfdateien
  `.gdz`, Funktionsliste), ROADMAP (Plan 14 abgehakt, „Offen: Fotos“ gestrichen).
