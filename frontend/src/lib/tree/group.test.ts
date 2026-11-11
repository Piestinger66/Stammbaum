import { describe, expect, it } from 'vitest';
import { cardsInRect, moveGroup, toggleMark } from './group';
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
