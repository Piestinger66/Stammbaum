// Layout-Schnittstelle: Die Zeichenfläche kennt nur `Layout` (Positionen) –
// der Algorithmus dahinter ist austauschbar. Aktuell: ELK.js (siehe elkLayout.ts).
import type { Tree } from '../types';

// 250 statt 180: links sitzt das Foto, der Text behält trotzdem seine bisherige Breite.
export const CARD_W = 250;
/** Mindesthöhe einer Karte (Platz fürs Foto); die tatsächliche Höhe steht in `PersonNode.h`. */
export const CARD_H = 80;
export const MARGIN = 20;
/** Größe eines Familien-Knotenpunkts (ELK-Knoten). */
export const JUNCTION = 8;

/** Position einer Personenkarte (linke obere Ecke). */
export interface PersonNode {
  id: number;
  x: number;
  y: number;
  generation: number;
  /** Höhe der Karte (Plan 17: wächst mit dem Inhalt); fehlt sie, gilt CARD_H. */
  h?: number;
}

/** Höhe einer Karte im Layout. */
export const nodeH = (n: { h?: number }) => n.h ?? CARD_H;

/** Knotenpunkt einer Familie – von hier laufen die Linien zu den Kindern. */
export interface FamilyNode {
  id: number;
  x: number;
  y: number;
}

export interface Layout {
  persons: PersonNode[];
  families: FamilyNode[];
  /** Linke obere Ecke des Inhalts (inkl. Rand) – frei verschobene Karten können ins Negative. */
  x: number;
  y: number;
  width: number;
  height: number;
}

export type LayoutEngine = (tree: Tree) => Layout | Promise<Layout>;

export const EMPTY_LAYOUT: Layout = { persons: [], families: [], x: 0, y: 0, width: 0, height: 0 };
