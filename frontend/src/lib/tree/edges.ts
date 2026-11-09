// Rechtwinklige Verbindungslinien: Partner → Knotenpunkt → Kinder.
// Funktioniert mit jedem Layout, das Personen und Knotenpunkte positioniert.
import type { Tree } from '../types';
import { CARD_H, CARD_W, type Layout } from './layout';

export interface EdgePath {
  key: string;
  kind: 'partner' | 'child';
  d: string;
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
