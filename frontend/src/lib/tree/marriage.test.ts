import { describe, expect, it } from 'vitest';
import { loadTestFamily, personId as k } from '../test/testFamily';
import { familyMark } from './marriage';

const tree = loadTestFamily();
const familyOf = (a: string, b: string) =>
  tree.families.find(
    (f) =>
      [f.partner1_id, f.partner2_id].includes(k(a)) && [f.partner1_id, f.partner2_id].includes(k(b)),
  )!;

describe('familyMark', () => {
  it('Ehe ohne Ende: verschlungene Ringe', () => {
    expect(familyMark(familyOf('p09', 'p10'))).toBe('married');
  });

  it('Ehe mit Ende (Scheidung): getrennte Ringe', () => {
    expect(familyMark(familyOf('p17', 'p21'))).toBe('ended');
  });

  it('Partnerschaft – auch beendete – bleibt beim Kreis', () => {
    expect(familyMark(familyOf('p06', 'p11'))).toBe('plain');
    expect(familyMark(familyOf('p25', 'p16'))).toBe('plain');
  });

  it('unbekannte Art bleibt beim Kreis', () => {
    expect(familyMark({ kind: 'unknown', end_date: null })).toBe('plain');
  });
});
