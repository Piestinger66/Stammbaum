import { describe, expect, it } from 'vitest';
import { CARD_H } from './layout';
import { cardHeight, infoLines, nameLines } from './cardContent';

const exact = (year: number, month?: number, day?: number) => ({
  qualifier: 'exact' as const,
  date1: { year, month: month ?? null, day: day ?? null },
});

const base = {
  title: null,
  given_names: 'Anna',
  surname: 'Berger',
  birth_name: null,
  birth_date: null,
  birth_place: null,
  death_date: null,
  death_place: null,
  occupation: null,
};

describe('nameLines', () => {
  it('kurzer Name in einer Zeile', () => {
    expect(nameLines(base)).toEqual(['Anna Berger']);
  });

  it('langer Name bricht an Leerzeichen um', () => {
    const p = { ...base, title: 'Dipl.-Ing.', given_names: 'Thomas Alexander', surname: 'Berger' };
    expect(nameLines(p)).toEqual(['Dipl.-Ing. Thomas', 'Alexander Berger']);
  });

  it('höchstens zwei Zeilen, Rest mit „…“', () => {
    const p = {
      ...base,
      title: 'Prof. Dr. med.',
      given_names: 'Maximilian Friedrich Wilhelm',
      surname: 'von Hohenberg-Lindner',
    };
    const lines = nameLines(p);
    expect(lines).toHaveLength(2);
    expect(lines[1].endsWith('…')).toBe(true);
    expect(lines.every((l) => l.length <= 22)).toBe(true);
  });

  it('ein einzelnes überlanges Wort wird gekürzt', () => {
    const p = { ...base, given_names: '', surname: 'Donaudampfschifffahrtsgesellschaft' };
    const lines = nameLines(p);
    expect(lines).toHaveLength(1);
    expect(lines[0]).toHaveLength(22);
    expect(lines[0].endsWith('…')).toBe(true);
  });

  it('ohne Namen der Platzhalter', () => {
    expect(nameLines({ ...base, given_names: '', surname: '' })).toEqual(['Unbenannt']);
  });
});

describe('infoLines', () => {
  it('Geburt und Tod je eigene Zeile mit Ort', () => {
    const p = {
      ...base,
      birth_name: 'Lindner',
      birth_date: exact(1920, 3, 12),
      birth_place: 'Graz',
      death_date: exact(1990, 1, 5),
      death_place: 'Wien',
      occupation: 'Lehrerin',
    };
    expect(infoLines(p)).toEqual([
      'geb. Lindner',
      '* 12.03.1920 Graz',
      '† 05.01.1990 Wien',
      'Lehrerin',
    ]);
  });

  it('Ort ohne Datum und Datum ohne Ort', () => {
    const p = { ...base, birth_place: ' Graz ', death_date: exact(1990) };
    expect(infoLines(p)).toEqual(['* Graz', '† 1990']);
  });

  it('leere Angaben entfallen', () => {
    expect(infoLines(base)).toEqual([]);
  });

  it('lange Zeilen werden gekürzt', () => {
    const p = { ...base, birth_date: exact(1920, 3, 12), birth_place: 'Sankt Johann im Pongau, Salzburg' };
    const [line] = infoLines(p);
    expect(line).toHaveLength(28);
    expect(line.endsWith('…')).toBe(true);
  });
});

describe('cardHeight', () => {
  it('Mindesthöhe wie bisher', () => {
    expect(cardHeight(base)).toBe(CARD_H);
    // Name + 3 Zeilen passten schon bisher in 80 px.
    expect(
      cardHeight({ ...base, birth_name: 'Lindner', birth_date: exact(1920), occupation: 'Lehrerin' }),
    ).toBe(CARD_H);
  });

  it('wächst mit jeder weiteren Zeile', () => {
    const full = {
      ...base,
      birth_name: 'Lindner',
      birth_date: exact(1920),
      death_date: exact(1990),
      occupation: 'Lehrerin',
    };
    // Name 22, Zeilen 40/56/72/88 → 88 + 8
    expect(cardHeight(full)).toBe(96);
    const longName = { ...full, title: 'Dipl.-Ing.', given_names: 'Thomas Alexander' };
    expect(cardHeight(longName)).toBe(96 + 18);
  });
});
