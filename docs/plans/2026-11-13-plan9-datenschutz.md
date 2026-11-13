# Plan 9: Datenschutz-Filter beim GEDCOM-Export

> **Für ausführende Agenten:** Schritt für Schritt umsetzen (TDD), nach jedem Schritt Kontrollpunkt
> mit dem Nutzer. **Commits und Pushes nur nach Freigabe** (CLAUDE.md). Browser-Prüfungen nur auf
> einer **Datenkopie** (launch-Eintrag `backend-test`), nie auf den echten Daten.

**Ziel:** Beim GEDCOM-Export lebende Personen anonymisieren können – standardmäßig an –, damit
eine weitergegebene oder hochgeladene Datei keine persönlichen Angaben Lebender enthält.

**Architektur:** Eine reine Regel `is_living(person, today)` im Backend (`domain/living.py`)
entscheidet, wer als lebend gilt; das Frontend rechnet sie nie nach. `export_gedcom` bekommt
`anonymize_living` und schreibt Lebende als Platzhalter „Lebend /Nachname/“ mit erhaltenen
Verknüpfungen. Neues Feld `person.deceased` („verstorben, Sterbedatum unbekannt“). Bedienung über
ein Panel in der Seitenleiste (`GedcomPanel.svelte`) wie bei „Wiederherstellen …“.

**Technik:** FastAPI, SQLAlchemy, Alembic, pytest; Svelte 5, vitest.

---

## Entscheidungen des Nutzers (2026-11-13)

- **Umfang:** nur GEDCOM. Bildexport bleibt unverändert (ein Bild für die Familie soll Lebende
  meist zeigen); kann später folgen.
- **Lebend-Erkennung:** Regel + neues Häkchen „verstorben“ im Personenformular. **Keine**
  Anzeige „†“ auf der Karte.
- **Behandlung:** anonymisieren, **Nachname bleibt**; Verknüpfungen bleiben.
- **Familien:** ist ein Partner lebend → keine Heirats-/Scheidungsdaten und -orte; eine Ehe
  bleibt als `1 MARR Y` erkennbar.
- **Bedienung:** Klick auf „GEDCOM exportieren …“ öffnet ein Panel mit Häkchen „Lebende Personen
  anonymisieren“ (bei jedem Öffnen an) und Angabe „x von y Personen gelten als lebend“.
- **Sicherer Standard auch in der API:** ohne Parameter wird anonymisiert.

## Die Regel (verbindlich)

```
is_living(person, today):
  1. person.deceased                      → False
  2. person.death_date is not None        → False
  3. person.birth_date is not None:
       latest = birth_date.latest_key()   # None = nach hinten offen ("nach 1950")
       latest is not None und latest < Schlüssel(today minus LIVING_YEARS Jahre) → False
  4. sonst                                → True   (im Zweifel geschützt)
LIVING_YEARS = 100
```

- „Spätester möglicher Geburtstag“ ist absichtlich vorsichtig: „um 1925“ reicht wegen der
  ±5-Jahre-Toleranz bis 1930 und gilt 2026 noch als lebend.
- Schlüssel für „heute minus 100 Jahre“: `PartialDate(year=today.year - 100, month=today.month,
  day=today.day).earliest_key()`; 29. Februar → 28. Februar (Test).

## Was in der GEDCOM-Datei bei Lebenden steht

| bleibt | fällt weg |
|---|---|
| `0 @I<id>@ INDI` | Vorname(n) (`GIVN`), Geburtsname, Titel (`NPFX`) |
| `1 NAME Lebend /Nachname/`, `2 SURN` (falls Nachname) | `BIRT`, `DEAT` (Datum, Ort) |
| `1 SEX` | `OCCU`, `NOTE`, `OBJE` (Foto) |
| `FAMS`, `FAMC` + `PEDI` | – |

Familie mit mindestens einem lebenden Partner: `HUSB`/`WIFE`/`CHIL` bleiben; bei
`kind == marriage` nur `1 MARR Y`; kein `DIV`.

**Bewusst nicht:** Bildexport, einstellbare Jahresgrenze, „†“ auf der Karte, Schluss über
Verwandte (Gramps-Stil), Anonymisierung lebender Kinder **ohne** Familienbezug anders als oben.

---

## Schritte

1. [x] Regel `is_living` (Backend, rein)
2. [x] Feld `deceased`: Modell, Migration, Schemas, API
3. [x] GEDCOM: Lebende anonymisieren
4. [x] Endpunkte: Parameter, Fenster-Speichern, Zusammenfassung
5. [x] Personenformular: Häkchen „verstorben“
6. [x] Oberfläche: `GedcomPanel`, Werkzeugleiste, Browser-Prüfung
7. [x] Doku: Anleitung, ROADMAP, Abweichungen

---

## Schritt 1: Regel `is_living`

**Dateien:** neu `backend/stammbaum/domain/living.py`, neu `backend/tests/test_living.py`.

