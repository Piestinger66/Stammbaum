// Gespeicherte Ansichten (Plan 5): Darstellung, Klapp-Zustand und Kartenpositionen.
import type { StyleId } from '../theme/styles';
import type { CollapseState } from '../tree/collapse';
import type { TextInput, View, ViewDetail, ViewPosition, ViewText } from '../types';
import { APP_HEADERS, ApiError, errorFromResponse, MAX_PHOTO_BYTES, request } from './client';
import { L } from '../labels.de';

export const listViews = (): Promise<View[]> => request('GET', '/views');

export const getView = (id: number): Promise<ViewDetail> => request('GET', `/views/${id}`);

export const createView = (data: {
  name: string;
  style: StyleId;
  copy_from?: number;
}): Promise<ViewDetail> => request('POST', '/views', data);

export const updateView = (
  id: number,
  data: { name?: string; style?: StyleId; collapse?: CollapseState; background_opacity?: number },
): Promise<View> => request('PATCH', `/views/${id}`, data);

export const deleteView = (id: number): Promise<void> => request('DELETE', `/views/${id}`);

/** Setzt die genannten Positionen; nicht genannte bleiben im Backend unverändert. */
export const savePositions = (id: number, positions: ViewPosition[]): Promise<void> =>
  request('PUT', `/views/${id}/positions`, positions);

/** Kartenfarbe für mehrere Personen setzen (null entfernt sie). */
export const setCardColors = (id: number, personIds: number[], color: string | null): Promise<void> =>
  request('PUT', `/views/${id}/colors`, { person_ids: personIds, color });

/** Hintergrundbild hochladen (roher Body wie bei Personenfotos); ersetzt ein vorhandenes. */
export async function uploadBackground(id: number, file: Blob): Promise<View> {
  if (file.size > MAX_PHOTO_BYTES) throw new ApiError(413, 'image_too_large', L.photoTooLarge);
  const response = await fetch(`/api/views/${id}/background`, {
    method: 'PUT',
    headers: { ...APP_HEADERS, 'Content-Type': file.type || 'application/octet-stream' },
    body: file,
  });
  if (!response.ok) throw errorFromResponse(response.status, await response.json().catch(() => null));
  return response.json();
}

export const deleteBackground = (id: number): Promise<void> =>
  request('DELETE', `/views/${id}/background`);

export const createText = (viewId: number, text: TextInput): Promise<ViewText> =>
  request('POST', `/views/${viewId}/texts`, text);

export const updateText = (viewId: number, id: number, text: TextInput): Promise<ViewText> =>
  request('PUT', `/views/${viewId}/texts/${id}`, text);

export const deleteText = (viewId: number, id: number): Promise<void> =>
  request('DELETE', `/views/${viewId}/texts/${id}`);
