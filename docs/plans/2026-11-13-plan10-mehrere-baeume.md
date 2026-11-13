# Plan 10: Mehrere Stammbäume (FERTIG 2026-11-13)

> **Für ausführende Agenten:** Schritt für Schritt umsetzen (TDD), nach jedem Schritt Kontrollpunkt
> mit dem Nutzer. **Commits und Pushes nur nach Freigabe** (CLAUDE.md). Browser-Prüfungen nur auf
> einer **Datenkopie** (launch-Eintrag `backend-test`), nie auf den echten Daten. Der Umzug der
> echten Daten (Schritt 2) läuft erst, wenn der Nutzer das Programm nach Abschluss startet.

**Ziel:** Mehrere völlig getrennte Stammbäume (z. B. „Meine Familie“, „Testfamilie“) mit Wechsel
per Menü, neu anlegen (leer oder aus Sicherung), umbenennen und löschen.

**Architektur:** Je Baum ein eigener Ordner `data/baeume/<name-kennung>/` mit genau dem, was heute
direkt in `data/` liegt (Datenbank, Fotos, Sicherungen). Ein `TreeManager` in `app.state` hält den
geöffneten Baum als unveränderlichen `Workspace` (Pfade + Engine + Sessionmaker) und tauscht ihn
im laufenden Betrieb aus – erst nachdem der neue Baum vollständig geöffnet ist. Sicherung,
Wiederherstellen, Migration und Fotos arbeiten unverändert je Ordner. Das Frontend lädt nach
jedem Wechsel neu.

**Technik:** FastAPI, SQLAlchemy, Alembic, pytest, `send2trash` (neu); Svelte 5, vitest.

---

## Entscheidungen des Nutzers (2026-11-13)

- **Völlig getrennt:** keine gemeinsamen Personen zwischen Bäumen.
- **Start:** der zuletzt geöffnete Baum. Deshalb ist der **Baumname immer sichtbar** (oben links,
  Fenstertitel, Browser-Tab).
- **Löschen:** erst ZIP-Sicherung nach `data/geloeschte-baeume/`, dann Ordner in den
  **Windows-Papierkorb**; Bestätigung durch Eintippen des Namens. Nur nicht geöffnete Bäume.
- **Neu:** leer oder „Aus Sicherung anlegen“ (ZIP). „Testfamilie laden“ folgt mit Wunschliste 4.
- **Weg A:** Ordner je Baum, Wechsel live (nicht: eine DB mit Baum-Spalte; nicht: Neustart).
- **Ablage:** Ordnername = lesbarer Teil + Zufallskennung; **Umbenennen ändert nur `baum.json`**.
  Erster Baum heißt „Mein Stammbaum“. Einmaliger Umzug mit Sicherung vorab.
- **Darstellung/Farben gelten je Baum** (liegen in der Datenbank) – so gewollt.
- **Papierkorb per `send2trash`** (kein eigener ctypes-Aufruf).

## Ablage (verbindlich)

```
data/                          ← Wurzel (STAMMBAUM_DATA_DIR), übergreifend:
├── stammbaum.lock             Doppelstart-Schutz – weiter EIN laufendes Programm
├── logs/
├── programm.json              {"zuletzt": "<baum-id>"}
├── geloeschte-baeume/         ZIP-Sicherungen gelöschter Bäume
└── baeume/
    └── mein-stammbaum-3f9a/   ← Baum-ID = Ordnername
        ├── baum.json          {"name": "Mein Stammbaum"}
        ├── stammbaum.db
        ├── photos/
        └── backups/
```

- **Baum-ID** = Ordnername: `slug(name)[:30]` + `-` + 4 Hex-Zeichen (`secrets.token_hex(2)`);
  `slug`: klein, Umlaute → ae/oe/ue/ss, alles außer `a-z0-9` → `-`, leer → `baum`.
  Gültige ID (gegen Pfad-Tricks in der API): Regex `^[a-z0-9-]{1,40}$` **und** Ordner existiert
  unter `baeume/`.
