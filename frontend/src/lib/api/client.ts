// Einziger Zugang des Frontends zur HTTP-API (Spielregel aus docs/design.md).
import { L } from '../labels.de';
import type { Crop, Family, FamilyInput, Person, PersonInput, Tree } from '../types';

export class ApiError extends Error {
  readonly status: number;
  readonly code: string | null;

  constructor(status: number, code: string | null, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

/** Übersetzt eine Fehlerantwort des Backends in eine verständliche Meldung. */
export function errorFromResponse(status: number, body: unknown): ApiError {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (detail && typeof detail === 'object' && !Array.isArray(detail) && 'message' in detail) {
    const { code, message } = detail as { code?: string; message: string };
    return new ApiError(status, code ?? null, message);
  }
  if (Array.isArray(detail)) {
    // Pydantic-Validierungsfehler: eigene Meldungen tragen den Vorspann "Value error, ".
    const message = detail
      .map((item) => String((item as { msg?: string })?.msg ?? '').replace(/^Value error, /, ''))
      .filter(Boolean)
      .join(' ');
    return new ApiError(status, 'validation', message || L.invalidInput);
  }
  return new ApiError(status, null, L.serverError(status));
}

/** Pflicht-Header für ändernde Anfragen (Security F2, backend/stammbaum/security.py): Fremde
 *  Seiten – auch andere localhost-Adressen – können ihn ohne CORS-Freigabe nicht setzen. */
export const APP_HEADERS = { 'X-Stammbaum': '1' } as const;

export async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    headers:
      body === undefined ? APP_HEADERS : { ...APP_HEADERS, 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    throw errorFromResponse(response.status, payload);
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}

/** Größte erlaubte Bilddatei – gleicher Wert wie im Backend (services/photos.py). */
export const MAX_PHOTO_BYTES = 20 * 1024 * 1024;

/** Vorschaubild zur Foto-Adresse aus dem Backend (`…/photo?v=abc` → `…&size=thumb`). */
export function thumbUrl(photoUrl: string): string {
  return `${photoUrl}${photoUrl.includes('?') ? '&' : '?'}size=thumb`;
}

/** Lädt ein Foto hoch (roher Body, kein Formular) und liefert die aktualisierte Person. */
export async function uploadPhoto(personId: number, file: Blob): Promise<Person> {
  if (file.size > MAX_PHOTO_BYTES) {
    throw new ApiError(413, 'image_too_large', L.photoTooLarge);
  }
  const response = await fetch(`/api/persons/${personId}/photo`, {
    method: 'PUT',
    headers: { ...APP_HEADERS, 'Content-Type': file.type || 'application/octet-stream' },
    body: file,
  });
  if (!response.ok) {
    throw errorFromResponse(response.status, await response.json().catch(() => null));
  }
  return (await response.json()) as Person;
}

export const deletePhoto = (personId: number): Promise<void> =>
  request('DELETE', `/persons/${personId}/photo`);

/** Ausschnitt fürs Vorschaubild speichern – liefert die Person mit neuer photo_url. */
export const setPhotoCrop = (personId: number, crop: Crop): Promise<Person> =>
  request('PUT', `/persons/${personId}/photo/crop`, crop);

export interface Api {
  getTree(): Promise<Tree>;
  createPerson(input: PersonInput): Promise<Person>;
  updatePerson(id: number, input: PersonInput): Promise<Person>;
  deletePerson(id: number): Promise<void>;
  /** Mehrere Personen löschen; das Backend legt vorher eine Sicherung an. */
  deletePersons(ids: number[]): Promise<{ deleted: number; backup: string }>;
  createFamily(input: FamilyInput): Promise<Family>;
  updateFamily(id: number, input: FamilyInput): Promise<Family>;
  deleteFamily(id: number): Promise<void>;
}

export const api: Api = {
  getTree: () => request('GET', '/tree'),
  createPerson: (input) => request('POST', '/persons', input),
  updatePerson: (id, input) => request('PUT', `/persons/${id}`, input),
  deletePerson: (id) => request('DELETE', `/persons/${id}`),
  deletePersons: (ids) => request('POST', '/persons/delete', { person_ids: ids }),
  createFamily: (input) => request('POST', '/families', input),
  updateFamily: (id, input) => request('PUT', `/families/${id}`, input),
  deleteFamily: (id) => request('DELETE', `/families/${id}`),
};
