# Plan 8: Sicherung wiederherstellen per Knopf

> **Für ausführende Agenten:** Schritt für Schritt umsetzen (TDD), nach jedem Schritt Kontrollpunkt
> mit dem Nutzer. **Commits und Pushes nur nach Freigabe** (CLAUDE.md). Browser-Prüfungen nur auf
> einer **Datenkopie** (launch-Eintrag `backend-test`), nie auf den echten Daten.

**Ziel:** Eine Sicherung aus der App heraus wiederherstellen – aus `data/backups` oder von einer
anderen Datei (USB-Stick, Cloud) – sicher, vollständig oder gar nicht, und selbst wieder
rückgängig zu machen. Dazu alte Sicherungen im selben Panel löschen.

**Architektur:** Austausch im laufenden Betrieb. Alles wird in einem Arbeitsordner unter `data/`
vorbereitet und geprüft; erst danach werden Fotos (Ordner umbenennen) und Datenbank (SQLite-
Backup-API **in** die geöffnete Datenbank – kein Dateitausch, keine Windows-Sperren) getauscht,
mit Rücksprung bei Fehlern. Neues Modul `backend/stammbaum/services/restore.py`, Endpunkte in
`backend/stammbaum/api/backups.py`, Oberfläche `RestorePanel.svelte` + `lib/backups.ts`.

**Technik:** FastAPI, SQLite (`sqlite3`), Alembic, `zipfile`; Svelte 5, vitest, pytest.

---

## Entscheidungen des Nutzers (2026-11-12)

- **Quelle:** Liste der Sicherungen aus `data/backups` **und** „Andere Datei wählen …“.
- **Aufräumen:** „Löschen“-Knopf je Eintrag mit Rückfrage; **nie automatisch**.
- **Mechanik:** Austausch im laufenden Betrieb (kein Neustart), Entwurf freigegeben.

## Risiken und wie der Entwurf sie abfängt

| Risiko | Abwehr |
|---|---|
| Sicherung aus älterer Programmversion | Kopie im Arbeitsordner vor dem Tausch auf `head` migrieren |
| Sicherung aus **neuerer** Version | Revision unbekannt → ablehnen mit Meldung |
| Zip-Slip (`../`, absolute Pfade), Zip-Bombe | solche Einträge → ablehnen; Summe entpackt > 2 GB → ablehnen; nur bekannte Fotonamen übernehmen, Rest ignorieren |
| Keine/fremde/kaputte Datenbank | `PRAGMA integrity_check`, Tabellen `person`, `family`, `alembic_version` nötig |
| Halb wiederhergestellt | Reihenfolge: prüfen → migrieren → Sicherheitskopie → Fotos tauschen → DB kopieren; scheitert die DB, kommt der alte Foto-Ordner zurück |
| Geöffnete DB unter Windows | kein Dateitausch: SQLite-Backup-API kopiert in die offene DB, danach `engine.dispose()` |
| Versehentliches Wiederherstellen | Rückfrage mit Datum; vorher automatisch `…-vor-wiederherstellen.zip` |
| Veralteter Zustand im Browser | nach Erfolg komplettes Neuladen der Seite |
| Pfadmanipulation beim Namen | Name nur nach Muster `^stammbaum-\d{8}-\d{6}(-[a-z]+(-[a-z]+)*)?\.zip$`, nur in `data/backups` |

**Bewusst nicht:** automatisches Aufräumen, Sperre während des Wiederherstellens (Einzelnutzer),
alte `.db`-Sicherungen aus Plan 1 (werden nicht gelistet).

---

## Schritte