- **Baumliste** = Unterordner von `baeume/` mit lesbarer `baum.json`; sortiert nach Name
  (casefold). Kaputte/fehlende `baum.json` → Ordner wird übersprungen (Log-Warnung).
- **Name:** getrimmt, 1–60 Zeichen, eindeutig ohne Groß-/Kleinschreibung.
- **Zuletzt geöffnet:** fehlt `programm.json` oder zeigt ins Leere → erster Baum der Liste; gibt es
  keinen → leerer Baum „Mein Stammbaum“ wird angelegt. Schreiben atomar (temp-Datei + `replace`).

---

## Schritte

1. [x] Ordnerverwaltung `trees.py` (rein, ohne Web/DB)
2. [x] Einmaliger Umzug der alten Ablage
3. [x] `Workspace` + `TreeManager`, alle Zugriffe umstellen
4. [x] Endpunkte `/api/trees` (Liste, Neu, Umbenennen, Öffnen)
5. [x] Aus Sicherung anlegen; Löschen mit Sicherung + Papierkorb
6. [x] Oberfläche: Baum-Menü, Titel, Dialoge, Browser-Prüfung
7. [x] Doku: Anleitung, README, design.md, ROADMAP, Abweichungen

---

## Schritt 1: Ordnerverwaltung

**Dateien:** neu `backend/stammbaum/trees.py`, neu `backend/tests/test_trees.py`;
`backend/stammbaum/config.py` (neue Klasse `TreePaths`).

- `TreePaths(dir: Path)` (frozen dataclass) mit denselben Eigenschaften, die heute `Settings` für
  einen Baum liefert: `data_dir` (= dir), `db_path`, `db_url`, `backup_dir`, `photo_dir`. So
  bleiben `create_backup`, `restore_backup`, `seed` usw. inhaltlich unverändert.
  `Settings` bleibt die **Wurzel** (`data_dir`, `frontend_dir`) und bekommt `trees_dir`,
  `deleted_dir`, `program_file`.
- `trees.py` (nur Dateisystem):
  - `TreeInfo(id, name, path)`
  - `slugify(name) -> str`, `validate_name(name, existing) -> str` (DomainError `invalid_name` /
    `name_taken`)
  - `list_trees(root) -> list[TreeInfo]`
  - `create_tree(root, name) -> TreeInfo` (legt Ordner + `baum.json` an, **keine** DB – die
    entsteht beim Öffnen per Migration)
  - `rename_tree(root, tree_id, name)`, `get_tree(root, tree_id)` (NotFoundError bei ungültiger
    ID)
  - `read_last(root) -> str | None`, `write_last(root, tree_id)`
  - `resolve_start_tree(root) -> TreeInfo` (Regeln siehe „Ablage“)
- Tests: slug inkl. Umlaute/Sonderzeichen/leer; anlegen → Ordner + baum.json; Namen doppelt (auch
  „meine familie“ vs. „Meine Familie“) → Fehler; leer/zu lang → Fehler; umbenennen ändert Ordner
  nicht; ungültige IDs (`..`, `a/b`, `C:`, nicht existent) → NotFoundError; kaputte baum.json wird
  übersprungen; `resolve_start_tree` für: gültig gemerkt, gemerkt aber gelöscht, keine Datei,
  gar kein Baum (legt „Mein Stammbaum“ an).
- Prüfen: `uv run pytest tests/test_trees.py -v` rot → grün, dann ganze Suite.

## Schritt 2: Einmaliger Umzug

**Dateien:** `trees.py` (`migrate_legacy_layout(root)`), `tests/test_trees.py`.

