# Plan 6: Gestaltung – in kleinen Schritten

> **Für ausführende Agenten:** Schritt für Schritt umsetzen, nach jedem Schritt Kontrollpunkt mit
> dem Nutzer. **Commits und Pushes nur nach Freigabe** (CLAUDE.md). Neue Funktionen auch in
> `docs/anleitung.md` beschreiben.

**Vorgehen (Nutzer, 2026-11-11):** kleine, abgeschlossene Schritte statt eines großen Plans. Jeder
Schritt wird vor der Umsetzung kurz abgestimmt (Detailfragen mit Empfehlung) und hier ergänzt.

## Schritte

1. [x] **Fokus-Hervorhebung** der ausgewählten Person (Entscheidungen siehe unten)
2. [ ] Gruppen verschieben (mehrere Karten gemeinsam)
3. [ ] Editierfunktionen für ganze Gruppen
4. [ ] Freie Texte auf der Zeichenfläche
5. [ ] Hintergrundbild je Ansicht
6. [ ] Bild der aktuellen Ansicht exportieren (PNG / SVG / PDF)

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

## Abweichungen

- Schritt 1: Zusätzlich hebt **Esc** die Hervorhebung auf (Tastatur-Gegenstück zum Klick ins
  Leere, außer in Eingabefeldern). Hervorgehobene Linien werden zuletzt gezeichnet, damit sie über
  den blassen liegen. Bei Äste bleibt die Astbreite, nur Farbe/Deckkraft ändern sich.
