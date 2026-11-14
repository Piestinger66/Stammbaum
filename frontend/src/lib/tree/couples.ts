// Paare als Block (Wunschliste 8, Layout bei Ahnenschwund): Personen, die über Partnerschaften
// verbunden sind, bilden eine Reihe, die das Layout nie auseinanderreißen darf. Eine Kette wie
// Hedwig – Karl – Rosa (Wiederheirat) wird als eine Reihe in genau dieser Reihenfolge gelegt.
import type { Tree } from '../types';

/**
 * Teilt alle Personen in Blöcke: je Gruppe über Partnerschaften verbundener Personen eine
 * geordnete Reihe (Alleinstehende = Block mit einer Person). Reihenfolge der Blöcke und
 * innerhalb der Blöcke ist fest (nach ID), damit gleiche Daten immer dasselbe Bild ergeben.
 */
export function coupleBlocks(tree: Tree): number[][] {
  const partners = new Map<number, Set<number>>(tree.persons.map((p) => [p.id, new Set()]));
  for (const f of tree.families) {
    const [a, b] = [f.partner1_id, f.partner2_id];
    if (a === null || b === null || a === b) continue;
    if (!partners.has(a) || !partners.has(b)) continue;
    partners.get(a)!.add(b);
    partners.get(b)!.add(a);
  }
  const neighbours = (id: number) => [...partners.get(id)!].sort((x, y) => x - y);

  const seen = new Set<number>();
  const blocks: number[][] = [];
  for (const start of [...partners.keys()].sort((x, y) => x - y)) {
    if (seen.has(start)) continue;
    // Gruppe einsammeln
    const group: number[] = [];
    const stack = [start];
    seen.add(start);
    while (stack.length) {
      const id = stack.pop()!;
      group.push(id);
      for (const n of neighbours(id)) if (!seen.has(n)) (seen.add(n), stack.push(n));
    }
    blocks.push(order(group, neighbours));
  }
  return blocks;
}

/** Reihenfolge in einem Block: eine Kette von einem Ende aus; sonst um die Person mit den
 *  meisten Partnern herum, abwechselnd links und rechts. */
function order(group: number[], neighbours: (id: number) => number[]): number[] {
  if (group.length <= 2) return [...group].sort((a, b) => a - b);
  const degree = (id: number) => neighbours(id).length;
  const sorted = [...group].sort((a, b) => a - b);
  if (sorted.every((id) => degree(id) <= 2)) {
    const end = sorted.find((id) => degree(id) === 1);
    if (end !== undefined) {
      const chain = [end];
      while (chain.length < group.length) {
        const next = neighbours(chain[chain.length - 1]).find((n) => !chain.includes(n));
        if (next === undefined) break;
        chain.push(next);
      }
      if (chain.length === group.length) return chain;
    }
  }
  // Stern oder Ring: Mitte = meiste Partner, dann der Reihe nach (Breitensuche) abwechselnd
  // links/rechts anfügen.
  const centre = sorted.reduce((best, id) => (degree(id) > degree(best) ? id : best));
  const row = [centre];
  const queue = [centre];
  const placed = new Set([centre]);
  let left = true;
  while (queue.length) {
    for (const n of neighbours(queue.shift()!)) {
      if (placed.has(n)) continue;
      placed.add(n);
      queue.push(n);
      if (left) row.unshift(n);
      else row.push(n);
      left = !left;
    }
  }
  return row;
}
