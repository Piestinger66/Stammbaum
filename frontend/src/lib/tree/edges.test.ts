import { describe, expect, it } from 'vitest';
import { blankPerson } from '../actions';
import type { Tree } from '../types';
import { familyPaths } from './edges';
import { CARD_H, CARD_W, type Layout } from './layout';

const person = (id: number) => ({ ...blankPerson(), id, warnings: [], photo_url: null, photo_crop: null });
const tree: Tree = {
  persons: [person(1), person(2), person(3)],
  families: [
    {
      id: 10,
      partner1_id: 1,
      partner2_id: 2,
      kind: 'marriage',
      marriage_date: null,
      marriage_place: null,
      end_date: null,
      children: [{ child_id: 3, relation: 'birth' }],
      warnings: [],
    },
  ],
};

describe('familyPaths', () => {
  // Handgebautes Layout: Eltern nebeneinander, Kind darunter, Knotenpunkt dazwischen.
  const layout: Layout = {
    persons: [
      { id: 1, x: 0, y: 0, generation: 0 },
      { id: 2, x: 210, y: 0, generation: 0 },
      { id: 3, x: 105, y: 200, generation: 1 },
    ],
    families: [{ id: 10, x: 195, y: 120 }],
    width: 390,
    height: 280,
  };
  const paths = familyPaths(tree, layout);
  const at = (id: number) => layout.persons.find((n) => n.id === id)!;

  it('verbindet jeden Partner und jedes Kind mit dem Knotenpunkt', () => {
    expect(paths.filter((p) => p.kind === 'partner')).toHaveLength(2);
    expect(paths.filter((p) => p.kind === 'child')).toHaveLength(1);
  });

  it('beginnt Partnerlinien unten mittig an der Karte', () => {
    const p = at(1);
    const line = paths.find((e) => e.key === '10-p1')!;
    expect(line.d.startsWith(`M ${p.x + CARD_W / 2} ${p.y + CARD_H}`)).toBe(true);
  });

  it('endet Kindlinien oben mittig an der Karte', () => {
    const c = at(3);
    const line = paths.find((e) => e.key === '10-c3')!;
    expect(line.d.endsWith(`H ${c.x + CARD_W / 2} V ${c.y}`)).toBe(true);
  });
});
