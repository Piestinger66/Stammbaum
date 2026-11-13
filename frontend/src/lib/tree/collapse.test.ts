import { describe, expect, it } from 'vitest';
import { blankPerson } from '../actions';
import { loadTestFamily, personId as k } from '../test/testFamily';
import type { Family, Tree } from '../types';
import {
  collapsible,
  EMPTY_COLLAPSE,
  prune,
  reveal,
  toggle,
  visibleTree,
  type CollapseState,
  type Direction,
} from './collapse';

const tree = loadTestFamily();

/** Zustand aus einer Folge von Klicks, z. B. [['p01', 'down'], ['p05', 'up']]. */
function clicks(...steps: [string, Direction][]): CollapseState {
  return steps.reduce((state, [key, dir]) => toggle(state, k(key), dir), EMPTY_COLLAPSE);
}

const hidden = (state: CollapseState, t: Tree = tree) =>
  [...visibleTree(t, state).hiddenPersons].sort((a, b) => a - b);
const ids = (...keys: string[]) => keys.map(k).sort((a, b) => a - b);

describe('toggle', () => {
  it('klappt ein und wieder auf und merkt sich die Reihenfolge', () => {
    let state = toggle(EMPTY_COLLAPSE, 5, 'down');
    state = toggle(state, 7, 'up');
    expect(state).toEqual({ up: [7], down: [5], order: ['down:5', 'up:7'] });
    state = toggle(state, 5, 'down');
    expect(state).toEqual({ up: [7], down: [], order: ['up:7'] });
  });
});

describe('collapsible', () => {
  it('kennt Personen mit Vorfahren bzw. Nachkommen', () => {
    const { up, down } = collapsible(tree);
    expect(up.has(k('p01'))).toBe(false); // Johann: keine Eltern erfasst
    expect(down.has(k('p01'))).toBe(true);
    expect(up.has(k('p20'))).toBe(true);
    expect(down.has(k('p20'))).toBe(false);
  });
});

