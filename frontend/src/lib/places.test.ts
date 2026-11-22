import { describe, expect, it } from 'vitest';
import { filterPlaces, isNewPlace, matchingPlace, normalizePlaceName, placeKey } from './places';
import type { Place } from './types';

const place = (id: number, name: string): Place => ({
  id,
  name,
  parish: null,
  latitude: null,
  longitude: null,
  note: null,
  uses: 0,
});

const PLACES = [
  place(1, 'München'),
  place(2, 'Bad Ischl'),
  place(3, 'Ried im Innkreis'),
  place(4, 'Ischgl'),
  place(5, 'Großraming'),
];

describe('placeKey', () => {
  it('vereinheitlicht Leerraum und Schreibung wie das Backend', () => {
    expect(normalizePlaceName('  Ried   im Innkreis ')).toBe('Ried im Innkreis');
    expect(placeKey('  RIED im  innkreis')).toBe('ried im innkreis');
    expect(placeKey('Großraming')).toBe('grossraming'); // casefold: ß → ss
  });
});

describe('filterPlaces', () => {
  it('zeigt erst Treffer am Anfang, dann im Namen, jeweils sortiert', () => {
    expect(filterPlaces(PLACES, 'isch').map((p) => p.name)).toEqual(['Ischgl', 'Bad Ischl']);
  });

  it('findet ohne Umlaute und ß', () => {
    expect(filterPlaces(PLACES, 'munch').map((p) => p.id)).toEqual([1]);
    expect(filterPlaces(PLACES, 'grossr').map((p) => p.id)).toEqual([5]);
  });

  it('liefert bei leerem Text nichts und begrenzt die Anzahl', () => {
    expect(filterPlaces(PLACES, '   ')).toEqual([]);
    expect(filterPlaces(PLACES, 'i', 2)).toHaveLength(2);
  });
});

describe('matchingPlace / isNewPlace', () => {
  it('erkennt vorhandene Orte trotz anderer Schreibung', () => {
    expect(matchingPlace(PLACES, ' münchen ')?.id).toBe(1);
    expect(isNewPlace(PLACES, 'MÜNCHEN')).toBe(false);
    expect(isNewPlace(PLACES, 'grossraming')).toBe(false);
  });

  it('meldet neue Orte, aber nicht leere Eingaben', () => {
    expect(isNewPlace(PLACES, 'Munchen')).toBe(true); // ohne Umlaut ist es ein anderer Name
    expect(isNewPlace(PLACES, 'Wels')).toBe(true);
    expect(isNewPlace(PLACES, '  ')).toBe(false);
    expect(isNewPlace(PLACES, null)).toBe(false);
  });
});
