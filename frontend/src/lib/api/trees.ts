// Mehrere Stammbäume (Plan 10): auflisten, anlegen, umbenennen, öffnen, löschen.
import type { GedcomReport, TreeInfo } from '../trees';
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
export const createTreeFromFile = (name: string, file: Blob): Promise<TreeInfo> =>
  upload(`/trees/from-backup?name=${encodeURIComponent(name)}`, file, 'application/zip');

/** Neuer Baum aus einer GEDCOM-Datei (Plan 12) – öffnet ihn nicht, liefert den Importbericht. */
export const createTreeFromGedcom = (
  name: string,
  file: Blob,
): Promise<{ tree: TreeInfo; report: GedcomReport }> =>
  upload(`/trees/from-gedcom?name=${encodeURIComponent(name)}`, file, 'application/octet-stream');

async function upload<T>(path: string, file: Blob, type: string): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method: 'POST',
    headers: { 'Content-Type': type },
    body: file,
  });
  if (!response.ok) {
    throw errorFromResponse(response.status, await response.json().catch(() => null));
  }
  return (await response.json()) as T;
}
