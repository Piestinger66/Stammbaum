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
- Foto: Feld im Modell vorhanden, Upload/Anzeige ab Phase 2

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
