// Gruppen verschieben (Plan 6, Schritt 2): mehrere Karten markieren (Strg+Klick oder Rahmen mit
// Umschalt) und gemeinsam ziehen.
import { CARD_H, CARD_W, type Layout } from './layout';
import { snap, type Positions } from './positions';

/** Rechteck in Baum-Koordinaten, von Ecke (x1, y1) zu Ecke (x2, y2) – in beliebiger Richtung. */
export interface Rect {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

/** IDs aller sichtbaren Karten, die der Rahmen berührt (auch nur teilweise). */
export function cardsInRect(layout: Layout, rect: Rect): number[] {
  const left = Math.min(rect.x1, rect.x2);
  const right = Math.max(rect.x1, rect.x2);
  const top = Math.min(rect.y1, rect.y2);
  const bottom = Math.max(rect.y1, rect.y2);
  return layout.persons
    .filter((p) => p.x <= right && p.x + CARD_W >= left && p.y <= bottom && p.y + CARD_H >= top)
    .map((p) => p.id);
}

/**
 * Alle Karten um denselben Weg verschieben. Die gezogene Karte (`anchorId`) rastet am Raster ein
 * (außer `free`, z. B. mit Alt); die anderen gehen denselben Weg, damit die Anordnung der Gruppe
 * erhalten bleibt.
 */
export function moveGroup(
  from: Positions,
  anchorId: number,
  dx: number,
  dy: number,
  free: boolean,
): Positions {
  const anchor = from.get(anchorId)!;
  const place = (v: number) => (free ? Math.round(v) : snap(v));
  const stepX = place(anchor.x + dx) - anchor.x;
  const stepY = place(anchor.y + dy) - anchor.y;
  return new Map([...from].map(([id, p]) => [id, { ...p, x: p.x + stepX, y: p.y + stepY }]));
}

/** Karte zur Markierung hinzufügen oder wieder entfernen (neues Set). */
export function toggleMark(marked: Set<number>, id: number): Set<number> {
  const next = new Set(marked);
  if (!next.delete(id)) next.add(id);
  return next;
}