- Erkennung: `root/stammbaum.db` existiert **und** `root/baeume/` enthält keinen Baum.
- Ablauf (jeder Schritt wiederholbar, damit ein Abbruch beim nächsten Start zu Ende läuft):
  1. ZIP-Sicherung der alten Ablage mit Anlass `vor-umzug` nach `root/backups/` (vorhandene
     `create_backup`, Engine nur dafür öffnen und sofort schließen).
  2. Zielordner bestimmen: gibt es schon genau einen Baumordner **ohne** `stammbaum.db` (Abbruch
     nach Schritt 3) → den nehmen, sonst `create_tree(root, "Mein Stammbaum")`.
  3. Verschieben per `Path.rename` (gleiches Laufwerk, kein Kopieren): `stammbaum.db` zuletzt,
     vorher `photos/` und `backups/` (die neue `vor-umzug`-Sicherung wandert mit). Was im Ziel
     schon liegt, wird nicht überschrieben (dann Fehler, nichts gelöscht).
  4. `write_last(root, id)`.
- Aufruf in `create_app` **vor** dem Öffnen des Start-Baums (Schritt 3) – unter dem
  Doppelstart-Schutz, den Launcher/Fenster/Server schon halten.
- Tests: alte Ablage mit DB, Fotos, Sicherungen → alles im Baum, Daten per SQL unverändert
  (Personen- und Familienzahl, `family_child`), Sicherung `vor-umzug` vorhanden; zweiter Aufruf
  tut nichts; Abbruch simuliert (Baumordner existiert, Fotos schon verschoben, DB noch in root) →
  Aufruf vollendet den Umzug; neue Installation ohne alte DB → nichts passiert.

## Schritt 3: `Workspace` + `TreeManager`

**Dateien:** neu `backend/stammbaum/workspace.py`, `main.py`, `api/deps.py`, `api/backups.py`,
`api/files.py`, `api/persons.py`, `api/photos.py`, `api/views.py`, `seed.py`,
`migrations/env.py`, `tests/conftest.py`, neu `tests/test_workspace.py`.

- `Workspace` (frozen): `tree: TreeInfo`, `paths: TreePaths`, `engine`, `sessionmaker`.
  `open_workspace(tree) -> Workspace`: `upgrade_to_head(paths.db_url)`, dann Engine. Scheitert
  die Migration → Engine schließen, Ausnahme weiterreichen.
- `TreeManager(root)`: `current: Workspace` (Property), `switch(tree_id) -> Workspace` unter
  `threading.Lock`: neuen Workspace **vollständig** öffnen; erst dann umsetzen, alten
  `engine.dispose()`, `write_last`. Fehler beim Öffnen → `DomainError("tree_open_failed", …)`,
  alter Baum bleibt offen. `close()` beim Herunterfahren.
- `create_app(settings, save_dialog, set_window_title=None)`: `migrate_legacy_layout`,
  `resolve_start_tree`, `TreeManager` in `app.state.trees`. `set_window_title` (Callback aus
  `window.py`) wird nach Start und jedem Wechsel mit `"<Name> – Stammbaum"` aufgerufen.
- `deps.py`: `get_workspace(request) -> Workspace` (liest `current` **einmal** pro Anfrage),
  `WorkspaceDep`; `get_session` nutzt den Sessionmaker dieses Workspace. So arbeitet eine
  laufende Anfrage mit dem Baum zu Ende, mit dem sie begonnen hat.
- Alle `request.app.state.settings/engine`-Stellen → `ws.paths` / `ws.engine` (Liste: siehe
  `grep -rn "app.state" backend/stammbaum/api`). Upload-Temp-Datei in `api/backups.py` in den
  Baumordner (wie heute `data_dir`).
- `seed.py` und Alembic-CLI (`migrations/env.py` ohne URL): arbeiten auf dem **zuletzt geöffneten
  Baum** (`resolve_start_tree` nach `migrate_legacy_layout`); `seed` gibt den Baumnamen aus.
- `conftest.py`: `settings` = Wurzel `tmp_path`; Fixture `tree_paths` = Pfade des Start-Baums;
  `session`-Fixture nutzt `tree_paths`; `client`-Teardown `app.state.trees.close()`.
  Bestehende Tests, die `settings.photo_dir/backup_dir` lesen, auf `tree_paths` umstellen.
