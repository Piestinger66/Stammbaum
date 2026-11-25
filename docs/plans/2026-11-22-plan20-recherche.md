# Plan 20: Rechercheaufgaben (Phase 5, Teil 3)

Stand: 2026-11-25 · **FERTIG** (Tranchen A–F; 870 pytest, 287 vitest) · Tranche A umgesetzt (Datenmodell, Migration `7d2e4f1a9c35`, `/api/research`) ·
Tranche B umgesetzt (Abschnitt „Recherche“ im Personenformular; Zahl offener Aufgaben wird wie
bei den Belegen direkt in die Baumdaten übernommen statt den Baum neu zu laden – sonst gingen
ungespeicherte Eingaben verloren; angefangene Aufgaben zählen für die Abfrage „ungespeichert“) · Tranche C umgesetzt (Übersicht
„Recherche“; Aufgabenzeile `TaskItem` und Eingabekasten `TaskEditor` gemeinsam für Formular und
Übersicht) · Tranche D umgesetzt (Kartenzeichen als Kapsel auf der Oberkante, links vom
Platz des Klapp-Schalters; Schalter in „Darstellung“ gilt je Stammbaum) · Tranche E umgesetzt
(GEDCOM: erledigt als `_SB_DONE JJJJ-MM-TT` bzw. `_SB_DONE Y` ohne Datum; unlesbares Datum meldet
der Bericht unter „Probleme“; überlanger Titel/„wo suchen“ gekürzt, voller Text in der Notiz) · Tranche F umgesetzt (Anleitung „Recherche“, design.md, ROADMAP)
· Sicherheitsprüfung 2026-11-25 ohne Befund (Nebenbefund, schon vor Plan 20 überall: Ids über
2^63 in Pfad oder Body führten zu einem unbehandelten OverflowError → Antwort 500; behoben:
zentrale Behandlung in `main.py` → 422 `number_too_large`, Test `test_big_numbers.py`)

**Ziel:** Festhalten, was noch herauszufinden ist – je Person oder für den ganzen Stammbaum –,
mit Status, Priorität und „wo suchen“; offene Aufgaben auf einen Blick in der Übersicht und auf
der Karte.

**Einordnung:** Version 1 = Phase 5 (Quellen ✓ → Orte ✓ → **Recherche** → KI-Hintergrundbilder),
danach Phase 4. Siehe ROADMAP.

**Technik:** wie Plan 18/19 – FastAPI + SQLAlchemy + Alembic, Svelte 5 + TypeScript. Tests:
`backend/.venv/Scripts/python.exe -m pytest`, `npx vitest run`, `npm run check` (in `frontend`).

---

## Entscheidungen (Nutzerwahl 2026-11-22)

1. **Zuordnung:** Aufgabe gehört zu einer Person **oder** ist allgemein (ganzer Stammbaum).
   Keine Aufgaben an Familien.
2. **Felder „mittel“:** was ist zu tun (Pflicht), offen/erledigt, wo suchen, Priorität
   (hoch/normal/niedrig), Notiz/Ergebnis.
3. **Anzeige:** Abschnitt „Recherche“ im Personenformular + Übersicht „Recherche“ in der
   Seitenleiste + Kartenzeichen „🔍 n“ bei offenen Aufgaben (in „Darstellung“ abschaltbar).
4. **GEDCOM:** eigenes Kennzeichen für die Rundreise; andere Programme übergehen es.
5. **Umsetzung Weg A:** eigene Tabelle mit eigener Schnittstelle (nicht in den Anmerkungen).

Festgelegt im Entwurf (vom Nutzer mit dem Entwurf bestätigt):
- Person gelöscht → ihre Aufgaben mit (CASCADE; vorher entsteht ohnehin eine Sicherung).
- „erledigt am“ setzt das Programm beim Abhaken; Wieder-Öffnen löscht es.
- Kartenzeichen ändert die Kartenhöhe nicht und fehlt im Bild-Export.
- Anonymisierter GEDCOM-Export: keine Aufgaben von Lebenden und **keine allgemeinen Aufgaben**
  (Freitext könnte Lebende nennen – wie bei den Quellen).

Nicht in Version 1: Aufgaben an Familien, weitere Status (in Arbeit, wartet), Fälligkeitsdatum,
Verweis auf Quellen, Erinnerungen.

## Datenmodell

```
research_task  id, person_id → person (CASCADE, NULL = allgemein), title (Pflicht, ≤ 300),
               done (bool, Vorgabe false), done_at (Datum, NULL), location (≤ 300, „wo suchen“),
               priority ('high' | 'normal' | 'low', Vorgabe 'normal'), note (≤ 5000),
               created_at (Zeitpunkt, vom Programm gesetzt)
               CHECK priority IN (…); Index auf person_id
```

Sortierung überall: offen vor erledigt, dann Priorität (hoch → niedrig), dann `created_at`, `id`.

