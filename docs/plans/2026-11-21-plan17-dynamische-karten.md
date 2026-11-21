# Plan 17: Personenkarte mit Orten, Namensumbruch und dynamischer Höhe

Stand: 2026-11-21 · **FERTIG** (Tranchen A–C; 252 vitest, Browser geprüft)

## Ziel

Offene Wünsche 1 + 2 vom 2026-11-19:

1. Geburt und Tod je in eigener Zeile, mit Ort: „* 12.03.1920 Graz“ / „† 05.01.1990 Wien“.
2. Titel + Name umbrechen statt mit „…“ nach 22 Zeichen abzuschneiden.

Heute ist jede Karte fest 80 px hoch (`CARD_H`), das reicht dafür nicht.

## Entscheidungen (Nutzerwahl 2026-11-21)

1. **Dynamische Höhe** je Karte statt fest größer.
2. **Name höchstens 2 Zeilen**, danach „…“. Umbruch an Leerzeichen; ein einzelnes zu langes
   Wort wird gekürzt.
3. **Foto oben**, nicht mittig: Fotos und Namen einer Reihe liegen auf gleicher Höhe.
   Mindesthöhe bleibt 80 px (Platz fürs Foto).
4. **„Neu anordnen“ nach höchster Karte:** ELK bekommt für alle Karten die Höhe der höchsten
   Karte im Baum; Reihenabstand also gleichmäßig. Karten sind oben bündig, die Linien gehen von
   der jeweiligen Unterkante aus.

## Aufbau

- **Neu `lib/tree/cardContent.ts`** (reine Funktionen, gut testbar):
  - `nameLines(person)`: 1–2 Zeilen, Breite geschätzt über Zeichenzahl (heute 22 Zeichen).
  - `infoLines(person)`: Geburtsname, „* Datum Ort“, „† Datum Ort“, Beruf – leere entfallen,
    je Zeile gekürzt (heute 28 Zeichen). Ort ohne Datum: „* Graz“; ohne Datum und Ort keine
    Zeile (wie heute).
  - `cardHeight(person)`: max(80, letzte Grundlinie + 8). Grundlinien wie heute: Name 22
    (+18 für Zeile 2), Infozeilen danach je +16. Foto bleibt bei y = 40 (wie heute).
  - `lifeSpan()` bleibt für die Suche (SearchBox).
- **`layout.ts`:** `PersonNode` bekommt `h` (Höhe der Karte). `CARD_H` bleibt als Mindesthöhe.
- **Alle Stellen mit `CARD_H` für eine bestimmte Karte** nehmen `node.h`:
  `positions.ts` (buildLayout: Kanten, Knotenpunkte, Größe; Überlappung; `rowStep`),
  `elkLayout.ts` (Blockhöhe/Ports = höchste Karte im Baum, `h` je Person),
  `edges.ts` (Linienstart Unterkante, `anchor`), `group.ts` (Rechteckauswahl),
  `TreeView.svelte` (Zentrieren), `PersonCard.svelte` (Rahmen, Blattform, Foto oben,
  Ausklapp-Knöpfe an der Unterkante).
- **Bild-Export** nutzt die Layout-Größe – prüfen, dass nichts abgeschnitten wird.

## Tranchen

- **A – Karteninhalt:** `cardContent.ts` + Tests (Umbruch, Orte, Höhe). Noch keine sichtbare
  Änderung.
- **B – Höhe im Layout und auf der Karte:** `h` durchreichen, PersonCard umbauen, Tests
  anpassen; Browser-Prüfung (Klassisch und Äste, lange Namen, Karten ohne Daten, Bild-Export).
- **C – Doku:** `docs/anleitung.md`, `docs/design.md`; offene Wünsche abhaken.

## Risiken

- Gespeicherte Positionen (Plan 5) liegen im alten Reihenabstand (168 px). Eine Karte mit
  6 Zeilen ist ~130 px hoch – der Knotenpunkt liegt trotzdem zwischen Unterkante und nächster
  Reihe (`buildLayout` rechnet die Mitte). Bei Bedarf hilft „Neu anordnen“.
- Breitenschätzung über Zeichenzahl ist ungenau (schmale/breite Buchstaben) – wie bisher.

## Sicherheit

Keine neuen Eingabewege; nur Darstellung vorhandener Daten (Svelte maskiert Text).
