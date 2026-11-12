# Plan 6: Gestaltung – in kleinen Schritten

> **Für ausführende Agenten:** Schritt für Schritt umsetzen, nach jedem Schritt Kontrollpunkt mit
> dem Nutzer. **Commits und Pushes nur nach Freigabe** (CLAUDE.md). Neue Funktionen auch in
> `docs/anleitung.md` beschreiben.

**Vorgehen (Nutzer, 2026-11-11):** kleine, abgeschlossene Schritte statt eines großen Plans. Jeder
Schritt wird vor der Umsetzung kurz abgestimmt (Detailfragen mit Empfehlung) und hier ergänzt.

## Schritte

1. [x] **Fokus-Hervorhebung** der ausgewählten Person (Entscheidungen siehe unten)
2. [x] Gruppen verschieben (mehrere Karten gemeinsam)
3. [x] Editierfunktionen für ganze Gruppen
4. [x] Freie Texte auf der Zeichenfläche
5. [x] Hintergrundbild je Ansicht
6. [x] Bild der aktuellen Ansicht exportieren (PNG / SVG / PDF)

Reihenfolge ab Schritt 2 wird jeweils mit dem Nutzer abgestimmt.

---

## Schritt 1: Fokus-Hervorhebung

**Entscheidungen des Nutzers (2026-11-11):** Fokus-Modus. Die ausgewählte Person, ihre Partner,
**Eltern und Kinder** bleiben kräftig, ihre Linien werden dick in der Markierungsfarbe gezeichnet
(Kinder kräftig, Eltern etwas heller), alles andere blass (~35 %). Gilt für Klassisch und Äste.

**Festlegung:** Ein Klick ins Leere hebt nur die Hervorhebung auf. Ein offenes Formular bleibt offen
(keine ungespeicherten Eingaben verlieren). Die nächste Auswahl einer Person hebt wieder hervor.

- [x] `lib/tree/focus.ts` (+ Test): `focusOf(tree, personId)` → Personen im Fokus (Person, Partner,
      Kinder, Eltern), Knotenpunkte im Fokus, Einstufung jeder Linie (`down` = eigene Familie zu den
      Kindern, `up` = Eltern zur Person, sonst blass). Geschwister bleiben blass
- [x] `TreeView`/`PersonCard`: blasse Karten, Linien und Knotenpunkte; hervorgehobene Linien in
      `--selected`, bei Klassisch 3 px. Klick auf den Hintergrund → Fokus aus
- [x] `App.svelte`: Fokus folgt der Auswahl einer Person, Hintergrundklick hebt ihn auf
- [x] Im Browser prüfen (beide Darstellungen), Anleitung ergänzen, ROADMAP abhaken

## Schritt 2: Gruppen verschieben

**Entscheidungen des Nutzers (2026-11-11):** Auswahl per **Strg+Klick** und per **Rahmen mit
Umschalt** auf freier Fläche. Eine markierte Karte ziehen → alle markierten wandern mit.

**Festlegungen:** Normaler Klick auf eine Karte, Klick ins Leere oder Esc heben die Markierung auf.
Der Rahmen erfasst jede berührte Karte; Umschalt+Strg fügt hinzu. Die gezogene Karte rastet ein,
die anderen gehen denselben Weg. Ein Gruppenzug = ein Rückgängig-Schritt.

- [x] `lib/tree/group.ts` (+ Test): `cardsInRect`, `moveGroup`, `toggleMark`
- [x] `TreeView`: Strg+Klick markiert statt auszuwählen; Ziehen markierter Karten bewegt die Gruppe;
      Umschalt+Ziehen auf freier Fläche zeichnet den Rahmen; `PersonCard` gestrichelt bei Markierung
- [x] `App.svelte`: Markierungszustand, Gruppenzug mit Rückgängig und Speichern, Esc/Klick ins Leere
- [x] Im Browser: Strg+Klick, Gruppenzug, Strg+Z, Esc geprüft; Rahmen nur mit nachgestellten
      Zeiger-Ereignissen (das Testwerkzeug schickt Umschalt beim Ziehen nicht mit)

## Schritt 3: Gruppen bearbeiten

