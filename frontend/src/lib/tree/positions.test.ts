import { describe, expect, it } from 'vitest';
import { blankPerson } from '../actions';
import { loadTestFamily } from '../test/testFamily';
import type { StyleLayout } from '../theme/styles';
import type { Family, Person, Tree } from '../types';
import { elkLayout } from './elkLayout';
import { CARD_H, CARD_W, JUNCTION, MARGIN } from './layout';
import {
  buildLayout,
  flip,
  fromLayout,
  merge,
  GAP,
  placeMissing,
  rowStep,
  snap,
  toList,
  toPositions,
  type Pos,
  type Positions,
} from './positions';

const DOWN: StyleLayout = { direction: 'DOWN', layerSpacing: 40 };
const UP: StyleLayout = { direction: 'UP', layerSpacing: 80 };

const person = (id: number): Person => ({
  ...blankPerson(),
  id,
  warnings: [],
  photo_url: null,
  photo_crop: null,
});

function family(id: number, p1: number | null, p2: number | null, children: number[] = []): Family {
  return {
    id,
    partner1_id: p1,
    partner2_id: p2,
    kind: 'marriage',
    marriage_date: null,
    marriage_place: null,
    end_date: null,
    children: children.map((child_id) => ({ child_id, relation: 'birth' })),
    warnings: [],
  } as Family;
}

const treeOf = (personIds: number[], families: Family[] = []): Tree => ({
  persons: personIds.map(person),
  families,
});

const pos = (x: number, y: number, generation = 0): Pos => ({ x, y, generation });
const positions = (entries: [number, Pos][]): Positions => new Map(entries);

const overlaps = (a: Pos, b: Pos) => Math.abs(a.x - b.x) < CARD_W && Math.abs(a.y - b.y) < CARD_H;

describe('snap', () => {
  it('rundet auf das 10-px-Raster', () => {
    expect(snap(14)).toBe(10);
    expect(snap(15)).toBe(20);
    expect(snap(-14)).toBe(-10);
    expect(snap(37, 25)).toBe(25);
  });
});

describe('toPositions / toList / merge', () => {
  it('wandelt die API-Liste hin und zurück', () => {
    const list = [{ person_id: 3, x: 1, y: 2, generation: 0 }];
    expect(toList(toPositions(list))).toEqual(list);
  });

  it('überschreibt nur die geänderten Einträge', () => {
    const base = positions([
      [1, pos(0, 0)],
      [2, pos(5, 5)],
    ]);
    const merged = merge(base, positions([[2, pos(9, 9)]]));
    expect(merged.get(1)).toEqual(pos(0, 0));
    expect(merged.get(2)).toEqual(pos(9, 9));
    expect(base.get(2)).toEqual(pos(5, 5)); // Original bleibt unverändert
  });
});

describe('fromLayout', () => {
  it('übernimmt Position und Generation jeder Person', async () => {
    const tree = loadTestFamily();
    const layout = await elkLayout(tree);
    const result = fromLayout(layout);
    expect(result.size).toBe(tree.persons.length);
    const first = layout.persons[0];
    expect(result.get(first.id)).toEqual({ x: first.x, y: first.y, generation: first.generation });
  });
});

