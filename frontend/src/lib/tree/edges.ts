// Rechtwinklige Verbindungslinien: Partner → Knotenpunkt → Kinder.
// Funktioniert mit jedem Layout, das Personen und Knotenpunkte positioniert.
import type { Tree } from '../types';
import { CARD_H, CARD_W, type Layout } from './layout';

export interface EdgePath {
  key: string;
  kind: 'partner' | 'child';
  d: string;
  /** Linienbreite; fehlt sie, gilt die Standardbreite der Darstellung. */
  width?: number;
}

export function familyPaths(tree: Tree, layout: Layout): EdgePath[] {
  const nodes = new Map(layout.persons.map((n) => [n.id, n]));
  const junctions = new Map(layout.families.map((j) => [j.id, j]));
  const paths: EdgePath[] = [];

  for (const family of tree.families) {
    const j = junctions.get(family.id);
    if (!j) continue;
    for (const partnerId of [family.partner1_id, family.partner2_id]) {
      const p = partnerId === null ? undefined : nodes.get(partnerId);
      if (!p) continue;
      const px = p.x + CARD_W / 2;
      paths.push({
        key: `${family.id}-p${partnerId}`,
        kind: 'partner',
        d: `M ${px} ${p.y + CARD_H} V ${j.y} H ${j.x}`,
      });
    }
    for (const { child_id } of family.children) {
      const c = nodes.get(child_id);
      if (!c) continue;
      const busY = j.y + (c.y - j.y) / 2;
      paths.push({
        key: `${family.id}-c${child_id}`,
        kind: 'child',
        d: `M ${j.x} ${j.y} V ${busY} H ${c.x + CARD_W / 2} V ${c.y}`,
      });
    }
  }
  return paths;
}

/** Astbreite: an der ältesten Generation am dicksten, nach oben dünner, nie unter 2 px. */
export function branchWidth(generation: number): number {
  return Math.max(2, 10 - 2.5 * generation);
}

/** Geschwungene Linie (kubische Bezier-Kurve), senkrecht an beiden Enden. */
function curve(x1: number, y1: number, x2: number, y2: number): string {
  const mid = (y1 + y2) / 2;
  return `M ${x1} ${y1} C ${x1} ${mid} ${x2} ${mid} ${x2} ${y2}`;
}

/** Ankerpunkt einer Karte: Mitte der Kante, die zum Knotenpunkt zeigt. */
function anchor(node: { x: number; y: number }, towardY: number): [number, number] {
  return [node.x + CARD_W / 2, towardY < node.y ? node.y : node.y + CARD_H];
}

// Astlinien für „Baum mit Ästen“: geschwungen, Breite nach Generation. Die Kanten werden
// abhängig von der Lage des Knotenpunkts gewählt – funktioniert also in beiden Richtungen.
export function branchPaths(tree: Tree, layout: Layout): EdgePath[] {
  const nodes = new Map(layout.persons.map((n) => [n.id, n]));
  const junctions = new Map(layout.families.map((j) => [j.id, j]));
  const paths: EdgePath[] = [];

  for (const family of tree.families) {
    const j = junctions.get(family.id);
    if (!j) continue;
    for (const partnerId of [family.partner1_id, family.partner2_id]) {
      const p = partnerId === null ? undefined : nodes.get(partnerId);
      if (!p) continue;
      const [x, y] = anchor(p, j.y);
      paths.push({
        key: `${family.id}-p${partnerId}`,
        kind: 'partner',
        d: curve(x, y, j.x, j.y),
        width: branchWidth(p.generation),
      });
    }
    for (const { child_id } of family.children) {
      const c = nodes.get(child_id);
      if (!c) continue;
      const [x, y] = anchor(c, j.y);
      paths.push({
        key: `${family.id}-c${child_id}`,
        kind: 'child',
        // Halbe Generation: Der Ast verjüngt sich zwischen Eltern und Kind.
        d: curve(j.x, j.y, x, y),
        width: branchWidth(c.generation - 0.5),
      });
    }
  }
  return paths;
}
