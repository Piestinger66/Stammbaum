// Gruppen verschieben (Plan 6, Schritt 2): mehrere Karten markieren (Strg+Klick oder Rahmen mit
// Umschalt) und gemeinsam ziehen.
import { CARD_W, nodeH, type Layout } from './layout';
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
    .filter((p) => p.x <= right && p.x + CARD_W >= left && p.y <= bottom && p.y + nodeH(p) >= top)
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

// --- Gruppen bearbeiten (Plan 6, Schritt 3a): ausrichten und verteilen ---

export type AlignMode = 'left' | 'hcenter' | 'right' | 'top' | 'vcenter' | 'bottom';

/**
 * Markierte Karten an einer gemeinsamen Kante oder Mitte ausrichten. Bezug ist der Rahmen um alle
 * markierten Karten (wie in Grafikprogrammen). Liefert nur die markierten Karten.
 */
export function alignGroup(from: Positions, ids: Set<number>, mode: AlignMode): Positions {
  const cards = [...from].filter(([id]) => ids.has(id));
  const xs = cards.map(([, p]) => p.x);
  const ys = cards.map(([, p]) => p.y);
  const left = Math.min(...xs);
  const right = Math.max(...xs); // linke Kante der rechtesten Karte (alle gleich breit)
  const top = Math.min(...ys);
  const bottom = Math.max(...ys);
  const target: Record<AlignMode, ['x' | 'y', number]> = {
    left: ['x', left],
    right: ['x', right],
    hcenter: ['x', snap((left + right) / 2)],
    top: ['y', top],
    bottom: ['y', bottom],
    vcenter: ['y', snap((top + bottom) / 2)],
  };
  const [axis, value] = target[mode];
  return new Map(cards.map(([id, p]) => [id, { ...p, [axis]: value }]));
}

/**
 * Markierte Karten mit gleichen Abständen verteilen: die äußeren bleiben, die anderen rücken
 * dazwischen, in ihrer bisherigen Reihenfolge. Ab drei Karten, sonst leeres Ergebnis.
 */
export function distributeGroup(from: Positions, ids: Set<number>, axis: 'x' | 'y'): Positions {
  const cards = [...from].filter(([id]) => ids.has(id)).sort(([, a], [, b]) => a[axis] - b[axis]);
  if (cards.length < 3) return new Map();
  const first = cards[0][1][axis];
  const step = (cards[cards.length - 1][1][axis] - first) / (cards.length - 1);
  // Gerundet statt eingerastet: gleiche Abstände sind hier wichtiger als das Raster.
  return new Map(cards.map(([id, p], i) => [id, { ...p, [axis]: Math.round(first + i * step) }]));
}
