import { describe, expect, it } from 'vitest';
import { loadTestFamily, personId as k } from '../test/testFamily';
import { focusOf } from './focus';

const tree = loadTestFamily();
// Ernst (p09): Eltern Friedrich (p03) + Anna (p04), Schwester Hedwig (p07),
// Partnerin Helga (p10), Sohn Klaus (p17).
const familyOf = (a: string, b: string) =>
  tree.families.find(
    (f) =>
      [f.partner1_id, f.partner2_id].includes(k(a)) && [f.partner1_id, f.partner2_id].includes(k(b)),
  )!.id;
const origin = familyOf('p03', 'p04');
const own = familyOf('p09', 'p10');

describe('focusOf', () => {
  const focus = focusOf(tree, k('p09'));

  it('umfasst Person, Partner, Eltern und Kinder – nicht Geschwister', () => {
    expect([...focus.persons].sort((a, b) => a - b)).toEqual(
      ['p03', 'p04', 'p09', 'p10', 'p17'].map(k).sort((a, b) => a - b),
    );
    expect(focus.persons.has(k('p07'))).toBe(false);
  });

  it('umfasst eigene und Herkunftsfamilie', () => {
    expect([...focus.families].sort()).toEqual([origin, own].sort());
  });

  it('stuft Linien ein: Kinder kräftig (down), Eltern (up), Rest blass', () => {
    expect(focus.edge(`${own}-p${k('p09')}`)).toBe('down');
    expect(focus.edge(`${own}-p${k('p10')}`)).toBe('down');
    expect(focus.edge(`${own}-c${k('p17')}`)).toBe('down');
    expect(focus.edge(`${origin}-p${k('p03')}`)).toBe('up');
    expect(focus.edge(`${origin}-c${k('p09')}`)).toBe('up');
    expect(focus.edge(`${origin}-c${k('p07')}`)).toBeNull(); // Linie zur Schwester
    expect(focus.edge('999-p1')).toBeNull();
  });

  it('kommt mit einer Person ohne Familien aus', () => {
    const alone = focusOf({ persons: tree.persons, families: [] }, k('p09'));
    expect([...alone.persons]).toEqual([k('p09')]);
    expect(alone.families.size).toBe(0);
  });
});
