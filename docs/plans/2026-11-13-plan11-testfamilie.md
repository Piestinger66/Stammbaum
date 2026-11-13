# Plan 11: Testdaten-Set „Testfamilie“ (FERTIG 2026-11-13)

> **Für ausführende Agenten:** Schritt für Schritt umsetzen (TDD), nach jedem Schritt Kontrollpunkt
> mit dem Nutzer. **Commits und Pushes nur nach Freigabe** (CLAUDE.md). Browser-Prüfungen nur auf
> einer **Datenkopie** (launch-Eintrag `backend-test`), nie auf den echten Daten.

**Ziel:** Ein Testdaten-Set, das jede Beziehungsart der App abdeckt, per Menüpunkt als eigener
Baum „Testfamilie“ laden – ein vorhandener Baum „Testfamilie“ wird nach Rückfrage ersetzt.

**Architektur:** `seed/testfamilie.json` wächst (p01–p20 bleiben unverändert), bekommt Fotos mit
Bildausschnitt (`seed/fotos/`). Das Backend baut die Testfamilie komplett in einem Arbeitsordner
und übernimmt sie dann – neu als Baum oder per gemeinsamem „Ersetzen“-Code aus dem
Wiederherstellen in den vorhandenen Baum „Testfamilie“ (auch wenn er geöffnet ist).

**Technik:** FastAPI, SQLAlchemy, Pillow, pytest; Svelte 5, vitest.

---

## Entscheidungen des Nutzers (2026-11-13)

- **Laden per Menüpunkt** „Testfamilie laden …“ im Baum-Menü. Vorhandener Baum „Testfamilie“
  wird **nach Rückfrage ersetzt**, alter Stand vorher als Sicherung. Andere Bäume nie.
- **Bestehende Datei erweitern** – eine Quelle für Menüpunkt, `seed`-Befehl und Frontend-Tests;
  p01–p20 und ihre Familien bleiben unverändert.
- **Fotos ins (private) Repo**, automatisch eingetragen, **verkleinert** (längste Seite 1200 px),
  mit dem Bildausschnitt aus den echten Daten (umgerechnet).

## Fotos (verbindlich)

Originale 2816 × 1536 in `data/testfotos/` (gitignored). Ausschnitt aus den echten Daten
(links, oben, Größe in Original-Pixeln):

| Person | Key | Original | Ausschnitt |
|---|---|---|---|
| Karl Berger | p05 | `Karl Berger.jpg` | 1138, 100, 600 |
| Hedwig Berger | p07 | `Hedwig Berger.jpg` | 972, 139, 883 |
| Lena Berger | p20 | `Lena Berger.jpg` | 1229, 66, 591 |

Verkleinern mit Faktor `f = 1200 / 2816`, Ausschnitt `round(wert * f)`, Größe so kürzen, dass der
Ausschnitt im Bild bleibt. Ablage `seed/fotos/karl.jpg`, `hedwig.jpg`, `lena.jpg` (JPEG Qualität
85, Ziel je < 250 KB). In der JSON: `"photo": {"file": "fotos/karl.jpg", "crop": {"left": …,
"top": …, "size": …}}` (Pfad relativ zur JSON-Datei).

## Fälle, die das Set enthalten muss (verbindlich, je mit Test)

| Fall | Abbildung |
|---|---|
| Scheidung + Wiederheirat, Halbgeschwister | Person in zwei Familien, `end_date` an der ersten, Kinder aus beiden |
| Adoptivkind | `adopted` (vorhanden, p19) |
| Pflegekind | `foster` |
| Zwillinge | zwei Kinder einer Familie, gleiches exaktes Geburtsdatum |
| unbekannter Elternteil / alleinerziehend | Familie mit nur einem Partner und Kind(ern) |
| gleichgeschlechtliches Paar | Familie `partnership`, beide Partner gleiches Geschlecht |
| divers / unbekannt | Geschlecht `X` und `U` |
| Ahnenschwund | Ehe zwischen Cousin und Cousine (gemeinsame Großeltern im Set) |
| verstorben ohne Datum | `deceased: true`, kein Sterbedatum |
| unscharfe Daten | `exact` (T/M/J, M/J, J), `about`, `before`, `after`, `between` |
| Lebende | mehrere Personen ohne Sterbedatum, geboren nach 1930 |
| 4 volle Generationen | längste Linie Urgroßeltern → Urenkel vollständig |

---

## Schritte