- Tests (`test_workspace.py`): Wechsel → neue Person landet im neuen Baum, im alten nicht
  (direkt per SQL beider DBs geprüft); Zurückwechseln zeigt alte Daten; Wechsel zu kaputter DB
  (Datei mit Müll) → Fehler, alter Baum bleibt, `programm.json` unverändert; Fotos landen im
  Fotoordner des aktuellen Baums; `set_window_title` wird mit neuem Namen aufgerufen.
- Prüfen: ganze Suite grün (heute 285).

## Schritt 4: Endpunkte `/api/trees`

**Dateien:** neu `backend/stammbaum/api/trees.py`, `schemas.py` (`TreeOut{id, name, current}`,
`TreeNameIn{name}`), `main.py`, neu `tests/test_api_trees.py`.

| Aufruf | Antwort |
|---|---|
| `GET /api/trees` | `list[TreeOut]` |
| `POST /api/trees` `{name}` | 201 `TreeOut` (nicht geöffnet) |
| `PUT /api/trees/{id}` `{name}` | `TreeOut`; ist er geöffnet → Fenstertitel nachziehen |
| `POST /api/trees/{id}/open` | `TreeOut` (jetzt `current`) |

- Fehler: ungültige ID → 404; Name leer/zu lang/vergeben → 422 mit Code; Öffnen scheitert → 422
  `tree_open_failed`.
- Tests: Liste mit Start-Baum; Neu + Öffnen + Liste; doppelter Name; Umbenennen;
  `../x` und `%2e%2e` als ID → 404; nach Öffnen liefern `/api/persons` die Daten des neuen Baums.

## Schritt 5: Aus Sicherung anlegen; Löschen

**Dateien:** `api/trees.py`, `trees.py` (`delete_tree`), `services/restore.py` (gemeinsame
Prüfkette herauslösen), `pyproject.toml` (`send2trash`), Tests in `test_api_trees.py`,
`test_trees.py`.

- **Aus Sicherung:** `POST /api/trees/from-backup` (multipart: `file`, `name`). Name prüfen →
  neuen Baumordner anlegen → bestehende Kette aus `restore.py` **wiederverwenden**
  (`prepare_restore` → `_check_revision` → `upgrade_to_head` → Strukturvergleich gegen eine frisch
  migrierte leere DB) → `stammbaum.db` und `photos/` in den Baumordner verschieben. Dafür in
  `restore.py` eine Funktion `prepare_checked_copy(zip, work_dir, reference_engine)` herauslösen,
  die `restore_backup` ebenfalls nutzt (keine Doppelung). Jeder Fehler → Baumordner und
  Arbeitsordner wieder weg, 422 mit der vorhandenen Meldung.
- **Löschen:** `DELETE /api/trees/{id}` mit Körper `{name}`:
  geöffneter Baum → 422 `tree_is_open`; Name stimmt nicht (exakt nach trim) → 422
  `name_mismatch`; sonst ZIP nach `geloeschte-baeume/` (Dateiname
  `<id>-<zeitstempel>.zip`, über `create_backup` mit eigener Engine, danach `dispose`), dann
  `send2trash(ordner)`. Scheitert der Papierkorb → 422 `trash_failed` mit Ordnerpfad, Ordner
  bleibt, Sicherung bleibt.
- Tests: Anlegen aus echter Test-Sicherung → Personen da, Fotos da; kaputtes ZIP / neuere
  Version → 422, kein Baumordner übrig; Löschen: Sicherung entsteht, `send2trash` per
  `monkeypatch` ersetzt (kein echter Papierkorb in Tests) und mit dem Ordner aufgerufen; geöffnet
  → 422; falscher Name → 422; Papierkorb-Fehler → 422, Ordner noch da; danach erscheint der Baum
  nicht mehr in der Liste.

## Schritt 6: Oberfläche

**Dateien:** neu `frontend/src/lib/api/trees.ts`, neu `frontend/src/lib/trees.ts` (+ Test),
neu `frontend/src/components/TreeMenu.svelte`, neu `frontend/src/components/TreeDialog.svelte`,
`Toolbar.svelte` (statt `<h1>{L.appTitle}</h1>`), `App.svelte`, `labels.de.ts`,
`backend/stammbaum/window.py`.

