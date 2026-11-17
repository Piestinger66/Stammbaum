// Sicherungen auflisten, wiederherstellen und löschen (Plan 8).
import type { BackupInfo } from '../backups';
import { APP_HEADERS, errorFromResponse, request } from './client';

interface RestoreResult {
  /** Name der Sicherheitskopie des Stands vor dem Wiederherstellen. */
  safety_backup: string;
}

export const listBackups = (): Promise<BackupInfo[]> => request('GET', '/backups');

export const restoreBackup = (name: string): Promise<RestoreResult> =>
  request('POST', `/backups/${encodeURIComponent(name)}/restore`);

export const deleteBackup = (name: string): Promise<void> =>
  request('DELETE', `/backups/${encodeURIComponent(name)}`);

/** Sicherung von woanders (USB-Stick, Cloud) hochladen und wiederherstellen – roher Body wie
 *  bei Fotos; das Backend prüft Inhalt und Größe. */
export async function restoreFromFile(file: Blob): Promise<RestoreResult> {
  const response = await fetch('/api/backups/restore', {
    method: 'POST',
    headers: { ...APP_HEADERS, 'Content-Type': 'application/zip' },
    body: file,
  });
  if (!response.ok) {
    throw errorFromResponse(response.status, await response.json().catch(() => null));
  }
  return (await response.json()) as RestoreResult;
}
