// Ortsverzeichnis (Plan 19). Person/Familie speichern Orte weiter über den Namen –
// diese Aufrufe dienen den Vorschlägen im Formular und der Übersicht „Orte“.
import type { Place, PlaceInput, PlaceUse } from '../types';
import { request } from './client';

export const listPlaces = (): Promise<Place[]> => request('GET', '/places');
export const createPlace = (input: PlaceInput): Promise<Place> =>
  request('POST', '/places', input);
export const updatePlace = (id: number, input: PlaceInput): Promise<Place> =>
  request('PUT', `/places/${id}`, input);
export const deletePlace = (id: number): Promise<void> => request('DELETE', `/places/${id}`);
export const placeUses = (id: number): Promise<PlaceUse[]> => request('GET', `/places/${id}/uses`);
/** `id` geht in `into` auf; Antwort ist der Zielort. */
export const mergePlace = (id: number, into: number): Promise<Place> =>
  request('POST', `/places/${id}/merge`, { into });