**Entscheidungen des Nutzers (2026-11-12):** drei Teile, nacheinander umgesetzt: **3a Ausrichten/
Verteilen**, **3b Kartenfarbe je Gruppe**, **3c Gruppe löschen**. (Felder gemeinsam setzen: nicht gewünscht.)

**Festlegung:** Seitenleiste „n Karten markiert“ erscheint ab zwei markierten Karten (vor allen
anderen Panels); × bzw. Esc hebt die Markierung auf.

### 3a Ausrichten/Verteilen

- [x] `lib/tree/group.ts` (+ Test): `alignGroup` (Links/Mitte/Rechts/Oben/Mitte/Unten, Bezug =
      Rahmen der Markierten, Mitte eingerastet), `distributeGroup` (ab 3 Karten, äußere bleiben,
      gerundet statt eingerastet für exakt gleiche Abstände)
- [x] `GroupPanel.svelte`, `App.applyGroup`: ein Rückgängig-Schritt je Aktion, sofort gespeichert
- [x] Im Browser geprüft: 4 Karten markiert, Oben + Waagerecht, 2× Strg+Z stellt alles her, Esc

### 3b Kartenfarbe

**Entscheidungen des Nutzers (2026-11-12):** Farbe **je Ansicht**, als **kräftiger Rand** (Geschlechts-
farbe bleibt), Auswahl aus **8 Farben + eigene Farbe** und „Farbe entfernen“.

**Festlegungen:** Kein Rückgängig für Farben (dafür „Farbe entfernen“). Markierung und Auswahl
überdecken den Farbrand, solange sie aktiv sind. Duplizieren übernimmt die Farben.

- [x] Backend: Spalte `view_position.color` (Migration `eb29d3e86009`), `PUT /api/views/{id}/colors`
      `{person_ids, color}`; Positionen speichern lässt die Farbe unberührt (vorher `merge`, jetzt
      gezieltes Aktualisieren); Farbe in `GET` und beim Duplizieren (+ Tests)
- [x] `PersonCard` (Rand über CSS-Variable `--group`), `TreeView`/`App` (`colors`-Map),
      `GroupPanel` mit Palette, eigener Farbe, „Farbe entfernen“
- [x] Im Browser: 3 Karten grün, gespeichert, Rand sichtbar; Testfarbe danach wieder entfernt

### 3c Gruppe löschen

**Entscheidungen des Nutzers (2026-11-12):** **endgültig** löschen (nicht nur aus der Ansicht
ausblenden), mit **Rückfrage samt Namen** und **automatischer Sicherung** vorher.

- [x] Backend: `POST /api/persons/delete {person_ids}`: prüft erst alle IDs (sonst 404, keine
      Sicherung), legt dann die Sicherung an und löscht in einer Transaktion; `delete_person` nutzt
      jetzt `delete_persons` (+ Tests)
- [x] `nameList` (+ Test), `GroupPanel`-Knopf, `App.deleteGroup` mit Hinweis auf die Sicherung
- [x] Im Browser: zwei Wegwerf-Personen angelegt, markiert, gelöscht; Sicherung angelegt

## Schritt 4: Freie Texte

**Entscheidungen des Nutzers (2026-11-11):** Texte **je Ansicht**; Gestaltung **Größe** (3 Stufen),
**Fett/Kursiv**, **eigene Farbe**, **Rahmen mit Hintergrund**; Bearbeiten in der **Seitenleiste**.

- [x] Backend: Tabelle `view_text` (Migration `f4dec0993396`), `POST/PUT/DELETE
      /api/views/{id}/texts`, Texte in `GET /api/views/{id}`, beim Duplizieren mitkopiert (+ Tests)
- [x] `lib/tree/texts.ts` (+ Test): Schriftgrößen, geschätzte Kastengröße (SVG misst nicht vorab)
- [x] `TreeView`: Texte zeichnen (Zeilen als tspan, Rahmen), ziehen mit Raster; `TextPanel.svelte`
- [x] `App.svelte`: Texte laden/anlegen/ändern/löschen; Rückgängig gemeinsam mit Karten
- [x] Im Browser geprüft: anlegen, zweizeilig, Groß/Fett/Rahmen, ziehen, Strg+Z, Speichern

## Schritt 5: Hintergrundbild