## Schnittstelle

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/research` | alle Aufgaben (sortiert) inkl. `person_name`; Filter `?open=true` |
| GET | `/api/persons/{id}/research` | Aufgaben einer Person |
| POST | `/api/research` | anlegen (`person_id` oder null, `title`, `location`, `priority`, `note`, `done`) |
| PUT/DELETE | `/api/research/{id}` | ändern/löschen; `done` false→true setzt `done_at` = heute, true→false löscht es |

`GET /api/tree` liefert je Person `open_tasks: n` (eine Abfrage mit GROUP BY, wie
`citation_counts`) – damit zeichnet die Karte das Zeichen ohne Zusatzabfrage.

## Tranchen (je ein Commit)

### A – Datenmodell und Schnittstelle

- `db/models.py`: `ResearchTask`; Migration `<rev>_research.py` (Tabelle anlegen/löschen).
- `schemas.py`: `ResearchTaskIn/Out`, `Priority`; Längen über `ShortText`/`LongText`,
  leere Texte → None.
- `services/research.py`: CRUD, Sortierung, `open_counts(session)`; `api/research.py`, in
  `main.py` einbinden; `api/tree.py` + `PersonOut.open_tasks`.
- `restore.py` braucht nichts (Struktur aus den Migrationen) – im Test bestätigen.
- Tests (`test_research.py`, `test_migrations.py`): anlegen an Person / allgemein; Titel Pflicht,
  Längen, falsche Priorität → 422; unbekannte Person → 422; Abhaken setzt/löscht `done_at`;
  Sortierung; Filter offen; `open_tasks` im Baum (erledigte zählen nicht); Person löschen →
  Aufgaben weg, allgemeine bleiben; Migration hoch/runter; Schutz der Schnittstelle (ohne
  Sitzung/Header abgelehnt).

### B – Abschnitt „Recherche“ im Personenformular

- `lib/api/research.ts`, Typen in `lib/types.ts`, Hilfen in `lib/research.ts` (Sortierung,
  Prioritätstexte; + vitest).
- `components/ResearchList.svelte`: Liste mit Häkchen, Titel, Priorität, „wo suchen“; Klick
  klappt Notiz/Bearbeiten auf; „+ Aufgabe“ mit kleinem Eingabeformular; sofort gespeichert
  (wie `FactCitations`); bei neuer Person Hinweis „nach dem ersten Speichern“.
- Einbau in `PersonForm.svelte` unter den Belegen; nach Änderungen Baum neu laden (Kartenzeichen).
- Im Browser prüfen (Anlegen, Abhaken, Bearbeiten, Löschen, Enter speichert nicht das Formular).

### C – Übersicht „Recherche“ in der Seitenleiste

- `components/ResearchPanel.svelte` (Muster `PlacesPanel`), Menüpunkt „Recherche“ unter
  *Bearbeiten* nach „Orte“, Icon `research` (Lupe).
- Oben allgemeine Aufgaben, darunter je Person (Name anklickbar → Person). Filter: nur offene
  (Vorgabe) / alle, Priorität, Suche über Titel, „wo suchen“, Notiz und Personenname.
- Allgemeine Aufgabe anlegen; jede Aufgabe abhaken, bearbeiten, löschen (Rückfrage).
- Im Browser prüfen.

### D – Kartenzeichen und Schalter

- `PersonCard.svelte`: bei `open_tasks > 0` oben rechts „🔍 n“ (Klasse `research`, `title`
  „n offene Rechercheaufgaben“); Kartenhöhe unverändert (`lib/tree/cardContent.ts` prüfen,
  dass kein Inhalt überdeckt wird).
- Schalter in „Darstellung“: „Rechercheaufgaben auf Karten zeigen“ (Vorgabe an); gespeichert in
  den Einstellungen (`Appearance.show_research`, Backend-Schema + Standard true).
- `lib/export/image.ts`: `.research` in `REMOVE`.
- vitest (Bild-Export entfernt das Zeichen; Einstellung Standard an), Browser prüfen.

### E – GEDCOM

- Export (5.5.1 und 7.0 gleich): unter INDI je Aufgabe
  `1 _SB_TASK <Titel>` mit `2 _SB_PRIO high|low` (normal weggelassen), `2 _SB_DONE <Datum>`
  (nur erledigt), `2 _SB_WHERE <wo suchen>`, `2 NOTE <Notiz>`; allgemeine Aufgaben als eigene
  Datensätze `0 @T1@ _SB_TASK <Titel>` mit denselben Unterzeilen. Anonymisiert: weder Aufgaben
  Lebender noch allgemeine Aufgaben.
- Import: dieselben Zeilen zurück in Aufgaben; unbekannte Priorität → normal; unlesbares Datum
  → erledigt ohne Datum; Titel leer → übersprungen + Bericht; Bericht zählt übernommene Aufgaben.
- Tests: Rundreise 5.5.1/7.0 (Person + allgemein, offen/erledigt, alle Felder), anonymisierter
  Export ohne Aufgaben, fremde Datei mit kaputten Werten, große Datei bleibt linear.

### F – Doku und Abschluss

- `docs/anleitung.md` (Abschnitt „Recherche“, Seitenleiste, Darstellung, GEDCOM, Sicherung),
  `docs/design.md`, ROADMAP-Haken.
- `/security-review` über die Änderungen anbieten.

## Sicherheit

Nach `~/.claude/memory/domain/sicheres-programmieren.md`:

- **Lokale API (Punkt 1):** neue Router unter `/api` laufen durch Sitzungsgeheimnis, Pflicht-Header
  und Origin-Prüfung – keine Ausnahme; je Router ein Test, dass Anfragen ohne Sitzung/Header
  scheitern.
- **Parser (Punkt 2):** GEDCOM-Kennzeichen nur über die vorhandene Knotenstruktur und
  `str`-Methoden lesen, kein neuer Regex; Längen beim Import auf die Feldgrenzen kürzen; Lasttest
  mit vielen Aufgaben.
- **Fremde DB/Sicherung (Punkt 3):** neue Tabelle entsteht aus der Migration – die
  Strukturprüfung beim Wiederherstellen deckt sie ab; Test mit Sicherung von vor Plan 20.
- **Datenschutz:** anonymisierter Export ohne Aufgaben Lebender und ohne allgemeine Aufgaben;
  Test dafür.
- **Ausgabe:** Aufgabentexte nur als Text rendern (kein `{@html}`); Tooltip über `title`.
