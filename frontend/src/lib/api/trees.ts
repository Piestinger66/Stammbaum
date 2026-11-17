// Mehrere Stammbäume (Plan 10): auflisten, anlegen, umbenennen, öffnen, löschen.
import type { GedcomReport, TreeInfo } from '../trees';
import { APP_HEADERS, errorFromResponse, request } from './client';
import type { PickedGedcom } from './files';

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

/** Neuer Baum aus einer GEDCOM-Datei, ZIP oder GEDZIP (Plan 12, 14) – öffnet ihn nicht,
 *  liefert den Importbericht. Quelle: im Programmfenster die Kennung aus dem Dialog (der Server
 *  liest die Datei an ihrem Ort, Fotos daneben inklusive), im Browser die Datei selbst. */
export function createTreeFromGedcom(
  name: string,
  source: Blob | PickedGedcom,
  fetchFn: typeof fetch = fetch,
): Promise<{ tree: TreeInfo; report: GedcomReport }> {
  const query = new URLSearchParams({ name });
  if (source instanceof Blob) {
    return upload(`/trees/from-gedcom?${query}`, source, 'application/octet-stream', fetchFn);
  }
  query.set('pick', source.token);
  return send(`/trees/from-gedcom?${query}`, { method: 'POST' }, fetchFn);
}

function upload<T>(path: string, file: Blob, type: string, fetchFn: typeof fetch = fetch) {
  return send<T>(
    path,
    { method: 'POST', headers: { 'Content-Type': type }, body: file },
    fetchFn,
  );
}

async function send<T>(path: string, init: RequestInit, fetchFn: typeof fetch): Promise<T> {
  const response = await fetchFn(`/api${path}`, {
    ...init,
    headers: { ...APP_HEADERS, ...(init.headers as Record<string, string> | undefined) },
  });
  if (!response.ok) {
    throw errorFromResponse(response.status, await response.json().catch(() => null));
  }
  return (await response.json()) as T;
}
