import { describe, expect, it } from 'vitest';
import { blankPerson } from '../actions';
import type { Tree } from '../types';
import { branchPaths, branchWidth, familyPaths } from './edges';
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
    x: 0,
    y: 0,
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

  it('zeichnet bei nur wenigen Pixeln Versatz eine gerade Linie statt einer Mini-Stufe', () => {
    // Knotenpunkt mittig zwischen den Eltern, Kind auf dem Raster knapp daneben.
    const nearly: Layout = {
      ...layout,
      persons: [...layout.persons.slice(0, 2), { id: 3, x: 195 - CARD_W / 2 + 4, y: 200, generation: 1 }],
    };
    const line = familyPaths(tree, nearly).find((e) => e.key === '10-c3')!;
    expect(line.d).toBe('M 195 120 V 200');
  });
});

describe('familyPaths – Linien mehrerer Familien in einer Reihe', () => {
  // Drei Familien, Knotenpunkte auf gleicher Höhe (120), Kinder in derselben Reihe (y 200).
  // A: Knotenpunkt 100 → Kinder bei 600 und 700; B: Knotenpunkt 400 → Kind bei 200
  // (überlappt A); C: Knotenpunkt 1000 → Kind bei 1100 (überlappt niemanden).
  const fam = (id: number, children: number[]) => ({
    ...tree.families[0],
    id,
    partner1_id: null,
    partner2_id: null,
    children: children.map((child_id) => ({ child_id, relation: 'birth' as const })),
  });
  const multi: Tree = {
    persons: [4, 5, 6, 7].map(person),
    families: [fam(1, [4, 5]), fam(2, [6]), fam(3, [7])],
  };
  const card = (id: number, center: number) => ({ id, x: center - CARD_W / 2, y: 200, generation: 1 });
  const layout: Layout = {
    x: 0,
    y: 0,
    persons: [card(4, 600), card(5, 700), card(6, 200), card(7, 1100)],
    families: [
      { id: 1, x: 100, y: 120 },
      { id: 2, x: 400, y: 120 },
      { id: 3, x: 1000, y: 120 },
    ],
    width: 1300,
    height: 300,
  };
  const paths = familyPaths(multi, layout);
  /** Höhe der waagerechten Linie einer Kindlinie `M x y V busY H … V …`. */
  const busY = (key: string) => Number(paths.find((p) => p.key === key)!.d.split(' ')[4]);

  it('gibt überlappenden Familien verschiedene Höhen', () => {
    expect(busY('1-c4')).not.toBe(busY('2-c6'));
  });

  it('hält die Kinder einer Familie auf derselben Höhe', () => {
    expect(busY('1-c4')).toBe(busY('1-c5'));
  });

  it('lässt Familien ohne Überlappung in der Mitte', () => {
    expect(busY('3-c7')).toBe(160);
  });

  it('setzt den Anschluss eines Kindes neben einen fremden Knotenpunkt darüber', () => {
    // Kind 4 von Familie 1 genau unter dem Knotenpunkt von Familie 2 (x 400):
    // Der Anschluss rückt zur eigenen Familie (Knotenpunkt links bei 100) hin.
    const shifted: Layout = { ...layout, persons: [card(4, 400), card(5, 700), card(6, 200), card(7, 1100)] };
    const line = familyPaths(multi, shifted).find((p) => p.key === '1-c4')!;
    const dropX = Number(line.d.split(' ')[6]);
    expect(dropX).toBeLessThan(400 - 10);
    expect(dropX).toBeGreaterThan(400 - CARD_W / 2);
  });

  it('bleibt zwischen Knotenpunkt und Kind', () => {
    for (const key of ['1-c4', '2-c6']) {
      expect(busY(key)).toBeGreaterThan(120);
      expect(busY(key)).toBeLessThan(200);
    }
  });
});

describe('branchPaths („Baum mit Ästen“)', () => {
  // Umgedreht: Eltern unten, Kind oben, Knotenpunkt dazwischen.
  const layout: Layout = {
    x: 0,
    y: 0,
    persons: [
      { id: 1, x: 0, y: 200, generation: 0 },
      { id: 2, x: 210, y: 200, generation: 0 },
      { id: 3, x: 105, y: 0, generation: 1 },
    ],
    families: [{ id: 10, x: 195, y: 140 }],
    width: 390,
    height: 280,
  };
  const paths = branchPaths(tree, layout);
  const at = (id: number) => layout.persons.find((n) => n.id === id)!;

  it('verbindet jeden Partner und jedes Kind mit dem Knotenpunkt', () => {
    expect(paths.filter((p) => p.kind === 'partner')).toHaveLength(2);
    expect(paths.filter((p) => p.kind === 'child')).toHaveLength(1);
  });

  it('wächst geschwungen von der Oberkante der Eltern zum Knotenpunkt', () => {
    const p = at(1);
    const line = paths.find((e) => e.key === '10-p1')!;
    expect(line.d.startsWith(`M ${p.x + CARD_W / 2} ${p.y} C`)).toBe(true);
    expect(line.d.endsWith(`195 140`)).toBe(true);
  });

  it('endet an der Unterkante des Kindes', () => {
    const c = at(3);
    const line = paths.find((e) => e.key === '10-c3')!;
    expect(line.d.startsWith('M 195 140 C')).toBe(true);
    expect(line.d.endsWith(`${c.x + CARD_W / 2} ${c.y + CARD_H}`)).toBe(true);
  });

  it('funktioniert auch, wenn die Eltern oben stehen', () => {
    const down = branchPaths(tree, {
      ...layout,
      persons: [
        { id: 1, x: 0, y: 0, generation: 0 },
        { id: 2, x: 210, y: 0, generation: 0 },
        { id: 3, x: 105, y: 200, generation: 1 },
      ],
      families: [{ id: 10, x: 195, y: 120 }],
    });
    expect(down.find((e) => e.key === '10-p1')!.d.startsWith(`M ${CARD_W / 2} ${CARD_H} C`)).toBe(
      true,
    );
    expect(down.find((e) => e.key === '10-c3')!.d.endsWith(`${105 + CARD_W / 2} 200`)).toBe(true);
  });

  it('macht Äste zur jüngeren Generation hin dünner', () => {
    const partner = paths.find((e) => e.key === '10-p1')!;
    const child = paths.find((e) => e.key === '10-c3')!;
    expect(partner.width).toBeGreaterThan(child.width!);
  });

  it('hält eine Mindestbreite ein', () => {
    expect(branchWidth(0)).toBeGreaterThan(branchWidth(1));
    expect(branchWidth(20)).toBe(branchWidth(50));
    expect(branchWidth(50)).toBeGreaterThanOrEqual(2);
  });
});
