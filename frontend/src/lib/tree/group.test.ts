import { describe, expect, it } from 'vitest';
import { alignGroup, cardsInRect, distributeGroup, moveGroup, toggleMark } from './group';
import { CARD_H, CARD_W, type Layout } from './layout';

const node = (id: number, x: number, y: number) => ({ id, x, y, generation: 0 });
const layout: Layout = {
  x: 0,
  y: 0,
  width: 1000,
  height: 500,
  persons: [node(1, 0, 0), node(2, 300, 0), node(3, 0, 300)],
  families: [],
};

describe('cardsInRect', () => {
  it('findet alle Karten, die der Rahmen berührt – in jeder Ziehrichtung', () => {
    expect(cardsInRect(layout, { x1: 10, y1: 10, x2: 310, y2: 20 })).toEqual([1, 2]);
    expect(cardsInRect(layout, { x1: 310, y1: 20, x2: 10, y2: 10 })).toEqual([1, 2]);
  });

  it('erfasst Karten, die nur am Rand berührt werden, aber keine daneben', () => {
    expect(cardsInRect(layout, { x1: CARD_W - 5, y1: CARD_H - 5, x2: CARD_W + 20, y2: CARD_H + 20 })).toEqual([1]);
    expect(cardsInRect(layout, { x1: CARD_W + 5, y1: 0, x2: 295, y2: 400 })).toEqual([]);
  });
});

describe('moveGroup', () => {
  const from = new Map([
    [1, { x: 3, y: 0, generation: 0 }],
    [2, { x: 300, y: 7, generation: 1 }],
  ]);

  it('verschiebt alle um denselben Weg; die gezogene Karte rastet ein', () => {
    const to = moveGroup(from, 1, 24, 13, false);
    expect(to.get(1)).toEqual({ x: 30, y: 10, generation: 0 }); // 3+24=27 → 30, 0+13 → 10
    expect(to.get(2)).toEqual({ x: 327, y: 17, generation: 1 }); // gleicher Weg (+27, +10)
  });

  it('verschiebt mit Alt (frei) pixelgenau', () => {
    const to = moveGroup(from, 1, 24, 13, true);
    expect(to.get(1)).toEqual({ x: 27, y: 13, generation: 0 });
    expect(to.get(2)).toEqual({ x: 324, y: 20, generation: 1 });
  });
});

describe('toggleMark', () => {
  it('fügt hinzu und entfernt wieder, ohne das Original zu ändern', () => {
    const start = new Set([1]);
    const added = toggleMark(start, 2);
    expect([...added]).toEqual([1, 2]);
    expect([...toggleMark(added, 1)]).toEqual([2]);
    expect([...start]).toEqual([1]);
  });
});

describe('alignGroup', () => {
  const pos = new Map([
    [1, { x: 0, y: 10, generation: 0 }],
    [2, { x: 300, y: 40, generation: 1 }],
    [3, { x: 610, y: 100, generation: 2 }],
    [9, { x: 5000, y: 5000, generation: 0 }], // nicht markiert
  ]);
  const ids = new Set([1, 2, 3]);
  const xs = (p: Map<number, { x: number; y: number }>) => [...p.values()].map((v) => v.x);
  const ys = (p: Map<number, { x: number; y: number }>) => [...p.values()].map((v) => v.y);

  it('richtet an Kanten aus und liefert nur die Markierten', () => {
    expect(ys(alignGroup(pos, ids, 'top'))).toEqual([10, 10, 10]);
    expect(ys(alignGroup(pos, ids, 'bottom'))).toEqual([100, 100, 100]);
    expect(xs(alignGroup(pos, ids, 'left'))).toEqual([0, 0, 0]);
    expect(xs(alignGroup(pos, ids, 'right'))).toEqual([610, 610, 610]);
    expect(alignGroup(pos, ids, 'top').has(9)).toBe(false);
  });

  it('mittig: Mitte des gemeinsamen Rahmens, auf das Raster gerundet', () => {
    expect(xs(alignGroup(pos, ids, 'hcenter'))).toEqual([310, 310, 310]);
    expect(ys(alignGroup(pos, ids, 'vcenter'))).toEqual([60, 60, 60]);
  });
});

describe('distributeGroup', () => {
  it('gleiche Abstände zwischen erster und letzter Karte, Reihenfolge bleibt', () => {
    const pos = new Map([
      [1, { x: 0, y: 0, generation: 0 }],
      [2, { x: 900, y: 0, generation: 0 }],
      [3, { x: 100, y: 0, generation: 0 }],
      [4, { x: 400, y: 50, generation: 0 }],
    ]);
    const out = distributeGroup(pos, new Set([1, 2, 3, 4]), 'x');
    expect(out.get(1)!.x).toBe(0);
    expect(out.get(3)!.x).toBe(300);
    expect(out.get(4)!.x).toBe(600);
    expect(out.get(2)!.x).toBe(900);
    expect(out.get(4)!.y).toBe(50); // andere Achse bleibt
  });

  it('weniger als drei Karten: nichts zu verteilen', () => {
    const pos = new Map([[1, { x: 0, y: 0, generation: 0 }], [2, { x: 50, y: 0, generation: 0 }]]);
    expect(distributeGroup(pos, new Set([1, 2]), 'x').size).toBe(0);
  });
});
