# Ahnengrün

[![Tests](https://github.com/Piestinger66/Stammbaum/actions/workflows/tests.yml/badge.svg)](https://github.com/Piestinger66/Stammbaum/actions/workflows/tests.yml)

Ahnengrün ist ein Programm, mit dem du deinen Familienstammbaum erfasst, verwaltest und
gestaltest. Es läuft **komplett auf deinem eigenen Rechner**: Deine Daten gehen an keinen Server
und in keine Cloud, und es gibt kein Benutzerkonto.

![Ahnengrün mit der Testfamilie: Seitenleiste links, Stammbaum rechts](docs/bilder/uebersicht.png)

![Ausschnitt: Karten mit Foto, Lebensdaten und Orten, Hochzeitsringe mit Datum](docs/bilder/karten.png)

*Die Bilder zeigen die mitgelieferte, erfundene „Testfamilie“. Die drei Porträtfotos darin sind
KI-generiert.*

## Was Ahnengrün kann

- **Personen und Familien** erfassen – auch mit ungefähren Angaben („um 1890“, „vor 1945“,
  Zeitspannen), Fotos mit Bildausschnitt und Warnzeichen bei Angaben, die nicht zusammenpassen
- **Gestalten:** Karten frei verschieben, eigene Ansichten, freie Texte, Darstellungen, Farben,
  Hintergrundbild, Zweige ein- und ausblenden
- **Quellen und Belege** mit Scans der Urkunden, ein **Ortsverzeichnis** und
  **Rechercheaufgaben** („Taufeintrag im Pfarrarchiv suchen“)
- **Austausch mit anderen Ahnenprogrammen** per GEDCOM 5.5.1 und 7.0 (Import und Export, auch
  mit Fotos als ZIP/GEDZIP); beim Export können lebende Personen anonymisiert werden
- **Berichte als PDF:** Personenblatt, Ahnenliste (Kekule) und Nachkommenliste (d'Aboville)
  mit Fotos, Quellenangaben und Anmerkungen – auf Wunsch mit anonymisierten Lebenden
- **Bild-Export** als PNG, SVG oder PDF
- **Mehrere Stammbäume**, **Sicherungen** und Wiederherstellen per Knopf

Was jeder Knopf bewirkt, steht in der **[Benutzeranleitung](docs/anleitung.md)**.

## Schnellstart (Windows 10/11)

Ahnengrün wird nicht als fertiges Setup verteilt, sondern du baust es mit zwei kostenlosen
Werkzeugen selbst. Das dauert beim ersten Mal etwa 10 Minuten. Alle Befehle gibst du in
**PowerShell** ein (Startmenü → „PowerShell“ eintippen).

### 1. Werkzeuge installieren (einmalig)

```powershell
winget install --id astral-sh.uv -e
winget install --id OpenJS.NodeJS.LTS -e
winget install --id Git.Git -e
```

- **uv** richtet Python und alle Python-Bausteine ein (Python selbst musst du nicht installieren).
- **Node.js** baut die Oberfläche.
- **Git** lädt Ahnengrün herunter und später Aktualisierungen.

Danach PowerShell **schließen und neu öffnen**, damit die neuen Befehle gefunden werden.

### 2. Ahnengrün herunterladen

```powershell
cd $HOME\Documents
git clone https://github.com/Piestinger66/Stammbaum.git Ahnengruen
```

Ohne Git geht es auch: auf der GitHub-Seite „Code“ → „Download ZIP“ und entpacken. Dann
funktioniert das Aktualisieren unten aber nicht mit einem Befehl.

### 3. Einrichten und starten

```powershell
cd $HOME\Documents\Ahnengruen\frontend
npm ci
npm run build
cd ..\backend
uv sync
uv run stammbaum-verknuepfung
```

Gelbe Warnungen von `npm` (z. B. zu `install-scripts`) sind harmlos. Der letzte Befehl legt auf dem Desktop das Symbol **„Ahnengrün“** an. Ein Doppelklick darauf
öffnet das Programm. Zum Ausprobieren: oben links auf den Baumnamen klicken →
**„Testfamilie laden …“**.

### Aktualisieren

```powershell
cd $HOME\Documents\Ahnengruen
git pull
cd backend
uv sync
```

Beim nächsten Doppelklick baut Ahnengrün die Oberfläche bei Bedarf selbst neu. Ändert eine neue
Version den Aufbau der Datenbank, legt das Programm vorher automatisch eine Sicherung an.

## Mit einem KI-Assistenten einrichten

Wer mit PowerShell nicht vertraut ist, kann sich von einem KI-Assistenten (Claude, ChatGPT o. ä.)
durch die Einrichtung führen lassen. Zum Beispiel so:

> Ich möchte das Programm Ahnengrün von https://github.com/Piestinger66/Stammbaum auf meinem
> Windows-PC einrichten. Ich bin kein Programmierer. Führe mich Schritt für Schritt durch den
> „Schnellstart“ aus der README, frage nach jedem Schritt, was ich auf dem Bildschirm sehe, und
> erkläre mir Fehlermeldungen in einfachen Worten.

KI-Werkzeuge, die selbst Befehle ausführen können (z. B. Claude Code), finden in
[AGENTS.md](AGENTS.md) eine Beschreibung des Projekts mit allen Befehlen und Regeln.

## Wo deine Daten liegen

Alle Stammbäume liegen im Ordner **`data`** innerhalb des Ahnengrün-Ordners (bei der Anleitung
oben: `Dokumente\Ahnengruen\data`). Diesen Ordner **nicht löschen** – auch nicht beim
Aktualisieren. Git rührt ihn nicht an.

Sichere deine Arbeit regelmäßig mit **„Sicherung erstellen“** (Seitenleiste) und bewahre die
ZIP-Datei auch außerhalb des Rechners auf, z. B. auf einem USB-Stick.

## Plattformen

Entwickelt und getestet unter **Windows 10/11**. Das Programmfenster nutzt dort das bei Windows
vorinstallierte Edge WebView2. Linux und macOS sind **ungetestet**: Der Betrieb im Browser
(`uv run python -m stammbaum`, siehe „Entwicklung“) sollte laufen; das Programmfenster braucht
dort zusätzlich GTK bzw. Qt, die Desktop-Verknüpfung gibt es nur unter Windows.

## Bekannte Grenzen

- Ahnengrün ist für **eine Person an einem Rechner** gedacht. Es gibt keine Benutzerverwaltung
  und kein gleichzeitiges Arbeiten mehrerer Personen am selben Stammbaum.
- Die App lauscht nur auf `127.0.0.1`. Ein Geheimnis je Programmstart schützt die Daten vor
  anderen Programmen und Windows-Konten auf demselben PC, ersetzt aber keine Anmeldung. **Nicht
  auf einem Server im Netz oder Internet betreiben.**
- Kein Installer, keine automatische Update-Prüfung: Aktualisieren geht wie oben beschrieben.
- Sicherungen musst du selbst außerhalb des Rechners aufbewahren.

## Fehler melden

Fehler und Wünsche bitte als [Issue auf GitHub](https://github.com/Piestinger66/Stammbaum/issues)
melden – mit Windows-Version, was du getan hast und was passiert ist. Hilfreich ist das
Startprotokoll `data\logs\start.log`. **Bitte keine echten Familiendaten anhängen.**

**Sicherheitslücken** bitte nicht öffentlich als Issue, sondern vertraulich über
„Security“ → „Report a vulnerability“ auf der GitHub-Seite melden.

## Entwicklung

- Entscheidungen und Architektur: [docs/design.md](docs/design.md)
- Funktionsumfang und Fortschritt: [ROADMAP.md](ROADMAP.md), Umsetzungspläne in [docs/plans](docs/plans)
- Hinweise für KI-Werkzeuge: [AGENTS.md](AGENTS.md)

Voraussetzungen: [uv](https://docs.astral.sh/uv/) und Node.js (LTS) mit npm

    # Backend
    cd backend
    uv sync                              # Abhängigkeiten installieren
    uv run pytest                        # Tests
    uv run python -m stammbaum.seed      # Testdaten in den zuletzt geöffneten (leeren) Baum laden
    uv run stammbaum-fenster             # Programm starten (Programmfenster, Standard)
    uv run python -m stammbaum           # alternativ Browserbetrieb → http://127.0.0.1:8000
    uv run stammbaum-verknuepfung        # Desktop-Verknüpfung „Ahnengrün“ anlegen (Windows)

Die Verknüpfung startet das Programmfenster ohne Konsole (`uvw run … stammbaum-start`) und
baut das Frontend vorher nur, wenn sich Quellen oder Abhängigkeiten geändert haben.
Bequemer als `seed`: im Programm „Testfamilie laden …“ im Menü am Baumnamen (eigener Baum
„Testfamilie“, Daten aus `seed/testfamilie.json` mit Fotos aus `seed/fotos`).
Protokoll des letzten Starts: `data/logs/start.log`.

Optional für den GEDCOM-Import: öffentliche Prüfdateien ablegen – dann prüft
`tests/test_gedcom_samples.py` sie mit, sonst wird der Test übersprungen:

- `testdata/gedcom/`: Torture Test und `Queen.ged` aus
  [findmypast/gedcom-samples](https://github.com/findmypast/gedcom-samples) (GEDCOM 5.5)
- `testdata/gedcom70/`: alle `.ged` und die beiden `.gdz` (GEDZIP mit Fotos) aus
  [FamilySearch/GEDCOM.io, testfiles/gedcom70](https://github.com/FamilySearch/GEDCOM.io/tree/main/testfiles/gedcom70)
  (offizielle Testdateien zu GEDCOM 7.0)

`testdata/` ist gitignored (beide Sammlungen nennen keine Lizenz). Liste und Ergebnisse:
[design.md, Abschnitt 8](docs/design.md#gedcom-import-getestet-mit).

Je Datenordner läuft höchstens ein Programm (Fenster oder Server): eine Betriebssystem-Sperre
auf `data/stammbaum.lock` verhindert den Doppelstart und wird auch nach einem Absturz frei.
Für die Entwicklung heißt das: Server (`python -m stammbaum`) und Programmfenster nicht
gleichzeitig auf denselben Daten starten.

**Anmelden im Browser:** Die API verlangt ein Sitzungs-Cookie (neues Geheimnis bei jedem Start,
[Plan 15](docs/plans/2026-11-17-plan15-sitzungsgeheimnis.md)). Das Programmfenster meldet sich
selbst an. Beim Browser-Betrieb schreibt `python -m stammbaum` die Anmelde-Adresse nach
`<Datenordner>/sitzung.url` (Standard `data/sitzung.url`) – einmal im Browser öffnen, danach
gelten Oberfläche, `/docs` und Fotos. Für den Vite-Server dieselbe Adresse mit
`http://localhost:5173` statt `http://127.0.0.1:8000`. Ändernde Anfragen brauchen zusätzlich den
Header `X-Stammbaum: 1` (setzt das Frontend selbst; für `curl` von Hand angeben).

**GEDCOM-Export über die API** ([Plan 16](docs/plans/2026-11-18-plan16-gedcom7-export.md)):
`GET /api/export/gedcom?version=5.5.1|7.0&photos=true|false&anonymize_living=true|false`. Ohne
Angaben: 5.5.1, ohne Fotos, Lebende anonymisiert. Mit `photos=true` kommt ein Archiv (`.zip` bzw.
`.gdz`); die Zahl der Fotos steht im Antwort-Header `X-Stammbaum-Fotos`.

    # Frontend (zweites Terminal)
    cd frontend
    npm install
    npm test                             # Tests
    npm run dev                          # Entwicklungsserver → http://localhost:5173
    npm run build                        # danach liefert der Backend-Server die App selbst aus

Die API-Dokumentation zum Ausprobieren liegt unter `http://127.0.0.1:8000/docs`.

### Daten und Sicherung im Detail

Alle Daten liegen im Ordner `data/` (änderbar über die Umgebungsvariable `STAMMBAUM_DATA_DIR`).
Jeder Stammbaum ist ein eigener Ordner `data/baeume/<name-kennung>/` (folgt beim Umbenennen dem
Namen, die Kennung bleibt) mit `baum.json` (Name),
`stammbaum.db` (Datenbank inkl. Darstellungs-Einstellungen), `photos/` und `backups/`. Über das
Menü am Baumnamen oben in der Seitenleiste wechselst du zwischen Stammbäumen, legst neue an (leer, aus einer
Sicherung oder aus einer GEDCOM-Datei eines anderen Ahnenprogramms – auch als ZIP/GEDZIP mit Fotos), benennst um oder löschst (vorher Sicherung nach `data/geloeschte-baeume/`, dann
Papierkorb). Beim Start öffnet sich der zuletzt geöffnete Stammbaum (`data/programm.json`). Eine
ältere Ablage direkt in `data/` zieht beim ersten Start einmalig in „Mein Stammbaum“ um.

„Sicherung erstellen“ legt ein ZIP des geöffneten Stammbaums in dessen `backups/` ab und bietet es
zum Herunterladen an (im Programmfenster: „Speichern unter“-Dialog). Vor jedem Löschen von
Personen und vor jedem Wiederherstellen sichert die App automatisch (Anlass im Dateinamen).
„Wiederherstellen …“ holt eine Sicherung oder eine andere ZIP-Datei im laufenden Betrieb zurück –
geprüft, ganz oder gar nicht, mit Sicherheitskopie des vorherigen Stands. Details:
[Mehrere Stammbäume](docs/anleitung.md#mehrere-stammbäume) und
[Sicherung, Wiederherstellen, Notweg von Hand](docs/anleitung.md#sicherung-und-wiederherstellung).

## Lizenz

MIT – siehe [LICENSE](LICENSE). Die Beispielbilder der Testfamilie (`seed/fotos`) sind
KI-generiert und zeigen keine realen Personen.

### Verwendete Bibliotheken mit abweichender Lizenz

- [ELK.js](https://github.com/kieler/elkjs) (Baum-Layout) – Eclipse Public License 2.0.
  Wird unverändert als Bibliothek eingebunden; Quelltext und Lizenz siehe Projektseite.
- [fpdf2](https://github.com/py-pdf/fpdf2) (Satz der PDF-Berichte) – GNU LGPL 3.0. Wird
  unverändert als Python-Paket eingebunden und lässt sich austauschen; Quelltext und Lizenz
  siehe Projektseite.
- [Noto Sans](https://notofonts.github.io/) (Schrift der PDF-Berichte) – SIL Open Font License
  1.1, Lizenztext in `backend/stammbaum/assets/fonts/OFL.txt`.
