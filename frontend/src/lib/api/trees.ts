// Mehrere Stammbäume (Plan 10): auflisten, anlegen, umbenennen, öffnen, löschen.
import type { TreeInfo } from '../trees';
import { errorFromResponse, request } from './client';

export const listTrees = (): Promise<TreeInfo[]> => request('GET', '/trees');

/** Legt einen leeren Baum an – öffnet ihn aber nicht. */
export const createTree = (name: string): Promise<TreeInfo> =>
  request('POST', '/trees', { name });

export const renameTree = (id: string, name: string): Promise<TreeInfo> =>
  request('PUT', `/trees/${encodeURIComponent(id)}`, { name });

/** Wechselt im Backend den Baum. Danach die Seite neu laden – nichts vom alten Baum darf im
 *  Speicher bleiben (Rückgängig-Verlauf, Auswahl, Ansicht). */
export const openTree = (id: string): Promise<TreeInfo> =>
  request('POST', `/trees/${encodeURIComponent(id)}/open`);

/** Nur ein nicht geöffneter Baum; name = zur Bestätigung eingetippter Name. */
export const deleteTree = (id: string, name: string): Promise<void> =>
  request('POST', `/trees/${encodeURIComponent(id)}/delete`, { name });

/** Testfamilie laden und öffnen; ersetzt nur einen vorhandenen Baum „Testfamilie“. */
export const loadTestfamily = (): Promise<TreeInfo> => request('POST', '/trees/testfamily');

/** Neuer Baum aus einer Sicherungsdatei – roher Body wie beim Wiederherstellen. */
export async function createTreeFromFile(name: string, file: Blob): Promise<TreeInfo> {
  const response = await fetch(`/api/trees/from-backup?name=${encodeURIComponent(name)}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/zip' },
    body: file,
  });
  if (!response.ok) {
    throw errorFromResponse(response.status, await response.json().catch(() => null));
  }
  return (await response.json()) as TreeInfo;
}
