// Quellen und Belege (Plan 18). Belege werden sofort gespeichert – unabhängig vom
// „Speichern“ des Formulars, damit ungespeicherte Eingaben dort nicht verloren gehen.
import { L } from '../labels.de';
import type { Citation, CitationInput, Source, SourceInput, SourceUse } from '../types';
import { APP_HEADERS, ApiError, errorFromResponse, MAX_PHOTO_BYTES, request } from './client';

export const listSources = (): Promise<Source[]> => request('GET', '/sources');
export const createSource = (input: SourceInput): Promise<Source> =>
  request('POST', '/sources', input);
export const updateSource = (id: number, input: SourceInput): Promise<Source> =>
  request('PUT', `/sources/${id}`, input);
export const deleteSource = (id: number): Promise<void> => request('DELETE', `/sources/${id}`);
export const sourceUses = (id: number): Promise<SourceUse[]> =>
  request('GET', `/sources/${id}/uses`);

/** Belege einer Person bzw. Familie (alle Angaben, in Reihenfolge des Anlegens). */
export const citationsOf = (owner: CitationOwner): Promise<Citation[]> =>
  request(
    'GET',
    'person_id' in owner
      ? `/persons/${owner.person_id}/citations`
      : `/families/${owner.family_id}/citations`,
  );
export const createCitation = (input: CitationInput): Promise<Citation> =>
  request('POST', '/citations', input);
export const updateCitation = (id: number, input: CitationInput): Promise<Citation> =>
  request('PUT', `/citations/${id}`, input);
export const deleteCitation = (id: number): Promise<void> =>
  request('DELETE', `/citations/${id}`);
export const deleteScan = (citationId: number, scanId: number): Promise<Citation> =>
  request('DELETE', `/citations/${citationId}/scans/${scanId}`);

/** Scan hochladen (roher Body wie beim Foto) – liefert den Beleg mit allen Scans. */
export async function uploadScan(citationId: number, file: Blob): Promise<Citation> {
  if (file.size > MAX_PHOTO_BYTES) throw new ApiError(413, 'image_too_large', L.photoTooLarge);
  const response = await fetch(`/api/citations/${citationId}/scans`, {
    method: 'POST',
    headers: { ...APP_HEADERS, 'Content-Type': file.type || 'application/octet-stream' },
    body: file,
  });
  if (!response.ok) {
    throw errorFromResponse(response.status, await response.json().catch(() => null));
  }
  return (await response.json()) as Citation;
}

export type CitationOwner = { person_id: number } | { family_id: number };
