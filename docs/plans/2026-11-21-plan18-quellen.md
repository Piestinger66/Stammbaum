# Plan 18: Quellenverwaltung (Phase 5, Teil 1)

Stand: 2026-11-21 · Tranchen A–E umgesetzt (761 pytest, 257 vitest), F (Doku) offen

**Ziel:** Zu jeder Angabe festhalten können, woher sie stammt – Quelle einmal anlegen, an vielen
Angaben mit Fundstelle und Scans verwenden; GEDCOM in beide Richtungen.

**Einordnung (Nutzerwahl 2026-11-21):** Version 1 = Phase 5 (Quellen → Orte → Recherche →
KI-Hintergrundbilder), danach Phase 4 (Installer, Programmfenster als Standard, Veröffentlichung).
Alles Weitere in einer Folgeversion.

**Technik:** FastAPI + SQLAlchemy + Alembic (Backend), Svelte 5 + TypeScript (Frontend),
Pillow für Scans (wie Personenfoto). Tests: `backend/.venv/Scripts/python.exe -m pytest`,
`npx vitest run`, `npm run check` (im Ordner `frontend`).

---

## Entscheidungen (Nutzerwahl 2026-11-21)

1. **Beleg je Angabe** (nicht nur je Person).
2. **Quelle + Fundstelle:** Quelle einmal anlegen, Beleg = Quelle + Fundstelle an einer Angabe.
3. **Scans als Bilder** (JPEG/PNG/WebP), mehrere je Beleg. Kein PDF in Version 1.
4. **Bedienung: Symbol je Feld** („📎 2“), Klick klappt die Belege der Angabe darunter auf.
5. **GEDCOM** in beide Richtungen.

Nicht in Version 1: PDF, Belege für Kind-Beziehungen, Qualitätsbewertung (GEDCOM `QUAY`),
Umwandeln alter „Quelle: …“-Zeilen in Anmerkungen.

## Datenmodell

```
source            id, title (Pflicht, ≤ 300), author, repository (Archiv), call_number (Signatur),
                  url (nur http/https), note
citation          id, source_id → source (RESTRICT), person_id → person (CASCADE, NULL),
                  family_id → family (CASCADE, NULL), fact, page (Fundstelle), note, position
                  CHECK: genau eines von person_id / family_id
citation_image    id, citation_id → citation (CASCADE), file (Dateiname), position
```

`fact`: bei Personen `general | name | birth | death | occupation`, bei Familien
`general | marriage | end`. Längen: Texte ≤ 300, Notizen ≤ 5000 Zeichen.

Scans (Umsetzung B): im Fotoordner wie die Hintergrundbilder – `sc<citation_id>-<token>.<ext>`
(volle Auflösung) + `.thumb.jpg` (max. 320 px, Seitenverhältnis bleibt). So kommen sie ohne
Sonderweg in jede Sicherung. Nach dem Löschen von Beleg/Person/Familie räumt
`remove_orphan_scans` verwaiste Scan-Dateien weg (Belege verschwinden per DB-CASCADE). Höchstens
50 Scans je Beleg.