- `TreeMenu`: Knopf „<Baumname> ▾“; Liste (aktueller mit ✓, Klick = `open` + `location.reload()`),
  Trenner, „Neuer Stammbaum …“, „Aus Sicherung anlegen …“, „Umbenennen …“, „Stammbaum löschen …“.
  Schließt bei Escape/Klick daneben.
- `TreeDialog` (eine Komponente, Modus `new | backup | rename | delete`): Namensfeld mit
  Prüfung vor dem Senden (`lib/trees.ts`: `checkTreeName(name, existing)` – gleiche Regeln wie
  Backend, Backend bleibt maßgeblich); `backup` zusätzlich Dateiauswahl; `delete` = Auswahl nur
  nicht geöffneter Bäume, Hinweistext (Sicherung in `geloeschte-baeume`, Ordner im Papierkorb),
  Knopf erst aktiv, wenn der eingetippte Name passt. Neu/aus Sicherung → danach öffnen + neu laden.
- `document.title = "<Name> – Stammbaum"` beim Laden; `window.py` übergibt
  `set_window_title=lambda t: window.set_title(t)` (pywebview 6: prüfen, ob `window.title = t`
  die bevorzugte Form ist).
- vitest: `checkTreeName` (leer, Leerzeichen, zu lang, doppelt in anderer Schreibweise, eigener
  Name beim Umbenennen erlaubt).
- **Browser-Prüfung auf Datenkopie** mit **alter Ablage** (Kopie wie heute: `stammbaum.db` +
  `photos` direkt im Testordner) → Umzug passiert, Baum unverändert sichtbar (Linien!), dann:
  neuer Baum, Person anlegen, zurückwechseln, Person nicht im ersten Baum; umbenennen; aus
  Sicherung anlegen; löschen (Papierkorb prüfen); Neustart öffnet zuletzt geöffneten Baum.
  `npm run check`, `npm test`, `npm run build`.

## Schritt 7: Doku

**Dateien:** `docs/anleitung.md` (neues Kapitel „Mehrere Stammbäume“, Werkzeugleisten-Tabelle,
„Sicherung“ – Sicherungen gelten je Baum; Notweg von Hand mit neuen Pfaden), `README.md`
(„Daten und Sicherung“: neue Ablage), `docs/design.md` (Abschnitt Datenablage + Workspace),
`ROADMAP.md` (Wunschliste 3 abhaken), dieser Plan (Häkchen, Abweichungen).

---

## Risiken und Gegenmaßnahmen

- **Umzug der echten Daten:** Sicherung vorab, nur Umbenennen, wiederholbar; vorher auf Kopie
  mit alter Ablage im Browser geprüft. Kein Löschen alter Dateien.
- **Falscher Baum beschrieben:** Workspace pro Anfrage einmal gelesen; Test „Daten landen im
  richtigen Baum“ direkt per SQL.
- **Pfad-Tricks über die Baum-ID:** Regex + Existenz unter `baeume/` + `resolve`-Vergleich.
- **Windows-Sperren:** Engine des alten Baums vor Löschen geschlossen (nur nicht geöffnete Bäume
  löschbar); Umbenennen fasst den Ordner nicht an.

## Abweichungen

- Schritt 1: `NotFoundError` nimmt jetzt auch Text-IDs (`int | str`). `Settings` behält bis
  Schritt 3 die alten Baum-Eigenschaften (`db_url`, `photo_dir` …), damit die App bis dahin
  unverändert läuft; sie fallen in Schritt 3 weg.
- Schritt 2: Erkennung präzisiert – alte `data/stammbaum.db` + **kein** Baum → neuer Baum
  „Mein Stammbaum“ (Sicherung `vor-umzug` vorab); **genau ein** Baum ohne Datenbank → Umzug
  fortsetzen (keine neue Sicherung, die erste wandert mit); sonst `legacy_conflict`, nichts wird
  verschoben. Alle Ziele werden vor dem ersten Verschieben geprüft. Zusätzlich wandern
  SQLite-Begleitdateien (`-journal`, `-wal`, `-shm`) vor der Datenbank mit.