**Entscheidungen des Nutzers (2026-11-12):** **automatisch einpassen** (deckt alle Karten ab,
Seitenverhältnis bleibt, Überstand abgeschnitten) und **Deckkraft-Regler** mit Start 40 %.

**Festlegungen:** Bedienung im Panel „Darstellung“. Datei im Fotoordner (`bg<Ansicht>-<hex>.<ext>`),
dadurch automatisch in jeder Sicherung. Prüfung/Bereinigung wie bei Fotos, Verkleinerung auf
max. 4096 px. Duplizieren kopiert die Datei, Löschen der Ansicht entfernt sie.

- [x] Backend: `view.background_path`/`background_opacity` (Migration `9b6c5124a572`),
      `PUT/GET/DELETE /api/views/{id}/background`, Deckkraft per `PATCH`, `services/backgrounds.py`;
      `photos.load_clean`/`write_image` herausgelöst (+ Tests)
- [x] `TreeView`: `<image>` über `layout`-Rahmen, `slice`, ohne Zeiger-Ereignisse;
      `AppearancePanel`: Bild wählen/ersetzen/entfernen, Deckkraft-Regler (live, beim Loslassen speichern)
- [x] Im Browser: Upload, Regler gespeichert, Bild im SVG-Export eingebettet; Testbild danach entfernt
- [x] Nachtrag (Nutzerwunsch): Panel zeigt **Fläche und Seitenverhältnis** der Ansicht (`aspectRatio` in
      `lib/format.ts` + Test), damit man ein passendes Bild suchen/generieren kann

## Schritt 6: Bildexport

**Entscheidungen des Nutzers (2026-11-12):** PNG, SVG und **echtes PDF** (neue Pakete `jspdf` 4.2.1,
`svg2pdf.js` 2.9.0, nur bei Bedarf nachgeladen). Im Bild steht die **ganze Ansicht** mit Rand,
Zoom und Ausschnitt spielen keine Rolle.

**Festlegungen:** Fokus, Markierung, Klapp-Schalter und Warnzeichen fehlen im Bild. PNG in doppelter
Auflösung (begrenzt auf die Canvas-Größe des Browsers). PDF: eine Seite in Bildgröße. Dateiname = Ansichtsname.

- [x] Backend: `POST /api/files/save-image?format=&name=` (nur im Fenster): prüft Dateisignatur und
      Größe (max. 50 MB), Pfad nur aus dem Dialog, Namensvorschlag bereinigt (+ Tests)
- [x] `lib/export/image.ts` (+ Test): Klon des Baum-SVG mit festgeschriebenen Stilen und
      eingebetteten Fotos, daraus SVG/PNG/PDF; `saveImage` in `lib/api/files.ts`
- [x] Toolbar-Auswahl „Bild exportieren …“, `TreeView.element()`, `App.exportImage`
- [x] Im Browser geprüft: alle drei Formate erzeugt, PNG und PDF angesehen (Fotos rund
      zugeschnitten, Texte mit Rahmen, keine Schalter). Programmfenster nur per Backend-Tests

## Abweichungen

- Schritt 1: Zusätzlich hebt **Esc** die Hervorhebung auf (Tastatur-Gegenstück zum Klick ins
  Leere, außer in Eingabefeldern). Hervorgehobene Linien werden zuletzt gezeichnet, damit sie über
  den blassen liegen. Bei Äste bleibt die Astbreite, nur Farbe/Deckkraft ändern sich.
- Schritt 2: `setPointerCapture` abgesichert (wirft, wenn der Zeiger nicht mehr aktiv ist).
  Drag-Schnittstelle von TreeView auf Positionen-Maps umgestellt (`ondragmove(changes)`,
  `ondragend(from, to)`), damit Einzel- und Gruppenzug denselben Weg nehmen.
- Schritt 4: Texte werden (noch) nicht mit Kartengruppen markiert. Rückgängig-Verlauf auf
  `{ persons?, texts? }` verallgemeinert. Beim Wechsel Klassisch ↔ Äste werden Texte mitgespiegelt
  (nicht im Plan, sonst stünden sie neben den falschen Karten).
- Schritt 4, Nachtrag (Nutzerwunsch): **Ausrichtung** Links/Mitte/Rechts (Spalte `align`,
  Migration `0ef49b45b0a7` mit Standard „left“ für bestehende Texte).