## Schnittstelle

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/sources` | alle Quellen (Titel-sortiert) mit `uses` (Anzahl Belege) |
| POST/PUT/DELETE | `/api/sources[/{id}]` | anlegen/ändern/löschen (Löschen nur ohne Belege → 422 `source_in_use`) |
| GET | `/api/sources/{id}/uses` | Belege dieser Quelle mit Person/Familie + Angabe (für „wo verwendet“) |
| GET | `/api/persons/{id}/citations` | Belege einer Person (inkl. Quelle-Titel, Scans) |
| GET | `/api/families/{id}/citations` | dto. Familie |
| POST | `/api/citations` | Beleg anlegen (`person_id` oder `family_id`, `fact`, `source_id`, `page`, `note`) |
| PUT/DELETE | `/api/citations/{id}` | ändern/löschen (Scans mit) |
| GET | `/api/citations/{id}` | ein Beleg |
| POST | `/api/citations/{id}/scans` | Scan hochladen (roher Body wie Foto) → Beleg |
| DELETE | `/api/citations/{id}/scans/{scan_id}` | Scan löschen → Beleg |
| GET | `/api/scans/{scan_id}?size=full\|thumb` | Scan ausliefern |

`GET /api/tree` liefert je Person/Familie `citation_counts: {fact: n}` – damit zeigt das Formular
die Zahl am Symbol ohne Zusatzabfrage.

## Tranchen (je ein Commit)

### A – Datenmodell und Schnittstelle (ohne Scans)

Dateien:
- `backend/stammbaum/db/models.py`: `Source`, `Citation`, `CitationImage` (Tabelle schon anlegen).
- `backend/migrations/versions/<rev>_sources.py`: neue Tabellen; Migration rückwärts löscht sie.
- `backend/stammbaum/schemas.py`: `SourceIn/Out`, `CitationIn/Out`, `PersonFact`, `FamilyFact`,
  `url`-Prüfung (leer oder `http(s)://`, sonst 422).
- `backend/stammbaum/services/sources.py`: CRUD Quellen, Belege, `citation_counts`, `uses`.
- `backend/stammbaum/api/sources.py`: Router wie oben (ohne Scans); in `main.py` einbinden.
- `backend/stammbaum/api/tree.py` + Schema: `citation_counts`.
- Löschen Person/Familie: Belege per CASCADE (SQLite `foreign_keys=ON` prüfen).

Tests (`backend/tests/test_api_sources.py`, `test_migrations.py`):
- Quelle anlegen/ändern/lesen; Titel Pflicht; `javascript:`-URL → 422.
- Beleg an Person (Geburt) und Familie (Heirat); falsche Angabe für Art (`marriage` an Person) → 422;
  beides oder keins von person/family → 422; unbekannte Quelle/Person → 422.
- `citation_counts` im Baum; `uses` der Quelle.
- Quelle mit Belegen löschen → 409; ohne → 204.
- Person löschen → ihre Belege weg, Quelle bleibt.
- Migration hoch und runter auf bestehender DB.

### B – Scans, Sicherung, Wiederherstellen

- `services/scans.py` nutzt die Prüf-/Kodierfunktionen aus `services/photos.py` (gemeinsame Hilfen
  ggf. nach `services/images.py` ziehen, damit nichts doppelt ist): Format am Inhalt, ≤ 20 MB,
  ≤ 50 MP, Metadaten entfernt, Vorschau 160 px, zufälliger Token im Namen.
- Router-Endpunkte für Scans; Namen nur nach festem Muster (wie `is_valid_photo_name`).
- Sicherung: Ordner `scans/` mit ins ZIP; Wiederherstellen legt ihn zurück; `restore.py`:
  erwartete Struktur um die neuen Tabellen ergänzen (Trigger/Views weiter ablehnen).
- Löschen Beleg/Person/Familie entfernt die Dateien.
- Tests: Upload gültig/ungültig/zu groß, Metadaten entfernt, Auslieferung, Löschen räumt Dateien,
  Sicherung + Wiederherstellen mit Scan, Sicherung ohne `scans/` (alte) geht weiter.

### C – Belege im Formular

- `frontend/src/lib/api/sources.ts`, Typen in `lib/types.ts`.
- `components/CitationList.svelte`: Belege einer Angabe (Liste, „+ Beleg“, Fundstelle, Notiz,
  Scans mit Upload und Großansicht, löschen).
- `components/SourcePicker.svelte`: Quelle suchen oder neu anlegen (Titel, Autor, Archiv, Signatur,
  Link, Notiz).
- Personen- und Familienformular: Symbol „📎 n“ neben Name, Geburt, Tod, Beruf bzw. Heirat, Ende
  und „allgemein“ am Kopf; Klick klappt `CitationList` auf.
- vitest für reine Logik (z. B. Zählung, Filter der Quellensuche); Browser-Prüfung.

### D – Übersicht „Quellen“

