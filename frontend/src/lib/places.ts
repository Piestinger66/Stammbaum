// Reine Hilfen für Orte (Plan 19) – ohne Svelte, gut testbar.
import type { Place } from './types';

/** Leerraum vereinheitlicht, wie das Backend den Namen speichert. */
export const normalizePlaceName = (text: string): string => text.split(/\s+/).filter(Boolean).join(' ');

/** Vergleichsschlüssel wie `place_key` im Backend (Python `casefold`: auch ß → ss). */
export const placeKey = (text: string): string =>
  normalizePlaceName(text).toLocaleLowerCase('de').replace(/ß/g, 'ss');

/** Für die Suche zusätzlich ohne Akzente/Umlautpunkte: „munchen“ findet „München“. */
const fold = (text: string) => placeKey(text).normalize('NFKD').replace(/\p{M}/gu, '');

/** Vorschläge zum eingegebenen Text: erst Orte, die so beginnen, dann solche, die ihn enthalten;
 *  jeweils nach Namen sortiert. Leerer Text → keine Vorschläge. */
export function filterPlaces(places: Place[], query: string, max = 8): Place[] {
  const q = fold(query);
  if (!q) return [];
  const starts: Place[] = [];
  const contains: Place[] = [];
  for (const place of places) {
    const name = fold(place.name);
    if (name.startsWith(q)) starts.push(place);
    else if (name.includes(q)) contains.push(place);
  }
  const byName = (a: Place, b: Place) => a.name.localeCompare(b.name, 'de');
  return [...starts.sort(byName), ...contains.sort(byName)].slice(0, max);
}

/** Der Ort, den das Backend für diesen Text nimmt – oder undefined (dann legt es ihn neu an). */
export function matchingPlace(places: Place[], text: string | null): Place | undefined {
  const key = placeKey(text ?? '');
  return key ? places.find((p) => placeKey(p.name) === key) : undefined;
}

/** Wird beim Speichern ein neuer Ort angelegt? */
export function isNewPlace(places: Place[], text: string | null): boolean {
  return placeKey(text ?? '') !== '' && matchingPlace(places, text) === undefined;
}

/** Liste der Übersicht: ohne Suchtext alle Orte (Reihenfolge wie geliefert), sonst die Treffer. */
export function searchPlaces(places: Place[], query: string): Place[] {
  return query.trim() ? filterPlaces(places, query, Infinity) : places;
}

/** Koordinate aus dem Eingabefeld: Komma oder Punkt als Dezimalzeichen, leer → null,
 *  Unlesbares → NaN (das Formular zeigt dann einen Fehler). */
export function parseCoordinate(text: string | null): number | null {
  const t = (text ?? '').trim().replace(',', '.');
  if (!t) return null;
  return /^[+-]?(\d+\.?\d*|\.\d+)$/.test(t) ? Number(t) : NaN;
}

/** Fehlertext für Breite/Länge oder '' – dieselben Regeln wie das Backend. */
export function coordinateError(latitude: number | null, longitude: number | null): string {
  if (latitude === null && longitude === null) return '';
  if (latitude === null || longitude === null) return 'both';
  if (!Number.isFinite(latitude) || latitude < -90 || latitude > 90) return 'latitude';
  if (!Number.isFinite(longitude) || longitude < -180 || longitude > 180) return 'longitude';
  return '';
}

/** Link zu OpenStreetMap – nur aus gültigen Zahlen gebaut, sonst null. Die App selbst lädt
 *  nichts aus dem Internet; der Link öffnet sich im Browser. */
export function mapLink(latitude: number | null, longitude: number | null): string | null {
  if (latitude === null || longitude === null || coordinateError(latitude, longitude)) return null;
  const lat = String(latitude);
  const lon = String(longitude);
  return `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=14/${lat}/${lon}`;
}
