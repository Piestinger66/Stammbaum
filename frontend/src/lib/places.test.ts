import { describe, expect, it } from 'vitest';
import {
  coordinateError,
  filterPlaces,
  isNewPlace,
  mapLink,
  matchingPlace,
  normalizePlaceName,
  parseCoordinate,
  placeKey,
  searchPlaces,
} from './places';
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

describe('Übersicht: Suche, Koordinaten, Kartenlink', () => {
  it('zeigt ohne Suchtext alle Orte', () => {
    expect(searchPlaces(PLACES, ' ')).toBe(PLACES);
    expect(searchPlaces(PLACES, 'ried').map((p) => p.id)).toEqual([3]);
  });

  it('liest Koordinaten mit Komma oder Punkt', () => {
    expect(parseCoordinate('48,21')).toBe(48.21);
    expect(parseCoordinate(' -13.5 ')).toBe(-13.5);
    expect(parseCoordinate('')).toBeNull();
    expect(parseCoordinate(null)).toBeNull();
    expect(parseCoordinate('N48')).toBeNaN();
    expect(parseCoordinate('1e3')).toBeNaN();
    expect(parseCoordinate('Infinity')).toBeNaN();
  });

  it('prüft Koordinaten wie das Backend', () => {
    expect(coordinateError(null, null)).toBe('');
    expect(coordinateError(48, null)).toBe('both');
    expect(coordinateError(90.1, 0)).toBe('latitude');
    expect(coordinateError(NaN, 0)).toBe('latitude');
    expect(coordinateError(0, -180.5)).toBe('longitude');
    expect(coordinateError(-90, 180)).toBe('');
  });

  it('baut den Kartenlink nur aus gültigen Zahlen', () => {
    expect(mapLink(48.21, 13.49)).toBe(
      'https://www.openstreetmap.org/?mlat=48.21&mlon=13.49#map=14/48.21/13.49',
    );
    expect(mapLink(null, null)).toBeNull();
    expect(mapLink(91, 0)).toBeNull();
    expect(mapLink(NaN, 0)).toBeNull();
  });
});
