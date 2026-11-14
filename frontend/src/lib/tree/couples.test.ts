import { describe, expect, it } from 'vitest';
import type { Family, Person, Tree } from '../types';
import { loadTestFamily, personId as k } from '../test/testFamily';
import { coupleBlocks } from './couples';

/** Minimaler Baum: Personen 1..n, Partnerschaften als Paare. */
function tree(n: number, pairs: [number, number | null][]): Tree {
  const persons = Array.from({ length: n }, (_, i) => ({ id: i + 1 }) as Person);
  const families = pairs.map(
    ([a, b], i) => ({ id: i + 1, partner1_id: a, partner2_id: b, children: [] }) as unknown as Family,
  );
  return { persons, families };
}

describe('coupleBlocks', () => {
  it('Alleinstehende sind eigene Blöcke, Paare ein Block', () => {
    expect(coupleBlocks(tree(3, [[3, 1]]))).toEqual([[1, 3], [2]]);
  });

  it('Familie mit nur einem Partner verbindet niemanden', () => {
    expect(coupleBlocks(tree(2, [[1, null]]))).toEqual([[1], [2]]);
  });

  it('Kette (Wiederheirat) in Reihenfolge von einem Ende aus', () => {
    // 2 heiratet erst 1, dann 3 → 1 – 2 – 3
    expect(coupleBlocks(tree(3, [[2, 1], [2, 3]]))).toEqual([[1, 2, 3]]);
    // längere Kette: 4 – 1 – 2 – 3
    expect(coupleBlocks(tree(4, [[1, 2], [2, 3], [1, 4]]))).toEqual([[3, 2, 1, 4]]);
  });

  it('Stern (drei Ehen): Mitte mit Partnern links und rechts', () => {
    const [row] = coupleBlocks(tree(4, [[1, 2], [1, 3], [1, 4]]));
    expect(row).toHaveLength(4);
    expect(row.indexOf(1)).toBeGreaterThan(0);
    expect(row.indexOf(1)).toBeLessThan(3);
    expect([...row].sort()).toEqual([1, 2, 3, 4]);
  });

  it('jede Person genau einmal – auch in der Testfamilie', () => {
    const t = loadTestFamily();
    const blocks = coupleBlocks(t);
    expect(blocks.flat().sort((a, b) => a - b)).toEqual(t.persons.map((p) => p.id).sort((a, b) => a - b));
    // Karl mit zwei Frauen in der Mitte, Klaus mit zwei Frauen in der Mitte
    const row = (id: number) => blocks.find((b) => b.includes(id))!;
    expect(row(k('p05'))).toHaveLength(3);
    expect(row(k('p05'))[1]).toBe(k('p05'));
    expect(row(k('p17'))[1]).toBe(k('p17'));
  });
});
