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