describe('visibleTree', () => {
  it('zeigt ohne Einklappen alles', () => {
    const result = visibleTree(tree, EMPTY_COLLAPSE);
    expect(result.tree).toBe(tree);
    expect(result.hiddenPersons.size).toBe(0);
  });

  it('Nachkommen von Johann: Kinder, Enkel und Eingeheiratete samt deren Eltern verschwinden', () => {
    const state = clicks(['p01', 'down']);
    const result = visibleTree(tree, state);
    // Nur Johann und Maria bleiben – die Lindners hängen allein über Hedwig am Baum.
    expect(result.tree.persons.map((p) => p.id)).toEqual(ids('p01', 'p02'));
    expect(result.hiddenCount.get(`down:${k('p01')}`)).toBe(29); // alle außer Johann und Maria
    // Familie von Johann und Maria bleibt sichtbar, aber ohne Kinder.
    const family = result.tree.families.find((f) => f.partner1_id === k('p01'));
    expect(family?.children).toEqual([]);
  });

  it('Vorfahren von Hedwig (eingeheiratet): Eltern und Geschwisterlinie verschwinden', () => {
    const state = clicks(['p07', 'up']);
    // Klaus' Ehefrauen und Kinder (Plan 11) hängen nur über die Lindner-Linie am Baum.
    expect(hidden(state)).toEqual(ids('p03', 'p04', 'p09', 'p10', 'p17', 'p21', 'p22', 'p23', 'p24'));
    expect(visibleTree(tree, state).hiddenCount.get(`up:${k('p07')}`)).toBe(9);
    // Ihre Herkunftsfamilie ist weg, ihre eigene Familie mit Karl bleibt.
    const visibleFamilies = visibleTree(tree, state).tree.families;
    expect(visibleFamilies.some((f) => f.children.some((c) => c.child_id === k('p07')))).toBe(
      false,
    );
    expect(visibleFamilies.some((f) => f.partner2_id === k('p07'))).toBe(true);
  });

  it('verschachtelt: innerer Zweig verschwindet mit, zählt aber getrennt', () => {
    const state = clicks(['p05', 'down'], ['p01', 'down']);
    expect(hidden(state).length).toBe(29);
    const counts = visibleTree(tree, state).hiddenCount;
    expect(counts.get(`down:${k('p01')}`)).toBe(29);
    // Karls Nachkommen: Thomas, Sabine, Julia, Markus, Ursula, Peter, Lena – seit Plan 11 auch
    // Florian, Alex, die Zwillinge Emma und Noah sowie Markus' Partner Daniel.
    expect(counts.get(`down:${k('p05')}`)).toBe(12);
  });

  it('Widerspruch: die zuletzt geklappte Person bleibt sichtbar', () => {
    // Johann klappt Nachkommen ein, danach Karl seine Vorfahren.
    const state = clicks(['p01', 'down'], ['p05', 'up']);
    const result = visibleTree(tree, state);
    expect(result.hiddenPersons.has(k('p05'))).toBe(false);
    expect(result.hiddenPersons.has(k('p01'))).toBe(true);
    // Umgekehrte Reihenfolge → Johann gewinnt.
    const reversed = visibleTree(tree, clicks(['p05', 'up'], ['p01', 'down']));
    expect(reversed.hiddenPersons.has(k('p01'))).toBe(false);
    expect(reversed.hiddenPersons.has(k('p05'))).toBe(true);
  });

  it('Heirat unter Cousins: der Schnitt verbirgt nichts („+0“)', () => {
    // A+B → C, D;  C+X → E;  D+Y → F;  E+F → G
    const person = (id: number) => ({ ...blankPerson(), id, warnings: [], photo_url: null, photo_crop: null });
    const family = (id: number, p1: number, p2: number, children: number[]): Family => ({
      id,
      partner1_id: p1,
      partner2_id: p2,
      kind: 'marriage',
      marriage_date: null,
      marriage_place: null,
      end_date: null,
      children: children.map((child_id) => ({ child_id, relation: 'birth' })),
      warnings: [],
    });
    const cousins: Tree = {
      persons: [1, 2, 3, 4, 5, 6, 7, 8, 9].map(person), // A=1 B=2 C=3 D=4 X=5 Y=6 E=7 F=8 G=9
      families: [
        family(1, 1, 2, [3, 4]),
        family(2, 3, 5, [7]),
        family(3, 4, 6, [8]),
        family(4, 7, 8, [9]),
      ],
    };
    const state = toggle(EMPTY_COLLAPSE, 3, 'down');
    const result = visibleTree(cousins, state);
    expect(result.hiddenPersons.size).toBe(0);
    expect(result.hiddenCount.get('down:3')).toBe(0);
  });
});

describe('reveal', () => {
  it('öffnet alle Schalter auf dem Weg zu einer tief verborgenen Person', () => {
    const state = clicks(['p05', 'down'], ['p01', 'down']);
    const opened = reveal(tree, state, k('p18'));
    expect(hidden(opened)).toEqual([]);
    expect(opened.down).toEqual([]);
  });

  it('öffnet nur, was nötig ist', () => {
    const state = clicks(['p05', 'down'], ['p01', 'down']);
    const opened = reveal(tree, state, k('p06')); // Elisabeth: nur hinter Johanns Schalter
    expect(opened.down).toEqual([k('p05')]);
    expect(visibleTree(tree, opened).hiddenPersons.has(k('p06'))).toBe(false);
  });

  it('ändert nichts, wenn die Person schon sichtbar ist', () => {
    const state = clicks(['p07', 'up']);
    expect(reveal(tree, state, k('p12'))).toBe(state);
  });
});

describe('prune', () => {
  it('entfernt Personen, die es nicht mehr gibt oder nichts mehr zum Einklappen haben', () => {
    const state: CollapseState = {
      up: [k('p07'), 999, k('p01')],
      down: [k('p20')],
      order: [`up:${k('p07')}`, 'up:999', `up:${k('p01')}`, `down:${k('p20')}`],
    };
    expect(prune(state, tree)).toEqual({
      up: [k('p07')],
      down: [],
      order: [`up:${k('p07')}`],
    });
  });
});