- Schritt 3: `get_workspace` merkt sich den Baum zusätzlich in `request.state` – so liefern auch
  direkt aufgerufene Hilfsfunktionen (`_photo_dir(request)`) denselben Baum wie die Session.
  `app.state.engine`/`sessionmaker` gibt es bewusst nicht mehr (vergessene Stellen fallen auf).
  Fenstertitel per `window.title` in einem Hintergrund-Thread: pywebview wartet beim Setzen bis
  zu 15 s auf das geladene Fenster, der erste Aufruf kommt aber vor `webview.start`.
  `trees.current_tree_paths(root)` (Umzug + Start-Baum) für `seed` und Alembic von Hand. Test-
  Fixture `tree_paths` neben `settings` (Wurzel). Im Browser auf Datenkopie mit alter Ablage
  geprüft: Umzug, 30 Linien, Fotos, Hintergrund, Sicherungen.
- Schritt 4: Schema heißt `TreeInfoOut` (`TreeOut` ist schon für `/api/tree` vergeben).
  Umbenennen läuft über `TreeManager.rename` – beim geöffneten Baum folgen Workspace und
  Fenstertitel. `TreeNameIn` begrenzt nur grob (500 Zeichen), die fachliche Prüfung bleibt in
  `trees.validate_name`.
- Schritt 5: Löschen als `POST /api/trees/{id}/delete` mit `{name}` statt `DELETE` mit Körper
  (wie `POST /api/persons/delete`). Anlegen aus Sicherung mit rohem Body und `?name=` (das Projekt
  hat kein python-multipart); Empfang mit Größengrenze als `receive_upload` aus
  `api/backups.py` gemeinsam genutzt, Prüfkette als `restore.prepare_checked_copy`. Beide
  Abläufe liegen im `TreeManager` (unter seiner Sperre). Sicherung beim Löschen heißt
  `<baum-id>-<zeitstempel>.zip` (Umbenennung nach `create_backup`, dessen Anlass nur
  Buchstaben erlaubt); ein nie geöffneter Baum (ohne Datenbank) wird ohne Sicherung gelöscht.
  Papierkorb in Tests per `monkeypatch` ersetzt – echter Papierkorb erst in der
  Browser-Prüfung (Schritt 6).
- Schritt 6: Statt schwebender Dialoge ein Panel in der rechten Seitenleiste (`TreePanel`,
  Modus new/backup/rename/delete) wie bei „Wiederherstellen“ – einheitlich mit der App. Menü
  `TreeMenu` ersetzt das `<h1>` in der Werkzeugleiste. Liste und Seitentitel hält `App.svelte`.
  Umbenennen lädt nur die Liste neu (kein Seitenwechsel), Neu/Aus Sicherung/Wechsel laden neu.
  Beim Löschen ist **nichts vorgewählt** (Befund der Browser-Prüfung: vorher stand der erste
  andere Baum – dort der echte Familienbaum – in der Auswahl). Browser-Prüfung auf Datenkopie:
  Menü, Namensprüfung, Neu, Wechsel hin und zurück (Daten getrennt, 30 Linien), Umbenennen,
  Aus Sicherung (22 Personen, Fotos, Hintergrund), Löschen mit echtem Papierkorb und Sicherung,
  Neustart öffnet zuletzt geöffneten Baum. Fenstertitel im echten Programmfenster noch nicht
  geprüft (nur Browser-Tab).
- Schritt 7: Anleitung neues Kapitel „Mehrere Stammbäume“ (inkl. Löschen, „Wo die Daten
  liegen“, Umzug) direkt nach „Programm starten“; alle `data/backups`-/`data/photos`-Stellen und
  der Notweg auf die Baumordner umgestellt; „nur ein Stammbaum gleichzeitig“ klargestellt (das
  Programm läuft einmal, Bäume wechseln darin). README, design.md, ROADMAP angepasst.
