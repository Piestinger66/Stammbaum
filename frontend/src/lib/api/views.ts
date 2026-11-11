// Gespeicherte Ansichten (Plan 5): Darstellung, Klapp-Zustand und Kartenpositionen.
import type { StyleId } from '../theme/styles';
import type { CollapseState } from '../tree/collapse';
import type { View, ViewDetail, ViewPosition } from '../types';
import { request } from './client';

export const listViews = (): Promise<View[]> => request('GET', '/views');

export const getView = (id: number): Promise<ViewDetail> => request('GET', `/views/${id}`);

export const createView = (data: {
  name: string;
  style: StyleId;
  copy_from?: number;
}): Promise<ViewDetail> => request('POST', '/views', data);

export const updateView = (
  id: number,
  data: { name?: string; style?: StyleId; collapse?: CollapseState },
): Promise<View> => request('PATCH', `/views/${id}`, data);

export const deleteView = (id: number): Promise<void> => request('DELETE', `/views/${id}`);

/** Setzt die genannten Positionen; nicht genannte bleiben im Backend unverändert. */
export const savePositions = (id: number, positions: ViewPosition[]): Promise<void> =>
  request('PUT', `/views/${id}/positions`, positions);