1. [x] Fotos verkleinern und `seed/fotos/` anlegen; `load_seed` lernt Fotos mit Ausschnitt
2. [x] `seed/testfamilie.json` erweitern (Fälle oben), Inhaltstests
3. [x] „Ersetzen“ aus dem Wiederherstellen herauslösen; Endpunkt `POST /api/trees/testfamily`
4. [x] Oberfläche: Menüpunkt + Rückfrage; Frontend-Tests mitziehen; Browser-Prüfung
5. [x] Doku: Anleitung, ROADMAP, Abweichungen

---

## Schritt 1: Fotos

**Dateien:** neu `seed/fotos/*.jpg` (per einmaligem Skript aus `data/testfotos`, Skript nicht
ins Repo), `backend/stammbaum/seed.py`, `backend/tests/test_seed.py`.

- `load_seed(session, data, base_dir=None, photo_dir=None)`: Eintrag `photo` → nach Anlegen der
  Person `photos.save_photo(session, person, bytes, photo_dir)` und `photos.set_crop(…)` – die
  vorhandenen Service-Funktionen, kein eigener Bildcode. Ohne `photo_dir` werden Fotos
  übersprungen (bestehende Aufrufer bleiben gültig).
- `seed.main` übergibt `base_dir` (Ordner der JSON) und den Fotoordner des Baums.
- Tests: Person mit Foto hat `photo_path` und Ausschnitt wie in der Datei; Datei liegt im
  Fotoordner; ohne `photo_dir` kein Foto; Pfad außerhalb von `base_dir` (`../x.jpg`) → Fehler.

## Schritt 2: Set erweitern

**Dateien:** `seed/testfamilie.json`, neu `backend/tests/test_testfamily_content.py`.

- Neue Personen ab `p21`, neue Familien danach; p01–p20 und bestehende Familien unverändert
  (Test vergleicht gegen eine eingefrorene Liste der alten Keys/Namen).
- Ein Test **je Fall** aus der Tabelle, auf den geladenen Daten (nicht auf der JSON), z. B.
  Zwillinge = zwei Kinder einer Familie mit gleichem exaktem Geburtsdatum; Ahnenschwund = zwei
  Partner einer Familie haben einen gemeinsamen Großelternteil.
- Laden ergibt **keine Warnungen außer erwarteten** (Plausibilitätsregeln): Liste der erwarteten
  Warnungen im Test festhalten, damit neue Daten keine versehentlichen Fehler einschleppen.

## Schritt 3: Ersetzen + Endpunkt

**Dateien:** `services/restore.py` (herauslösen), `workspace.py`, `api/trees.py`, `trees.py`
(Konstante `TEST_TREE_NAME = "Testfamilie"`), neu `services/testfamily.py`, Tests in
`tests/test_api_trees.py`, `tests/test_restore.py` (muss unverändert grün bleiben).

- `restore.replace_tree_data(engine, paths, db_path, new_photo_dir, reason) -> str`: Schritte 5–7
  von `restore_backup` (Sicherheitskopie, Fotoordner tauschen, Datenbank per Backup-API hinein,
  Rücksprung bei Fehler). `restore_backup` ruft sie auf.
- `testfamily.build(work_dir) -> (db_path, photo_dir)`: Datenbank anlegen (`upgrade_to_head`),
  `load_seed` mit Fotos.
- `TreeManager.load_testfamily()`: unter der Sperre bauen; kein Baum „Testfamilie“ →
  `create_tree` + Dateien hineinschieben; vorhanden → `replace_tree_data` mit Engine des
  geöffneten Workspace bzw. einer kurzlebigen Engine (danach `dispose`), Anlass
  `vor-testfamilie`; dann `switch`. Arbeitsordner immer aufräumen.
- `POST /api/trees/testfamily` → `TreeInfoOut` (current = true).
- Tests: neu angelegt + geöffnet + Personenzahl; vorhanden und **geschlossen** → ersetzt,
  Sicherung `…-vor-testfamilie.zip`, eigene Änderung weg; vorhanden und **geöffnet** → ebenso;
  anderer Baum unverändert (per SQL); Fehler beim Bauen (z. B. kaputte JSON per monkeypatch) →
  nichts geändert, kein Ordner übrig.

## Schritt 4: Oberfläche

**Dateien:** `lib/api/trees.ts`, `components/TreeMenu.svelte`, `App.svelte`, `labels.de.ts`,
`lib/backups.ts` (Anlass `vor-testfamilie` lesbar), Frontend-Tests (`lib/test/testFamily.ts`,
`connect.test.ts` u. a.).

