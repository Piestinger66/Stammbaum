// Plan 17: Karten mit mehr Zeilen sind höher – Layout, Linien und Knotenpunkte richten sich danach.
import { describe, expect, it } from 'vitest';
import { blankPerson } from '../actions';
import { STYLE_LAYOUT } from '../theme/styles';
import type { Person, Tree } from '../types';
import { cardHeight } from './cardContent';
import { familyPaths } from './edges';
import { elkLayout } from './elkLayout';
import { CARD_H } from './layout';
import { buildLayout, placeMissing, type Positions } from './positions';

const year = (y: number) => ({ qualifier: 'exact' as const, date1: { year: y, month: null, day: null } });

const person = (id: number, extra: Partial<Person> = {}): Person => ({
  ...blankPerson(),
  id,
  given_names: `P${id}`,
  surname: 'Test',
  photo_url: null,
  warnings: [],
  ...extra,
}) as Person;

// Person 1 mit fünf Infozeilen → höher als CARD_H
const tall = person(1, {
  birth_name: 'Lindner',
  birth_date: year(1920),
  death_date: year(1990),
  occupation: 'Lehrerin',
});
const tree: Tree = {
  persons: [tall, person(2), person(3)],
  families: [
    {
      id: 10,
      kind: 'marriage',
      partner1_id: 1,
      partner2_id: 2,
      marriage_date: null,
      marriage_place: null,
      end_date: null,
      children: [{ child_id: 3 }],
    } as unknown as Tree['families'][number],
  ],
};

describe('Kartenhöhe im Layout', () => {
  it('die hohe Karte ist höher als die Mindesthöhe', () => {
    expect(cardHeight(tall)).toBeGreaterThan(CARD_H);
  });

  it('buildLayout: h je Karte, Partnerlinie ab Unterkante, Knotenpunkt unter der höchsten Karte', () => {
    const positions: Positions = new Map([
      [1, { x: 0, y: 0, generation: 0 }],
      [2, { x: 300, y: 0, generation: 0 }],
      [3, { x: 150, y: 300, generation: 1 }],
    ]);
    const layout = buildLayout(tree, positions, STYLE_LAYOUT.classic);
    const h1 = cardHeight(tall);
    expect(layout.persons.find((p) => p.id === 1)!.h).toBe(h1);
    expect(layout.persons.find((p) => p.id === 2)!.h).toBe(CARD_H);
    expect(layout.families[0].y).toBe((h1 + 300) / 2);
    const line = familyPaths(tree, layout).find((e) => e.key === '10-p1')!;
    expect(line.d.startsWith(`M 125 ${h1} `)).toBe(true);
  });

  it('ELK: Reihenabstand nach der höchsten Karte, Kind unterhalb aller Karten', async () => {
    const layout = await elkLayout(tree);
    const parent = layout.persons.find((p) => p.id === 1)!;
    const child = layout.persons.find((p) => p.id === 3)!;
    const junction = layout.families[0];
    expect(parent.h).toBe(cardHeight(tall));
    expect(junction.y).toBeGreaterThan(parent.y + parent.h!);
    expect(child.y).toBeGreaterThan(junction.y);
  });

  it('placeMissing: neue Karte überdeckt keine hohe Karte darüber', () => {
    const known: Positions = new Map([[1, { x: 0, y: 0, generation: 0 }]]);
    const t: Tree = { persons: [tall, person(5)], families: [] };
    const placed = placeMissing(t, known, STYLE_LAYOUT.classic).get(5)!;
    const overlapX = Math.abs(placed.x) < 250;
    const overlapY = placed.y < cardHeight(tall) && 0 < placed.y + CARD_H;
    expect(overlapX && overlapY).toBe(false);
  });
});