1. [x] Sicherungen mit Anlass im Namen + Liste (Backend)
2. [x] Wiederherstellen, Teil 1: Prüfen und Entpacken (Backend)
3. [x] Wiederherstellen, Teil 2: Migrieren, Sicherheitskopie, Tausch mit Rücksprung (Backend)
4. [x] Endpunkte: Liste, Wiederherstellen (Name / Hochladen), Löschen
5. [x] Oberfläche: `lib/backups.ts`, `RestorePanel`, Werkzeugleiste, Browser-Prüfung
6. [x] Doku: Anleitung (Wiederherstellen per Knopf), README, ROADMAP, Abweichungen

---

## Schritt 1: Anlass im Namen + Liste

**Dateien:** `services/backup.py`, `api/persons.py` (Löschen), `api/files.py` (manuell),
Tests `tests/test_backup.py`.

- `create_backup(..., reason: str | None = None)` → `stammbaum-<stamp>.zip` bzw.
  `stammbaum-<stamp>-<reason>.zip`; Anlässe: `vor-loeschen`, `vor-wiederherstellen`.
- Gleicher Zeitstempel zweimal in einer Sekunde → nicht überschreiben (Zähler `-2` o. Ä. oder
  Fehler) – Test.
- `list_backups(backup_dir) -> list[BackupInfo]` (name, created, reason, size, persons | None),
  neueste zuerst, nur `.zip` nach Muster. `persons` aus der DB im ZIP (in Arbeitsdatei entpacken,
  `SELECT count(*) FROM person`); unlesbar → `None`.
- Tests: Namen mit/ohne Anlass, Liste sortiert, fremde Dateien ignoriert, beschädigte Sicherung
  → `persons None`, Personenzahl stimmt.

## Schritt 2: Prüfen und Entpacken

**Dateien:** neu `services/restore.py`, `tests/test_restore.py`.

- `prepare_restore(zip_path, work_dir) -> Path` (entpackte, geprüfte DB; Fotos in
  `work_dir/photos`). Wirft `DomainError` mit verständlicher Meldung.
- Tests (je eigener Fall): kein ZIP; ZIP ohne `stammbaum.db`; Eintrag mit `../`; absoluter Pfad;
  entpackte Größe über Grenze (Grenze für den Test klein patchen); fremde SQLite-DB ohne
  Stammbaum-Tabellen; kaputte DB-Datei; unbekannte Dateien werden ignoriert, gültige Foto-,
  Vorschau- und Hintergrundnamen übernommen.

## Schritt 3: Migrieren, Sicherheitskopie, Tausch

- `restore_backup(engine, settings, zip_path) -> str` (Name der Sicherheitskopie).
- Ablauf wie in der Tabelle; Arbeitsordner `data/restore-<token>` (gleiches Laufwerk → Umbenennen
  ist atomar); am Ende immer aufräumen.
- Revisionsprüfung: Revision der Sicherung muss in den Alembic-Skripten existieren, sonst
  „Die Sicherung stammt aus einer neueren Programmversion“.
- Tests: Hin und zurück (Sicherung → Daten ändern, Foto ersetzen → wiederherstellen → Daten und
  Fotos wie vorher); Sicherheitskopie angelegt und enthält den Stand davor; ältere Revision wird
  migriert (Test-DB per `alembic downgrade` erzeugen); neuere Revision abgelehnt, nichts verändert;
  DB-Schritt schlägt fehl (monkeypatch) → Fotos und Daten unverändert, Arbeitsordner weg.

## Schritt 4: Endpunkte

**Dateien:** neu `api/backups.py`, Einbindung in `main.py`, `tests/test_api_backups.py`.

- `GET /api/backups` → Liste.
- `POST /api/backups/{name}/restore` → `{ safety_backup }`.
- `POST /api/backups/restore` (Rohdaten-Upload wie Fotos, gestreamt, Grenze 1 GB, in
  Arbeitsdatei) → `{ safety_backup }`.
- `DELETE /api/backups/{name}` → 204.
- Tests: ungültige Namen (`..`, fremde Endung, nicht vorhanden) → 404/422; Upload zu groß → 413;
  Löschen entfernt Datei; Origin-Schutz greift auch hier (bestehende Middleware).