- Menüpunkt „Testfamilie laden …“ unter „Aus Sicherung anlegen …“; `confirm` mit Text je nach
  Lage (neu / ersetzt vorhandene „Testfamilie“, Sicherung vorher); dann laden + `location.reload()`.
- Frontend-Tests: Zahlen an das gewachsene Set anpassen; neue Tests, dass Layout (`buildLayout`),
  Warnungen und Suche mit Ahnenschwund, Zwillingen und Ein-Eltern-Familien umgehen.
- Browser auf Datenkopie: laden (neu), Linien/Fotos/Ausschnitt prüfen, eigene Änderung machen,
  erneut laden (ersetzt, Sicherung da), anderer Baum unverändert.

## Schritt 5: Doku

`docs/anleitung.md` (Menüpunkt, Inhalt der Testfamilie, „ersetzt nur die Testfamilie“),
`ROADMAP.md` (Wunschliste 4 abhaken), dieser Plan (Häkchen, Abweichungen).

## Abweichungen

- Schritt 1: Gespeicherte Fotos haben Originalgröße (2816 × 1536) – der Ausschnitt aus den
  echten Daten bezieht sich also auf die Originale, Umrechnung mit `f = 1200 / 2816` stimmt.
  Ergebnis: Karl 485/43/256, Hedwig 414/59/376, Lena 524/28/252; zusammen 231 KB (statt
  7,8 MB). Fotos bekommen nur p05, p07, p20 ein neues Feld `photo`, sonst bleiben sie gleich.
  `load_seed` liest Fotos nur aus dem Seed-Ordner (Pfad außerhalb → `ValueError`).
- Schritt 2: 11 neue Personen (p21–p31), 6 neue Familien (31 Personen, 14 Familien); längste
  Linie jetzt **5** Generationen (Zwillinge Emma/Noah). Statt „nur erwartete Warnungen“ gilt
  weiter der strengere bestehende Test: **keine** Warnung im ganzen Set. `test_four_generations`
  ersetzt durch `test_five_generations`. Frontend-Erwartungen (Einklappen, Verbinden) an das
  gewachsene Set angepasst – inhaltlich nachgerechnet. **Befund:** Die Cousin-Ehe reißt im
  ELK-Layout Karl–Hedwig und Florian–Julia auseinander; keine ELK-Einstellung hilft (gemessen).
  Nutzerentscheidung: bekannte Lücke, im Test ausdrücklich benannt, ROADMAP Wunschliste 8.
- Schritt 3: `testfamily.build` liefert `TreePaths` des Arbeitsordners (unter `data/`, gleiches
  Laufwerk). `switch` hat jetzt einen Kern `_switch_locked`, den `load_testfamily` unter der
  Sperre nutzt. Fehler beim Bau → 422 `testfamily_failed`, nichts verändert. Fehlermeldung von
  `replace_tree_data` allgemein formuliert („Die Daten konnten nicht übernommen werden“), Code
  bleibt `restore_failed`. Zusätzlicher Fall: Baum „Testfamilie“ angelegt, aber nie geöffnet
  (keine Datenbank) → Dateien werden hineingeschoben. Ein vorhandener, nicht geöffneter Baum
  wird vor dem Ersetzen per `upgrade_to_head` auf das aktuelle Schema gebracht.
- Schritt 4: Menüpunkt „Testfamilie laden …“ unter „Aus Sicherung anlegen …“; Rückfragetext
  aus `lib/trees.testfamilyQuestion` (neu / ersetzt). Zusätzlich lesbare Anlässe für
  `vor-umzug` und `vor-reparatur` (fehlten seit Plan 10 bzw. der Reparatur). Neue Layout-Tests
  für Ahnenschwund liefen schon in Schritt 2 mit (bekannte Lücke). Browser auf Datenkopie:
  neu laden (31 Personen, 45 Linien, 3 Fotos mit Ausschnitt, 5 Generationen), bei geöffneter
  Testfamilie ersetzen (eigene Person weg, Sicherung `vor-testfamilie`), andere Bäume
  unverändert (je 22 Personen, 13 Kinder). `confirm` dafür per Skript beantwortet.
- Schritt 5: Anleitung Abschnitt „Testfamilie zum Ausprobieren“ im Kapitel „Mehrere
  Stammbäume“ (Inhalt, Neu laden = zurücksetzen mit Sicherung, nur dieser Baum, bekannte
  Layout-Grenze); README-Hinweis auf den Menüpunkt; ROADMAP Wunschliste 4 abgehakt.