- Signatur: `is_living(person: LivingFacts, today: date) -> bool` mit
  `LivingFacts = Protocol` (Attribute `deceased`, `birth_date`, `death_date`) – so funktioniert
  sie mit dem ORM-Objekt und mit einfachen Testobjekten (`SimpleNamespace`).
- `LIVING_YEARS = 100` als Modulkonstante mit Kommentar (Ancestry-Konvention; Gramps 110).
- Tests (je eigener Fall, `today = date(2026, 11, 13)`):
  - gar keine Daten → lebend
  - `deceased=True` ohne Daten → verstorben
  - Sterbedatum (auch „vor 1950“) → verstorben
  - exakt geboren 13.11.1926 → lebend; 12.11.1926 → verstorben (Grenze)
  - nur Jahr 1926 → lebend (spätester Tag 31.12.1926); 1925 → verstorben
  - „um 1925“ → lebend (Toleranz); „um 1915“ → verstorben
  - „vor 1900“ → verstorben; „nach 1800“ → lebend (offen)
  - „zwischen 1900 und 1930“ → lebend (spätester 1930)
  - `today = date(2028, 2, 29)` → kein Fehler (Schaltjahr-Fall)
- Prüfen: `uv run pytest tests/test_living.py -v` erst rot, dann grün; danach ganze Suite.

## Schritt 2: Feld `deceased`

**Dateien:** `db/models.py` (`deceased: Mapped[bool] = mapped_column(default=False,
server_default=sa.false())`), neue Migration in `backend/migrations/versions/`
(`uv run alembic revision --autogenerate -m "person deceased"`, prüfen, **nur diese Datei** mit
ruff formatieren), `schemas.py` (`PersonIn.deceased: bool = False`), `services/persons.py` falls
Felder explizit kopiert werden. Tests: `tests/test_api_persons.py`, `tests/test_migrations.py`.

- Tests: Anlegen mit `deceased=true` → gespeichert und im GET enthalten; ohne Angabe → `false`;
  Ändern setzt/entfernt; Migration auf/ab läuft (bestehender Migrations-Test deckt `head` ab –
  prüfen, ob ein Downgrade-Test ergänzt werden muss).
- Bestehende Daten: `server_default` sorgt für `0` in alten Zeilen; alte Sicherungen werden beim
  Wiederherstellen ohnehin auf `head` migriert (Plan 8) – Test `test_restore` muss weiter grün
  sein.
- Frontend-Typ `frontend/src/lib/types.ts` (`deceased: boolean`) gleich mitziehen, damit
  `npm run check` grün bleibt; Formular erst in Schritt 5.

## Schritt 3: GEDCOM anonymisieren

**Dateien:** `services/gedcom_export.py`, `tests/test_gedcom_export.py`.

- `export_gedcom(persons, families, *, anonymize_living: bool = False, today: date | None =
  None)` – Standard `False` hält die bestehenden Tests unverändert; den **sicheren** Standard
  setzt die API (Schritt 4). `today=None` → `date.today()`.
- Lebende Menge einmal berechnen: `living = {p.id for p in persons if is_living(p, today)}`
  (nur wenn `anonymize_living`).
- `_person`: früher Zweig `_living_person(lines, person, spouse_in, child_in)` – gemeinsame
  Teile (`FAMS`/`FAMC`/`PEDI`) in eine Hilfsfunktion `_links(...)` ziehen, statt zu kopieren.
- `_family(..., hide_details: bool)`: bei `True` nur `1 MARR Y` (wenn Ehe), kein `DIV`.
- Tests:
  - lebende Person: Ausgabe enthält `1 NAME Lebend /Muster/`, nicht den Vornamen, keinen
    Geburtsnamen, kein `BIRT`, `OCCU`, `NOTE`, `OBJE`; `SEX`, `FAMS`, `FAMC`, `PEDI` vorhanden
  - lebende Person ohne Nachnamen → `1 NAME Lebend //` (gültiges GEDCOM, Nachname leer), kein
    `SURN`
  - verstorbene Person bleibt vollständig
  - Familie mit lebendem Partner: `1 MARR Y`, kein Datum/Ort, kein `DIV`; Familie nur mit
    Verstorbenen: Details bleiben
  - `anonymize_living=False` → Ausgabe identisch zu vorher (bestehende Tests)
  - Notiz mit Zeilenumbrüchen einer Lebenden taucht nirgends auf (auch nicht als `CONT`)

## Schritt 4: Endpunkte

**Dateien:** `api/files.py`, `tests/test_api_*.py` (bestehende GEDCOM-Tests finden:
`grep -rn "export/gedcom" backend/tests`), `tests/test_files_save.py`.

- `GET /api/export/gedcom?anonymize_living=true` – Query-Parameter `bool = True`.
- `SaveRequest.anonymize_living: bool = True` (bleibt `extra="forbid"`); nur für `gedcom`
  wirksam.
- Neu `GET /api/export/gedcom/summary` → `{ "living": int, "total": int }` – **vor** einer
  eventuellen Pfad-Route deklarieren; nutzt `is_living` mit `date.today()`.
