import { describe, expect, it } from 'vitest';
import { loadTestFamily, personId } from '../test/testFamily';
import { elkLayout } from './elkLayout';
import { CARD_H, CARD_W, EMPTY_LAYOUT } from './layout';

const tree = loadTestFamily();
const layout = await elkLayout(tree);
const node = (key: string) => layout.persons.find((n) => n.id === personId(key))!;

describe('elkLayout mit der Testfamilie', () => {
  it('platziert jede Person genau einmal', () => {
    const ids = layout.persons.map((n) => n.id).sort((a, b) => a - b);
    expect(ids).toEqual(tree.persons.map((p) => p.id).sort((a, b) => a - b));
  });

  it('lässt Karten nicht überlappen', () => {
    for (const a of layout.persons) {
      for (const b of layout.persons) {
        if (a.id >= b.id) continue;
        const apart = Math.abs(a.x - b.x) >= CARD_W || Math.abs(a.y - b.y) >= CARD_H;
        expect(apart, `Karten ${a.id} und ${b.id} überlappen`).toBe(true);
      }
    }
  });

  it('setzt Eingeheiratete auf die Höhe ihres Partners', () => {
    expect(node('p08').y).toBe(node('p05').y); // Rosa – Karl
    expect(node('p13').y).toBe(node('p12').y); // Sabine – Thomas
  });

  it('setzt jedes Ehepaar nebeneinander', () => {
    for (const family of tree.families) {
      if (family.partner1_id === null || family.partner2_id === null) continue;
      const a = layout.persons.find((n) => n.id === family.partner1_id)!;
      const b = layout.persons.find((n) => n.id === family.partner2_id)!;
      expect(a.y).toBe(b.y);
      expect(Math.abs(a.x - b.x)).toBeLessThanOrEqual(CARD_W + 60);
    }
  });

  it('zählt vier Generationen', () => {
    expect(node('p01').generation).toBe(0);
    expect(node('p05').generation).toBe(1);
    expect(node('p18').generation).toBe(3);
  });

  it('setzt Kinder unter ihre Eltern und Knotenpunkte dazwischen', () => {
    for (const family of tree.families) {
      const junction = layout.families.find((f) => f.id === family.id)!;
      for (const partnerId of [family.partner1_id, family.partner2_id]) {
        if (partnerId === null) continue;
        const parent = layout.persons.find((n) => n.id === partnerId)!;
        expect(junction.y).toBeGreaterThan(parent.y + CARD_H);
      }
      for (const link of family.children) {
        const child = layout.persons.find((n) => n.id === link.child_id)!;
        expect(child.y).toBeGreaterThan(junction.y);
      }
    }
  });

  it('meldet eine Größe, die alle Karten umfasst', () => {
    for (const n of layout.persons) {
      expect(n.x + CARD_W).toBeLessThanOrEqual(layout.width);
      expect(n.y + CARD_H).toBeLessThanOrEqual(layout.height);
    }
  });

  it('ist für einen leeren Baum leer', async () => {
    expect(await elkLayout({ persons: [], families: [] })).toEqual(EMPTY_LAYOUT);
  });
});