- Menüpunkt „Quellen“ unter Bearbeiten (`Sidebar.svelte`, `lib/icons.ts`), Panel
  `SourcesPanel.svelte`: Liste mit Suche, bearbeiten, „verwendet bei …“ mit Sprung zur
  Person/Familie, löschen nur unbenutzt.
- Link nur bei `http(s)` anklickbar, öffnet im Standard-Browser (im Programmfenster über den
  vorhandenen Weg für externe Links).

### E – GEDCOM

- Export (`gedcom_export.py`): `0 @S1@ SOUR` mit `TITL`, `AUTH`, `NOTE`, `REPO @R1@` + `CALN`;
  `0 @R1@ REPO` / `1 NAME` je Archiv; Belege unter `NAME`/`BIRT`/`DEAT`/`OCCU`/`MARR`/`DIV`
  (bzw. dem Ende-Ereignis wie bisher) bzw. direkt am Datensatz (`general`) als `SOUR @S1@` +
  `PAGE` + `NOTE`; URL als `WWW` (7.0) bzw. `NOTE` (5.5.1). Scans als `OBJE` nur mit
  „Fotos mitgeben“ (ins Archiv). Anonymisierte Lebende: keine Belege.
- Import (`gedcom_import.py`): `SOUR`-Datensätze → Quellen; Belege an den bekannten Stellen →
  `citation` mit `PAGE`/`NOTE`; Text-Quelle (`SOUR text` ohne Verweis) → Quelle mit diesem Titel
  (gleiche Texte → eine Quelle); `OBJE` unter Beleg → Scan, wenn Datei verfügbar. Was nicht passt,
  bleibt wie bisher in den Anmerkungen. Fehlender Verweis → Hinweis im Importbericht.
- Tests: Rundreise 5.5.1 und 7.0 (Quellen, Fundstellen, Archive, Scans im ZIP), Torture-Test-
  Dateien weiter lauffähig, lange/viele Quellen (Laufzeit linear).
- Umsetzung E: Link als `1 _SB_URL` am SOUR-Datensatz (beide Versionen kennen dort kein
  Linkfeld; beim Import auch `WWW`). Fehlt die belegte Angabe in der Datei (z. B. Beruf-Beleg ohne
  Beruf), steht der Beleg am Datensatz mit `2 _SB_FACT <angabe>`; „verstorben“ ohne Datum hängt
  am vorhandenen `1 DEAT Y`. 7.0 `SOUR @VOID@` bleibt wie bisher eine Zeile „Quelle: …“.
  Längen > 300 Zeichen werden gekürzt, der volle Text kommt in die Notiz. Importbericht nennt
  Quellen, Belege, Scans; der Foto-Zähler beim Export zählt Scans nicht mit.

### F – Doku

- `docs/anleitung.md`: Abschnitt „Quellen und Belege“.
- `docs/design.md`: Datenmodell und Entscheidungen.
- `ROADMAP.md`: Quellenverwaltung abhaken; Plan 17 (dynamische Karten) und Hochzeitsdatum
  nachtragen; Abschnitt „Version 1“ (Phase 5, dann Phase 4).

## Sicherheit

- **Neuer Upload-Weg (Scans):** derselbe geprüfte Weg wie Fotos – Format am Inhalt erkannt,
  Größen- und Pixelgrenze schon beim Lesen, neu kodiert ohne Metadaten, Dateinamen nur aus
  festem Muster, nie aus Eingaben.
- **URL-Feld:** nur `http://`/`https://` gespeichert; Anzeige als Link nur dann, Öffnen außerhalb
  der App. Kein `javascript:`/`file:`.
- **GEDCOM-Import:** keine neuen Regex; Werte auf Feldlängen gekürzt; Verweise über Dict-Lookup;
  Lasttest mit vielen Quellen.
- **Sicherungen:** erwartete Struktur erweitert; Trigger/Views weiterhin abgelehnt.
- **Zugriff:** alle neuen Endpunkte hinter Sitzungsgeheimnis und Pflicht-Header (bestehende
  Middleware).