describe('placeMissing', () => {
  it('lässt vorhandene Positionen in Ruhe und liefert nur die neuen', () => {
    const tree = treeOf([1, 2], [family(1, 1, 2)]);
    const placed = placeMissing(tree, positions([[1, pos(100, 40, 0)]]), DOWN);
    expect([...placed.keys()]).toEqual([2]);
  });

  it('setzt einen neuen Partner rechts daneben', () => {
    const tree = treeOf([1, 2], [family(1, 1, 2)]);
    const placed = placeMissing(tree, positions([[1, pos(100, 40, 2)]]), DOWN);
    expect(placed.get(2)).toEqual(pos(snap(100 + CARD_W + GAP), 40, 2));
  });

  it('setzt ein neues Kind eine Ebene unter die Eltern (Klassisch)', () => {
    const tree = treeOf([1, 2, 3], [family(1, 1, 2, [3])]);
    const known = positions([
      [1, pos(0, 0, 0)],
      [2, pos(CARD_W + GAP, 0, 0)],
    ]);
    const child = placeMissing(tree, known, DOWN).get(3)!;
    expect(child.y).toBe(snap(rowStep(DOWN)));
    expect(child.generation).toBe(1);
    // Mittig unter dem Paar.
    expect(child.x).toBe(snap((CARD_W + GAP) / 2));
  });

  it('setzt ein neues Kind bei Ästen über die Eltern', () => {
    const tree = treeOf([1, 3], [family(1, 1, null, [3])]);
    const child = placeMissing(tree, positions([[1, pos(0, 500, 0)]]), UP).get(3)!;
    expect(child.y).toBe(snap(500 - rowStep(UP)));
  });

  it('setzt neue Eltern eine Ebene über das Kind', () => {
    const tree = treeOf([1, 3], [family(1, 1, null, [3])]);
    const parent = placeMissing(tree, positions([[3, pos(200, 400, 3)]]), DOWN).get(1)!;
    expect(parent).toEqual(pos(200, snap(400 - rowStep(DOWN)), 2));
  });

  it('setzt Personen ohne platzierte Verwandte rechts neben alles in die oberste Reihe', () => {
    const tree = treeOf([1, 2, 9]);
    const known = positions([
      [1, pos(0, 100)],
      [2, pos(400, 300)],
    ]);
    expect(placeMissing(tree, known, DOWN).get(9)).toEqual(pos(snap(400 + CARD_W + GAP), 100, 0));
  });

  it('setzt eine Person in einen leeren Baum an den Rand', () => {
    expect(placeMissing(treeOf([1]), new Map(), DOWN).get(1)).toEqual(pos(MARGIN, MARGIN, 0));
  });

  it('weicht belegten Plätzen nach rechts aus', () => {
    const tree = treeOf([1, 2, 5], [family(1, 1, 2)]);
    const blocker = snap(100 + CARD_W + GAP);
    const known = positions([
      [1, pos(100, 40)],
      [5, pos(blocker + 20, 50)],
    ]);
    const partner = placeMissing(tree, known, DOWN).get(2)!;
    expect(overlaps(partner, known.get(5)!)).toBe(false);
    expect(partner.y).toBe(40);
    expect(partner.x).toBeGreaterThan(blocker);
  });

  it('nimmt den nächsten freien Platz – auch links, wenn rechts alles belegt ist', () => {
    // Kind von 1; die Kinderreihe ist ab dem Wunschplatz nach rechts dicht belegt.
    const tree = treeOf([1, 3, 10, 11, 12], [family(1, 1, null, [3])]);
    const row = snap(rowStep(DOWN));
    const step = CARD_W + GAP;
    const known = positions([
      [1, pos(1000, 0)],
      [10, pos(1000, row)],
      [11, pos(1000 + step, row)],
      [12, pos(1000 + 2 * step, row)],
    ]);
    expect(placeMissing(tree, known, DOWN).get(3)).toEqual(pos(1000 - step, row, 1));
  });

  it('platziert mehrere Neue ohne gegenseitige Überdeckung, auch Ketten', () => {
    // 1 bekannt; 2 = Partner von 1; 3 und 4 = Kinder von 1+2; 6 = Partner von 3 (kennt nur 3).
    const tree = treeOf([1, 2, 3, 4, 6], [family(1, 1, 2, [3, 4]), family(2, 3, 6)]);
    const placed = placeMissing(tree, positions([[1, pos(0, 0)]]), DOWN);
    expect([...placed.keys()].sort()).toEqual([2, 3, 4, 6]);
    const all = [pos(0, 0), ...placed.values()];
    for (let i = 0; i < all.length; i++) {
      for (let j = i + 1; j < all.length; j++) expect(overlaps(all[i], all[j])).toBe(false);
    }
    for (const p of placed.values()) {
      expect(p.x % 10).toBe(0);
      expect(p.y % 10).toBe(0);
    }
  });
});

