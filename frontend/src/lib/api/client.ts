// Einziger Zugang des Frontends zur HTTP-API (Spielregel aus docs/design.md).
import { L } from '../labels.de';
import type { Family, FamilyInput, Person, PersonInput, Tree } from '../types';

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

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    throw errorFromResponse(response.status, payload);
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}

export interface Api {
  getTree(): Promise<Tree>;
  createPerson(input: PersonInput): Promise<Person>;
  updatePerson(id: number, input: PersonInput): Promise<Person>;
  deletePerson(id: number): Promise<void>;
  createFamily(input: FamilyInput): Promise<Family>;
  updateFamily(id: number, input: FamilyInput): Promise<Family>;
  deleteFamily(id: number): Promise<void>;
}

export const api: Api = {
  getTree: () => request('GET', '/tree'),
  createPerson: (input) => request('POST', '/persons', input),
  updatePerson: (id, input) => request('PUT', `/persons/${id}`, input),
  deletePerson: (id) => request('DELETE', `/persons/${id}`),
  createFamily: (input) => request('POST', '/families', input),
  updateFamily: (id, input) => request('PUT', `/families/${id}`, input),
  deleteFamily: (id) => request('DELETE', `/families/${id}`),
};
