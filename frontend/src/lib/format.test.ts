import { describe, expect, it } from 'vitest';
import {
  birthNameSuffix,
  initials,
  formatFuzzyDate,
  formatPartialDate,
  fullName,
  lifeSpan,
  parsePartialDate,
  truncate,
  aspectRatio,
  nameList,
} from './format';

describe('formatPartialDate', () => {
  it('formatiert vollständige und unvollständige Daten', () => {
    expect(formatPartialDate({ year: 1890, month: 3, day: 2 })).toBe('02.03.1890');
    expect(formatPartialDate({ year: 1890, month: 3 })).toBe('03.1890');
    expect(formatPartialDate({ year: 1890 })).toBe('1890');
  });
});

describe('formatFuzzyDate', () => {
  it('setzt den Qualifier davor', () => {
    expect(formatFuzzyDate({ qualifier: 'about', date1: { year: 1890 } })).toBe('um 1890');
    expect(formatFuzzyDate({ qualifier: 'before', date1: { year: 1920 } })).toBe('vor 1920');
    expect(formatFuzzyDate({ qualifier: 'after', date1: { year: 1924 } })).toBe('nach 1924');
    expect(formatFuzzyDate({ qualifier: 'exact', date1: { year: 1919, month: 5, day: 2 } })).toBe(
      '02.05.1919',
    );
  });

  it('formatiert Zeitspannen', () => {
    expect(
      formatFuzzyDate({ qualifier: 'between', date1: { year: 1918 }, date2: { year: 1921 } }),
    ).toBe('zwischen 1918 und 1921');
  });

  it('liefert für fehlende Daten einen leeren Text', () => {
    expect(formatFuzzyDate(null)).toBe('');
  });
});

describe('Namen und Lebensdaten', () => {
  const person = {
    title: 'Dr.',
    given_names: 'Ernst',
    surname: 'Lindner',
    birth_name: null,
    birth_date: { qualifier: 'exact' as const, date1: { year: 1924 } },
    death_date: { qualifier: 'about' as const, date1: { year: 1999 } },
  };

  it('setzt den vollen Namen zusammen', () => {
    expect(fullName(person)).toBe('Dr. Ernst Lindner');
    expect(fullName({ title: null, given_names: '', surname: '' })).toBe('Unbenannt');
  });

  it('formatiert die Lebensdaten', () => {
    expect(lifeSpan(person)).toBe('* 1924  † um 1999');
    expect(lifeSpan({ birth_date: null, death_date: null })).toBe('');
  });

  it('zeigt den Geburtsnamen', () => {
    expect(birthNameSuffix({ birth_name: 'Huber' })).toBe('geb. Huber');
    expect(birthNameSuffix({ birth_name: null })).toBe('');
  });
});

describe('parsePartialDate', () => {
  it('erkennt die drei Schreibweisen', () => {
    expect(parsePartialDate('2.5.1919')).toEqual({ year: 1919, month: 5, day: 2 });
    expect(parsePartialDate('05.1919')).toEqual({ year: 1919, month: 5, day: null });
    expect(parsePartialDate(' 1919 ')).toEqual({ year: 1919, month: null, day: null });
  });

  it('liefert null für leere Eingaben', () => {
    expect(parsePartialDate('   ')).toBeNull();
  });

  it('lehnt Unsinn ab', () => {
    expect(() => parsePartialDate('gestern')).toThrow('kein gültiges Datum');
    expect(() => parsePartialDate('13.1919')).toThrow('kein gültiges Datum');
  });
});

describe('truncate', () => {
  it('kürzt mit Auslassungszeichen', () => {
    expect(truncate('Berger', 10)).toBe('Berger');
    expect(truncate('Grafikdesignerin', 8)).toBe('Grafikd…');
  });
});

describe('initials', () => {
  it('nimmt den ersten Vornamen und den Nachnamen', () => {
    expect(initials({ given_names: 'anna Maria', surname: 'Schmidt' })).toBe('AS');
    expect(initials({ given_names: 'Örjan', surname: '' })).toBe('Ö');
  });

  it('liefert ein Fragezeichen ohne Namen', () => {
    expect(initials({ given_names: ' ', surname: '' })).toBe('?');
  });
});

describe('nameList', () => {
  it('zählt Namen auf und kürzt lange Listen', () => {
    expect(nameList(['A', 'B'])).toBe('A\nB');
    expect(nameList(['A', 'B', 'C', 'D'], 2)).toBe('A\nB\n… und 2 weitere');
  });
});

describe('aspectRatio', () => {
  it('Seitenverhältnis mit einer Nachkommastelle, die längere Seite zuerst als Zahl', () => {
    expect(aspectRatio(2860, 1015)).toBe('2,8 : 1');
    expect(aspectRatio(1000, 1500)).toBe('1 : 1,5');
    expect(aspectRatio(1200, 1200)).toBe('1 : 1');
  });
});
