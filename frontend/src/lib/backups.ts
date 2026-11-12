// Sicherungen anzeigen (Plan 8) – reine Formatierung, ohne Oberfläche testbar.
import { L } from './labels.de';

/** Eine Sicherung in data/backups, wie sie GET /api/backups liefert. */
export interface BackupInfo {
  name: string;
  /** Zeitpunkt aus dem Dateinamen, ohne Zeitzone („2026-11-12T17:49:05“). */
  created: string;
  /** Anlass, z. B. „vor-loeschen“; null = von Hand erstellt. */
  reason: string | null;
  size: number;
  /** Personen in der Sicherung; null = unlesbar/beschädigt. */
  persons: number | null;
}

/** „12.11.2026 17:49“ – bewusst aus dem Text gelesen: `new Date()` würde die Zeit ohne
 *  Zeitzonenangabe je nach Browser unterschiedlich deuten. */
export function backupDate(created: string): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(created);
  if (!match) return created;
  const [, year, month, day, hour, minute] = match;
  return `${day}.${month}.${year} ${hour}:${minute}`;
}

export function reasonLabel(reason: string | null): string {
  const known = L.backupReasons as Record<string, string>;
  if (reason === null) return known.manual;
  return known[reason] ?? reason.replace(/-/g, ' ');
}

export function formatSize(bytes: number): string {
  const mb = bytes / 1024 ** 2;
  if (mb >= 1) return `${mb.toLocaleString('de-DE', { maximumFractionDigits: 1 })} MB`;
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

export function personsLabel(persons: number | null): string {
  if (persons === null) return L.backupDamaged;
  return persons === 1 ? '1 Person' : `${persons} Personen`;
}