describe('buildLayout', () => {
  const offset = (style: StyleLayout) => style.layerSpacing + JUNCTION / 2;

  it('legt den Knotenpunkt mittig zwischen Paar und Kinder (Klassisch)', () => {
    const tree = treeOf([1, 2, 3], [family(1, 1, 2, [3])]);
    const layout = buildLayout(
      tree,
      positions([
        [1, pos(0, 0)],
        [2, pos(400, 20)],
        [3, pos(200, 300, 1)],
      ]),
      DOWN,
    );
    expect(layout.families).toEqual([
      // senkrecht: Mitte zwischen Unterkante der tieferen Partnerkarte (100) und Kind (300)
      { id: 1, x: (CARD_W / 2 + 400 + CARD_W / 2) / 2, y: 200 },
    ]);
    expect(layout.persons.find((p) => p.id === 3)).toEqual({ id: 3, x: 200, y: 300, generation: 1, h: CARD_H });
  });

  it('nimmt festen Abstand, wenn ein Kind nicht zwischen den Generationen liegt', () => {
    const tree = treeOf([1, 3], [family(1, 1, null, [3])]);
    // Kind über die Eltern gezogen
    const layout = buildLayout(
      tree,
      positions([
        [1, pos(0, 400)],
        [3, pos(0, 0, 1)],
      ]),
      DOWN,
    );
    expect(layout.families[0].y).toBe(400 + CARD_H + offset(DOWN));
  });

  it('legt den Knotenpunkt bei Ästen über das Paar', () => {
    const tree = treeOf([1, 2], [family(1, 1, 2)]);
    const layout = buildLayout(
      tree,
      positions([
        [1, pos(0, 500)],
        [2, pos(300, 480)],
      ]),
      UP,
    );
    expect(layout.families[0].y).toBe(480 - offset(UP));
  });

  it('nutzt die Kinder, wenn kein Partner sichtbar ist', () => {
    const tree = treeOf([3, 4], [family(1, null, null, [3, 4])]);
    const layout = buildLayout(
      tree,
      positions([
        [3, pos(0, 300)],
        [4, pos(300, 320)],
      ]),
      DOWN,
    );
    expect(layout.families[0]).toEqual({
      id: 1,
      x: (CARD_W / 2 + 300 + CARD_W / 2) / 2,
      y: 300 - offset(DOWN),
    });
  });

  it('lässt Familien ohne sichtbare Mitglieder und Personen ohne Position weg', () => {
    const tree = treeOf([1, 2], [family(1, null, null)]);
    const layout = buildLayout(tree, positions([[1, pos(0, 0)]]), DOWN);
    expect(layout.families).toEqual([]);
    expect(layout.persons.map((p) => p.id)).toEqual([1]);
  });

  it('umschließt alle Karten samt Rand, auch bei negativen Koordinaten', () => {
    const tree = treeOf([1, 2]);
    const layout = buildLayout(
      tree,
      positions([
        [1, pos(-100, -50)],
        [2, pos(300, 200)],
      ]),
      DOWN,
    );
    expect(layout.x).toBe(-100 - MARGIN);
    expect(layout.y).toBe(-50 - MARGIN);
    expect(layout.width).toBe(400 + CARD_W + 2 * MARGIN);
    expect(layout.height).toBe(250 + CARD_H + 2 * MARGIN);
  });

  it('liefert für einen leeren Baum ein leeres Layout', () => {
    const layout = buildLayout(treeOf([]), new Map(), DOWN);
    expect(layout.persons).toEqual([]);
    expect(layout.width).toBe(0);
  });
});

describe('flip', () => {
  it('streckt die senkrechten Abstände um den Faktor', () => {
    const flipped = flip(
      positions([
        [1, pos(0, 100, 0)],
        [2, pos(0, 268, 1)],
      ]),
      248 / 168,
    );
    expect(flipped.get(2)!.y).toBe(100);
    expect(flipped.get(1)!.y).toBe(snap(100 + 168 * (248 / 168)));
  });

  it('spiegelt senkrecht im selben Bereich und behält Generation und x', () => {
    const flipped = flip(
      positions([
        [1, pos(10, 0, 0)],
        [2, pos(20, 100, 1)],
        [3, pos(30, 400, 2)],
      ]),
    );
    expect(flipped.get(1)).toEqual(pos(10, 400, 0));
    expect(flipped.get(2)).toEqual(pos(20, 300, 1));
    expect(flipped.get(3)).toEqual(pos(30, 0, 2));
  });
});
