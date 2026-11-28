# Plan 21: Veröffentlichung von Version 1.0 auf GitHub (Phase 4)

Stand: 2026-11-28 · **FERTIG** – veröffentlicht als [v1.0.0](https://github.com/Piestinger66/Stammbaum/releases/tag/v1.0.0) · Tranche A umgesetzt (Datenschutz-Durchsicht, siehe Ergebnis dort) · Tranche B umgesetzt (README neu: Bilder in `docs/bilder/` per Headless-Edge aus der Testfamilie, Funktionsliste, Schnellstart mit winget/git/npm ci/uv, KI-Abschnitt mit Beispiel-Anfrage, Plattformen, Grenzen, Fehler melden; „Entwicklung“ nach hinten) · Tranche C umgesetzt (`AGENTS.md`, Frischtest bestanden – Ergebnis dort) · Tranche D umgesetzt (Sicherheitsprüfung ohne Befund – Ergebnis dort) · Tranche E umgesetzt (Version 1.0.0, Test `test_version.py` hält Paket, `__version__` und Oberfläche gleich; Release-Text unten)

**Ziel:** Ahnengrün als Version 1.0 öffentlich auf GitHub. Jeder kann den Quellcode
herunterladen und das Programm selbst bauen und starten – von Hand nach README oder mit einem
KI-Assistenten seiner Wahl (Claude, ChatGPT o. ä.). Familiendaten sind nicht enthalten; jeder legt
seine eigenen Stammbäume an (zum Ausprobieren: „Testfamilie laden …“).

**Einordnung:** Phase 4. Der **Installer ist auf unbestimmte Zeit verschoben** (Nutzerwahl
2026-11-28). Vorher erledigt: Programmfenster als Standardstart, zweiter Start holt das Fenster
nach vorne, `index.html` ohne Cache (Commit 7b59563).

**Technik:** keine neuen Abhängigkeiten. Werkzeuge: git, `gh` (GitHub-CLI), pytest, vitest.

---

## Entscheidungen (Nutzerwahl 2026-11-28)

1. **Statt Installer:** Veröffentlichung des Quellcodes; Bauen/Starten macht jeder selbst.
2. **KI-Unterstützung:** Die Anleitung ist so geschrieben, dass ein KI-Assistent sie Schritt für
   Schritt mit dem Nutzer abarbeiten kann; zusätzlich eine Hinweisdatei `AGENTS.md` für
   KI-Werkzeuge im Repo.
3. **Repo öffentlich stellen** und Release anlegen geschieht erst am Ende und **nur nach
   ausdrücklicher Zustimmung** des Nutzers (oder er klickt es selbst).

4. **Git-Historie bleibt unverändert** (in Tranche A entschieden): Zwei echte Namen stehen nur in
   einer alten Beispieltabelle der Anleitung (Commit `8bfdd5a`), ohne weitere Personendaten.
5. **Autor-Adresse:** künftige Commits in diesem Repo mit GitHubs noreply-Adresse
   (`git config --local user.email`); alte Commits behalten die bisherige Adresse.
6. **Testfotos** (`seed/fotos`): KI-generiert, frei nutzbar, bleiben im Repo; README nennt sie
   „KI-generierte Beispielbilder“.

Nicht in Version 1.0: Installer, Code-Signatur, Update-Hinweis im Programm, automatischer Bau
(GitHub Actions), Unterstützung für Linux/macOS über „ungetestet“ hinaus.

## Tranchen (je ein Commit)

### A – Datenschutz-Durchsicht

- Beispiel in `docs/anleitung.md` („Familienbesitz Licen“) durch erfundenen Namen ersetzen.
- Alle versionierten Dateien und die ganze Historie (`git log --all -p`) nach persönlichen Daten
  durchsuchen: echte Namen aus den eigenen Stammbäumen (Liste der Familiennamen vom Nutzer bzw.
  aus `data/` lesen, aber nur zum Abgleich – nichts davon ins Repo), Pfade mit Benutzernamen,
  E-Mail-Adressen, Zugangsdaten/Token, Dateien aus `data/`, `testdata/`, Fotos.
- Prüfen, dass `.gitignore` alles Lokale abdeckt (`data/`, `testdata/`, `.claude/`,
  `CLAUDE-SECURITY-*`, Build-Ordner).
- Testfotos in `seed/fotos`: Herkunft klären (dürfen sie öffentlich sein?).
- Die beiden offenen Entscheidungen oben mit dem Nutzer klären; falls Umschreiben gewählt:
  eigener Schritt mit Sicherung des Repos, `git filter-repo`, Force-Push nur mit Zustimmung.

**Ergebnis (2026-11-28):** Nachnamen aller eigenen Stammbäume (ohne Testfamilie, nur lesend aus
`data/`) gegen alle Dateien und `git log --all -G` abgeglichen: echte Treffer nur „Licen“ und
„Luznik“ in `docs/anleitung.md` (Beispieltabelle Quelle/Beleg) → durch „Berger“/„Lindner“ aus der
Testfamilie ersetzt. Keine Benutzerpfade, Mail-Adressen, Schlüssel/Token, Datenbanken, Sicherungen
oder GEDCOM-Dateien in Dateien oder Historie. `.gitignore` ergänzt um
`.claude/settings.local.json` und `CLAUDE-SECURITY-*/` (lag bisher nur durch globale bzw.
ordnereigene Regeln außen vor).

### B – README für Fremde

- Neuer Anfang: was Ahnengrün ist und kann (kurze Liste), 2–3 Bildschirmfotos aus der
  Testfamilie (`docs/bilder/`), Hinweis „Daten bleiben auf dem eigenen Rechner“.
- **Schnellstart Windows** Schritt für Schritt: uv und Node.js LTS installieren (`winget`-Befehle),
  Repo herunterladen (git clone oder ZIP), `uv sync`, `npm ci` + `npm run build`,
  `uv run stammbaum-fenster`, Desktop-Verknüpfung mit `uv run stammbaum-verknuepfung`.
- **Mit einem KI-Assistenten einrichten:** Beispiel-Anfrage zum Kopieren („Hilf mir, Ahnengrün
  aus <Repo-Adresse> auf Windows zu installieren …“), Hinweis auf `AGENTS.md`.
- Plattformen: Windows 10/11 getestet; Linux/macOS ungetestet (Browserbetrieb sollte laufen,
  Programmfenster braucht dort GTK/Qt).
- Abschnitt „Entwicklung“ bleibt, rückt nach hinten. „Bekannte Grenzen“ prüfen und ergänzen
  (nicht im Internet hosten, keine Mehrbenutzer, Sicherungen selbst aufbewahren).
- Kurzer Abschnitt „Fehler melden“ (GitHub-Issues; Sicherheitslücken nicht öffentlich, sondern
  über GitHubs „Report a vulnerability“).

### C – AGENTS.md und Frischtest

- `AGENTS.md`: Aufbau (backend/frontend/seed/docs), Befehle für Einrichtung, Start, Tests;
  Regeln (UI deutsch, Code englisch; Echtdaten nie anfassen; Datenordner per
  `STAMMBAUM_DATA_DIR`); typische Stolpersteine (Windows-Store-`python`, fehlendes Node).
- **Frischtest:** Repo in einen leeren Ordner klonen, genau nach README einrichten, mit leerem
  Datenordner starten, Testfamilie laden. Alles, was hakt, in README/AGENTS.md nachbessern.
  Ergebnis im Plan festhalten.

**Ergebnis Frischtest (2026-11-28):** Repo (Stand bc3144d) in leeren Scratchpad-Ordner geklont
(per SSH, solange privat; HTTPS ohne Anmeldung geht erst nach dem Öffentlichstellen), dann genau
die README-Befehle: `npm ci` (19 s), `npm run build`, `uv sync` (zusammen ~23 s), alle ohne Fehler.
Start wie per Doppelklick (`.venv\Scripts\stammbaum-start.exe`): Fenster „Mein Stammbaum –
Ahnengrün“, leerer Baum in `data/baeume` des Klons angelegt. Browserbetrieb aus dem Klon:
„Testfamilie laden“ → 31 Personen, 3 Fotos, Baum gezeichnet. Nachgebessert: Hinweis, dass
npm-Warnungen zu `install-scripts` harmlos sind. **Nicht geprüft** (auf diesem Rechner nicht
nachstellbar): `winget`-Installation von uv/Node/Git auf einem leeren PC, `uv sync` ohne
vorhandenes Python (uv lädt es dann selbst), `stammbaum-verknuepfung` (hätte die echte
Desktop-Verknüpfung überschrieben). Die prüfbaren Befehle aus `AGENTS.md` laufen sauber
(ruff check/format, `npm run check`: 0 Fehler).

### D – Sicherheitsprüfung vor dem Release

- `/security-review` bzw. Claude Security über den Stand anbieten (Checkliste
  „sicheres Programmieren“, Punkt 4). Befunde beheben, eigener Commit je Befund.
- Zusätzlich: Suche nach Geheimnissen im Repo und in der Historie (Token, Schlüssel, `.env`).

**Ergebnis (2026-11-28):** Claude Security, „Scan changes“ über die 48 Commits seit dem letzten
Vollscan (`e83d34b..31a123b`, 137 Dateien, Stufe medium): 7 von 7 Prüfern zurück, **0 Befunde**,
Status „verified“, Dauer 105 s. Bericht lokal in `CLAUDE-SECURITY-20261128-152342/` (nicht im
Repo). Geheimnis-Suche (Token, Schlüssel, `.env`, Datenbanken, Sicherungen) über Dateien und ganze
Historie schon in Tranche A ohne Treffer.

### E – Version 1.0.0 und Abschluss der Doku

- Version 1.0.0 in `backend/pyproject.toml` und `frontend/package.json` (`uv lock`).
- ROADMAP: Installer „verschoben“, Veröffentlichung abhaken; Plan 21 als FERTIG markieren.
- Text für die Release-Seite (was drin ist, Schnellstart-Verweis, bekannte Grenzen) als
  Entwurf in diesem Plan.
- Tag `v1.0.0` erst anlegen, wenn E committet ist.

**Entwurf Release-Text `v1.0.0`:**

> ## Ahnengrün 1.0 – erste öffentliche Version
>
> Ahnengrün ist ein Programm für den eigenen Familienstammbaum, das komplett auf deinem Rechner
> läuft – ohne Cloud, ohne Konto.
>
> **Was drin ist**
> - Personen und Familien erfassen, auch mit ungefähren Daten; Fotos mit Bildausschnitt;
>   Warnzeichen bei widersprüchlichen Angaben
> - Stammbaum frei gestalten: Ansichten, Karten verschieben, Texte, Darstellungen, Farben,
>   Hintergrundbild, Zweige ein- und ausblenden
> - Quellen und Belege mit Scans, Ortsverzeichnis, Rechercheaufgaben
> - GEDCOM 5.5.1 und 7.0 importieren und exportieren (auch mit Fotos als ZIP/GEDZIP), lebende
>   Personen beim Export anonymisierbar
> - Bild-Export (PNG, SVG, PDF), mehrere Stammbäume, Sicherung und Wiederherstellen
> - „Testfamilie“ zum Ausprobieren
>
> **Installieren:** Es gibt (noch) kein Setup. Ahnengrün wird mit uv und Node.js selbst gebaut –
> Schritt für Schritt im [Schnellstart im README](README.md#schnellstart-windows-1011), gern mit
> Hilfe eines KI-Assistenten. Den Quellcode gibt es unten als ZIP; empfohlen ist `git clone`,
> weil dann das Aktualisieren mit einem Befehl geht.
>
> **Bekannte Grenzen:** getestet unter Windows 10/11 (Linux/macOS ungetestet); für eine Person
> an einem Rechner; nicht im Netz betreiben. Details im README.
>
> Fehler bitte als Issue melden, Sicherheitslücken vertraulich über „Report a vulnerability“.

### F – Veröffentlichen (nur mit ausdrücklicher Zustimmung)

- Push von main und Tag.
- Repo auf „öffentlich“ stellen, Beschreibung und Themen setzen, „Private vulnerability
  reporting“ einschalten.
- Release `v1.0.0` mit dem Text aus E anlegen (GitHub hängt den Quellcode als ZIP an).
- Kontrolle: Repo-Seite ohne Anmeldung aufrufen, README und Bilder sichtbar, ZIP lädt.

**Ergebnis (2026-11-28, mit Zustimmung des Nutzers):** Repo öffentlich, Beschreibung und Themen
(genealogy, family-tree, gedcom, fastapi, svelte, desktop-app) gesetzt, „Private vulnerability
reporting“ eingeschaltet. Tag `v1.0.0` (annotiert, auf 6a7ad0e) gepusht, Release „Ahnengrün 1.0“
als „Latest“ mit dem Text aus Tranche E (Link zum Schnellstart als volle URL). Kontrolle ohne
Anmeldung: Repo-Seite, Release-Seite, Bilder, `AGENTS.md` und ZIP (1,3 MB) liefern 200;
`git clone` per HTTPS ohne Zugangsdaten klappt.

## Sicherheit

- **Neue Eingabewege:** keine – die Veröffentlichung ändert das Programm nicht. Die Risiken
  liegen bei den **Inhalten** (persönliche Daten, Geheimnisse in Dateien oder Historie) →
  Tranche A und D.
- Öffentlicher Code erleichtert Angreifern die Suche nach Lücken → Sicherheitsprüfung vor dem
  Release (D); bestehender Schutz bleibt: Server nur auf 127.0.0.1, Sitzungsgeheimnis je Start,
  Pflicht-Header, strikte Origin-Prüfung, Prüfung fremder Sicherungen/Datenbanken.
- README sagt klar: nicht im Netz hosten (keine Benutzeranmeldung).
- Sicherheitslücken werden privat gemeldet (GitHub-Funktion), nicht als öffentliches Issue.
