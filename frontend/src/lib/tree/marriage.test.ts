import { describe, expect, it } from 'vitest';
import { loadTestFamily, personId as k } from '../test/testFamily';
import { familyMark, labelRooms, marriageLabel, marriageTooltip } from './marriage';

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

const wedding = {
  kind: 'marriage' as const,
  marriage_date: { qualifier: 'exact' as const, date1: { year: 1950, month: 5, day: 12 } },
  marriage_place: 'Graz',
  end_date: null,
};

describe('marriageLabel', () => {
  it('ganzes Datum mit Ringsymbol, wenn Platz ist', () => {
    expect(marriageLabel(wedding)).toBe('⚭ 12.05.1950');
  });

  it('bei wenig Platz nur das Jahr', () => {
    expect(marriageLabel(wedding, 60)).toBe('⚭ 1950');
  });

  it('ungefähre Angaben behalten ihr Wort, auch nur mit Jahr', () => {
    const about = { ...wedding, marriage_date: { ...wedding.marriage_date, qualifier: 'about' as const } };
    expect(marriageLabel(about, 60)).toBe('⚭ um 1950');
  });

  it('ohne Datum keine Beschriftung', () => {
    expect(marriageLabel({ ...wedding, marriage_date: null })).toBeNull();
  });

  it('Partnerschaft: Datum ohne Ringsymbol', () => {
    expect(marriageLabel({ ...wedding, kind: 'partnership' })).toBe('12.05.1950');
  });
});

describe('marriageTooltip', () => {
  it('Heirat mit Datum und Ort, dann der Klick-Hinweis', () => {
    expect(marriageTooltip(wedding)).toBe('Heirat 12.05.1950 in Graz\nFamilie bearbeiten');
  });

  it('beendete Ehe nennt das Ende', () => {
    const ended = { ...wedding, end_date: { qualifier: 'exact' as const, date1: { year: 1970 } } };
    expect(marriageTooltip(ended)).toBe('Heirat 12.05.1950 in Graz\nEnde 1970\nFamilie bearbeiten');
  });

  it('nur Ort, ohne Datum', () => {
    expect(marriageTooltip({ ...wedding, marriage_date: null })).toBe('Heirat in Graz\nFamilie bearbeiten');
  });

  it('ohne Angaben nur der Klick-Hinweis', () => {
    expect(marriageTooltip({ ...wedding, marriage_date: null, marriage_place: null })).toBe(
      'Familie bearbeiten',
    );
  });
});

describe('labelRooms', () => {
  it('Abstand zum nächsten Knotenpunkt auf derselben Höhe', () => {
    const rooms = labelRooms([
      { id: 1, x: 0, y: 100 },
      { id: 2, x: 70, y: 100 },
      { id: 3, x: 300, y: 100 },
      { id: 4, x: 10, y: 400 },
    ]);
    expect(rooms.get(1)).toBe(70);
    expect(rooms.get(3)).toBe(230);
    expect(rooms.get(4)).toBe(Infinity);
  });
});
