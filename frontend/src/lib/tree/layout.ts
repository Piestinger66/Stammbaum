// Layout-Schnittstelle: Die Zeichenfläche kennt nur `Layout` (Positionen) –
// der Algorithmus dahinter ist austauschbar. Aktuell: ELK.js (siehe elkLayout.ts).
import type { Tree } from '../types';

// 250 statt 180: links sitzt das Foto, der Text behält trotzdem seine bisherige Breite.
export const CARD_W = 250;
export const CARD_H = 80;
export const MARGIN = 20;

/** Position einer Personenkarte (linke obere Ecke). */
export interface PersonNode {
  id: number;
  x: number;
  y: number;
  generation: number;
}

/** Knotenpunkt einer Familie – von hier laufen die Linien zu den Kindern. */
export interface FamilyNode {
  id: number;
  x: number;
  y: number;
}

export interface Layout {
  persons: PersonNode[];
  families: FamilyNode[];
  width: number;
  height: number;
}

export type LayoutEngine = (tree: Tree) => Layout | Promise<Layout>;

export const EMPTY_LAYOUT: Layout = { persons: [], families: [], width: 0, height: 0 };
