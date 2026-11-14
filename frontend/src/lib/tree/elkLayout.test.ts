import { describe, expect, it } from 'vitest';
import { loadTestFamily, personId } from '../test/testFamily';
import { elkLayout } from './elkLayout';
import { CARD_H, CARD_W, EMPTY_LAYOUT } from './layout';

const tree = loadTestFamily();
const layout = await elkLayout(tree);
const node = (key: string) => layout.persons.find((n) => n.id === personId(key))!;
const up = await elkLayout(tree, { direction: 'UP' });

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

  it('setzt jedes Paar direkt nebeneinander – auch bei Ahnenschwund', () => {
    // Früher bekannte Lücke (Plan 11): Die Cousin-Ehe Florian–Julia riss Karl–Hedwig und
    // Florian–Julia auseinander. Seit Wunschliste 8 gehen Paare als Block an ELK.
    for (const l of [layout, up]) {
      for (const family of tree.families) {
        if (family.partner1_id === null || family.partner2_id === null) continue;
        const a = l.persons.find((n) => n.id === family.partner1_id)!;
        const b = l.persons.find((n) => n.id === family.partner2_id)!;
        expect(a.y).toBe(b.y);
        expect(Math.abs(a.x - b.x), `Paar ${a.id}–${b.id}`).toBeCloseTo(CARD_W + 30);
      }
    }
  });

  it('legt Wiederheirat als Reihe: erste Frau – Karl – zweite Frau', () => {
    const [hedwig, karl, rosa] = [node('p07'), node('p05'), node('p08')];
    expect([hedwig.y, rosa.y]).toEqual([karl.y, karl.y]);
    expect(Math.abs(hedwig.x - karl.x)).toBeCloseTo(CARD_W + 30);
    expect(Math.abs(rosa.x - karl.x)).toBeCloseTo(CARD_W + 30);
    expect(Math.sign(hedwig.x - karl.x)).toBe(-Math.sign(rosa.x - karl.x)); // beidseits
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

describe('elkLayout nach oben wachsend („Baum mit Ästen“)', () => {
  const at = (key: string) => up.persons.find((n) => n.id === personId(key))!;

  it('setzt Eltern unter ihre Kinder und Knotenpunkte dazwischen', () => {
    for (const family of tree.families) {
      const junction = up.families.find((f) => f.id === family.id)!;
      for (const partnerId of [family.partner1_id, family.partner2_id]) {
        if (partnerId === null) continue;
        const parent = up.persons.find((n) => n.id === partnerId)!;
        expect(junction.y).toBeLessThan(parent.y);
      }
      for (const link of family.children) {
        const child = up.persons.find((n) => n.id === link.child_id)!;
        expect(child.y + CARD_H).toBeLessThan(junction.y);
      }
    }
  });

  it('zählt Generationen weiterhin ab der ältesten (0 = unten)', () => {
    expect(at('p01').generation).toBe(0);
    expect(at('p05').generation).toBe(1);
    expect(at('p18').generation).toBe(3);
  });

  it('meldet eine Größe, die alle Karten umfasst', () => {
    for (const n of up.persons) {
      expect(n.x).toBeGreaterThanOrEqual(0);
      expect(n.y).toBeGreaterThanOrEqual(0);
      expect(n.y + CARD_H).toBeLessThanOrEqual(up.height);
    }
  });
});

describe('elkLayout mit Ebenenabstand', () => {
  it('rückt die Generationen bei größerem Abstand weiter auseinander', async () => {
    const wide = await elkLayout(tree, { layerSpacing: 80 });
    const gap = (l: typeof layout) =>
      l.persons.find((n) => n.id === personId('p05'))!.y -
      l.persons.find((n) => n.id === personId('p01'))!.y;
    expect(gap(wide)).toBeGreaterThanOrEqual(gap(layout) + 80);
  });
});