## Schritt 5: Oberfläche

**Dateien:** neu `lib/backups.ts` (+ Test), `components/RestorePanel.svelte`; ändern
`Toolbar.svelte`, `App.svelte`, `lib/api/client.ts`, `lib/labels.de.ts`.

- `lib/backups.ts`: Anzeige je Eintrag (Datum aus Name „12.11.2026 17:49“, Anlass „manuell /
  vor Löschen / vor Wiederherstellen“, Größe „3,3 MB“, Personen oder „beschädigt“) – vitest.
- Werkzeugleiste: „Wiederherstellen …“ neben „Sicherung erstellen“ → Panel in der Seitenleiste.
- Panel: Liste mit „Wiederherstellen“ / „Löschen“ je Eintrag, „Andere Datei wählen …“
  (`<input type=file accept=".zip">`), Rückfragen, während des Vorgangs Knöpfe gesperrt.
- Nach Erfolg: Meldung mit Name der Sicherheitskopie, dann `location.reload()`.
- Browser-Prüfung auf Datenkopie: Liste, Wiederherstellen aus Liste, Rückweg über die
  Sicherheitskopie, ungültige Datei hochladen (Meldung), Löschen.

## Schritt 6: Doku

- `docs/anleitung.md`: Abschnitt „Sicherung und Wiederherstellung“ auf den Knopf umstellen
  (Handanleitung als Notweg behalten, z. B. wenn die App nicht mehr startet).
- `README.md`: Abschnitt „Daten und Sicherung“.
- `ROADMAP.md`: Punkt abhaken. Abweichungen unten festhalten.

---

## Abweichungen

- **Schritt 1:** Zusätzlich behoben: Zwei Sicherungen in derselben Sekunde überschrieben sich
  bisher (z. B. zwei schnelle Löschvorgänge). Jetzt Zähler `-2`, `-3` im Namen, Liste sortiert
  nach Zeit und Zähler. Auch `seed --reset` sichert mit Anlass (`vor-zuruecksetzen`).
- **Schritt 3:** Auch das Einsetzen des neuen Foto-Ordners liegt im abgesicherten Block. Sonst
  hätte ein Fehler dort (z. B. Datei in Benutzung) den alten Foto-Ordner beim Aufräumen
  **gelöscht**. Eigener Test. `db/migrate.py` hat dafür `alembic_config()` und
  `known_revisions()` bekommen.
- **Sicherheitsprüfung nach Schritt 4 (Commit 49377f9):** Eine präparierte Sicherung hätte
  Trigger, Views oder zusätzliche Tabellen/Spalten mitbringen können – die Backup-API kopiert
  das Schema 1:1 in die laufende Datenbank. Jetzt muss die migrierte Kopie **genau dieselben
  Schema-Objekte und Spalten** haben wie die laufende Datenbank, sonst Ablehnung (vor der
  Sicherheitskopie, nichts verändert). Die fremde DB wird mit `trusted_schema = OFF` gelesen.
  4 Tests (Trigger, View, Tabelle, Spalte).
- **Schritt 5:** API-Aufrufe in eigenem Modul `lib/api/backups.ts`. Browser-Prüfung auf der
  Datenkopie: Liste (Datum, Anlass, Personen, Größe), Wiederherstellen aus der Liste (21 → 22
  Personen, Sicherheitskopie mit 21 erscheint, Seite neu geladen, Fotos erreichbar), ungültige
  Datei hochgeladen (Meldung „kein ZIP-Archiv“, Daten unverändert), Sicherung gelöscht. Einziger
  Konsoleneintrag: die erwartete 422-Antwort auf die ungültige Datei.
- **Schritt 6:** Anleitung zusätzlich um eine Zeile in der Werkzeugleisten-Tabelle ergänzt;
  Hinweis aufgenommen, dass die App Sicherungen nie selbst löscht. Plan 8 abgeschlossen.