- Tests: ohne Parameter anonymisiert (Vorname einer jungen Testperson fehlt); `=false` →
  vollständig; Fenster-Speichern mit `anonymize_living` (Dialog wie in bestehenden Tests
  stubben) in beiden Varianten; `summary` zählt richtig; Origin-Schutz unverändert.

## Schritt 5: Personenformular

**Dateien:** `components/PersonForm.svelte`, `lib/labels.de.ts`, ggf. Logik in `lib/` mit
vitest (bestehende Formular-Tests suchen: `grep -rln PersonForm frontend/src`).

- Unter dem Sterbedatum: Häkchen **„verstorben (Sterbedatum unbekannt)“**.
- Ist ein Sterbedatum eingetragen: Häkchen angezeigt als **an** und **gesperrt** (Hinweis per
  `title`: „Ergibt sich aus dem Sterbedatum“). Gespeichert wird nur der eigene Wert
  `form.deceased` – wird das Sterbedatum später gelöscht, gilt wieder der eigene Wert.
- Anzeige-Logik als kleine reine Funktion (`deceasedCheckbox(form) → {checked, disabled}`) mit
  vitest; Karte bleibt unverändert (Nutzerentscheidung).

## Schritt 6: Oberfläche Export

**Dateien:** neu `components/GedcomPanel.svelte`; ändern `Toolbar.svelte`, `App.svelte`,
`lib/api/files.ts` (+ Test), `lib/labels.de.ts`.

- Werkzeugleiste: „GEDCOM exportieren …“ öffnet das Panel (statt sofort zu speichern).
- Panel: Titel, Häkchen „Lebende Personen anonymisieren“ (beim Öffnen immer an), Text
  „{living} von {total} Personen gelten als lebend.“ (aus `/export/gedcom/summary`), ein Satz
  zur Wirkung (Vorname, Daten, Orte, Beruf, Notizen, Foto fallen weg; Nachname und
  Verbindungen bleiben), Knopf **Exportieren** (während des Vorgangs gesperrt), Meldung wie
  bisher („Gespeichert als …“).
- `files.ts`: `saveFile(kind, deps, options?)` bzw. `exportGedcom({ anonymizeLiving })` – der
  Wert geht beim Download als Query (`?anonymize_living=false`) und im Fenster als Feld im
  `POST /files/save`. vitest: beide Wege bekommen den Wert; Standard ist `true`.
- Browser-Prüfung auf der Datenkopie: Panel zeigt Zählung; Export anonymisiert → Datei im
  Download prüfen (z. B. per `fetch` im `javascript_tool`); Häkchen aus → vollständig; Häkchen
  „verstorben“ bei einer datenlosen Person ändert die Zählung.

## Schritt 7: Doku

- `docs/anleitung.md`: Abschnitt „GEDCOM exportieren“ (Panel, Regel in einfachen Worten, was
  wegfällt, Grenze: Nachname + Position können Lebende erkennbar machen); „Personen erfassen“
  (Häkchen „verstorben“); Werkzeugleisten-Tabelle („GEDCOM exportieren …“).
- `ROADMAP.md`: „Datenschutz-Filter beim Export“ abhaken (Hinweis: nur GEDCOM); „README
  Bekannte Grenzen“ abhaken (Abschnitt existiert bereits).
- `docs/design.md`: Regel und Entscheidung kurz festhalten.
- Abweichungen unten ergänzen, Plan als erledigt markieren.

---

## Abweichungen

- **Schritt 1:** Die Grenze „heute minus 100 Jahre“ wird direkt als Schlüssel gerechnet statt über
  `PartialDate` – ein 29. Februar in einem Nicht-Schaltjahr (z. B. 1900) wäre sonst ein
  ungültiges Datum. Test mit `today = 2000-02-29`.
- **Schritt 2:** Zusätzlicher Migrationstest: Bestandszeilen bekommen `deceased = 0`, Downgrade
  funktioniert. Frontend: `blankPerson` und Testdaten-Lader um `deceased: false` ergänzt.
- **Schritt 3:** Lebende ohne Nachnamen → `1 NAME Lebend //` (Plan war hier unklar formuliert).
- **Schritt 4:** Zwei bestehende Tests (Download, Fenster-Speichern) erwarteten den vollständigen
  Export und prüfen jetzt den sicheren Standard; je ein Test für „vollständig auf Wunsch“.
- **Schritt 6:** `gedcomQuery()` als kleine reine Funktion für die Download-URL. Häkchen und
  Knopf sind während des Exports gesperrt. Browser-Prüfung auf der Datenkopie: Zählung
  „10 von 22“, Export mit/ohne Filter (Netzwerk: `anonymize_living=true/false`), Hinweis wechselt
  zur Warnung, Häkchen „verstorben“ bei Lena gespeichert → „9 von 22“, bei Johann (mit
  Sterbedatum) angehakt und gesperrt; keine Konsolenfehler.
- **Plan 9 abgeschlossen.**
