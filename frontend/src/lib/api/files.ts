// Datei-Abstraktion (Spielregel aus docs/design.md): Im Browser ein normaler Download,
// im pywebview-Fenster ein nativer „Speichern unter“-Dialog (POST /api/files/save).
// Auch im Fenster läuft alles über die HTTP-API – das Backend öffnet den Dialog.
import { L } from '../labels.de';
import { APP_HEADERS, errorFromResponse, request } from './client';
import { imageFileName, type ImageFormat } from '../export/image';

export type FileKind = 'gedcom' | 'backup';

/** Nur für GEDCOM: Lebende anonymisieren (Plan 9). Fehlt die Angabe, anonymisiert das Backend. */
export interface SaveOptions {
  anonymizeLiving: boolean;
}

export const gedcomQuery = (options: SaveOptions | undefined): string =>
  options ? `?anonymize_living=${options.anonymizeLiving}` : '';

export function filenameFromHeader(header: string | null): string | null {
  if (!header) return null;
  // Umlaute im Namen schickt der Server als filename*=utf-8''… (RFC 5987)
  const encoded = /filename\*=utf-8''([^;]+)/i.exec(header);
  if (encoded) {
    try {
      return decodeURIComponent(encoded[1]);
    } catch {
      // kaputt kodiert – dann den einfachen Namen versuchen
    }
  }
  const match = /filename="?([^";*]+)"?/i.exec(header);
  return match ? match[1] : null;
}

const DOWNLOADS: Record<FileKind, { path: string; method: 'GET' | 'POST'; fallback: string }> = {
  gedcom: { path: '/export/gedcom', method: 'GET', fallback: 'stammbaum.ged' },
  backup: { path: '/backup', method: 'POST', fallback: 'stammbaum-sicherung.zip' },
};

async function download(kind: FileKind, options?: SaveOptions) {
  const { path, method, fallback } = DOWNLOADS[kind];
  const response = await fetch(`/api${path}${gedcomQuery(options)}`, {
    method,
    headers: APP_HEADERS,
  });
  if (!response.ok) {
    throw errorFromResponse(response.status, await response.json().catch(() => null));
  }
  const name = filenameFromHeader(response.headers.get('Content-Disposition')) ?? fallback;
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  link.click();
  URL.revokeObjectURL(url);
}

export interface FileDeps {
  nativeSaveDialog(): Promise<boolean>;
  nativeSave(kind: FileKind, options?: SaveOptions): Promise<{ saved: string | null }>;
  download(kind: FileKind, options?: SaveOptions): Promise<void>;
}

// Die Umgebung ändert sich zur Laufzeit nicht → nur einmal fragen.
interface Capabilities {
  native_save_dialog: boolean;
  native_open_dialog: boolean;
}
let capabilities: Promise<Capabilities> | undefined;
const getCapabilities = () => (capabilities ??= request<Capabilities>('GET', '/capabilities'));

/** Gibt es einen nativen Öffnen-Dialog (nur im Programmfenster, Wunschliste 7)? */
export const nativeOpenDialog = (): Promise<boolean> =>
  getCapabilities().then((c) => c.native_open_dialog);

const browserDeps: FileDeps = {
  nativeSaveDialog: () => getCapabilities().then((c) => c.native_save_dialog),
  nativeSave: (kind, options) =>
    request('POST', '/files/save', options ? { kind, anonymize_living: options.anonymizeLiving } : { kind }),
  download,
};

/** Speichert Export/Sicherung. Liefert eine Meldung für den Nutzer oder null (nichts zu sagen). */
export async function saveFile(
  kind: FileKind,
  deps: FileDeps = browserDeps,
  options?: SaveOptions,
): Promise<string | null> {
  if (!(await deps.nativeSaveDialog())) {
    await deps.download(kind, options); // der Browser zeigt den Download selbst an
    return null;
  }
  const { saved } = await deps.nativeSave(kind, options);
  return saved === null ? null : L.savedAs(saved); // null = im Dialog abgebrochen
}

export const exportGedcom = (anonymizeLiving = true, deps: FileDeps = browserDeps) =>
  saveFile('gedcom', deps, { anonymizeLiving });

export const gedcomSummary = (): Promise<{ living: number; total: number }> =>
  request('GET', '/export/gedcom/summary');
export const createBackup = () => saveFile('backup');

// --- Bild der Ansicht (Plan 6, Schritt 6): Inhalt entsteht im Frontend ---

/** Speichert ein Bild: im Browser als Download, im Fenster über den nativen Dialog. */
export async function saveImage(
  blob: Blob,
  format: ImageFormat,
  viewName: string,
  native: () => Promise<boolean> = browserDeps.nativeSaveDialog,
): Promise<string | null> {
  if (!(await native())) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = imageFileName(viewName, format);
    link.click();
    URL.revokeObjectURL(url);
    return null;
  }
  const query = new URLSearchParams({ format, name: viewName });
  const response = await fetch(`/api/files/save-image?${query}`, {
    method: 'POST',
    headers: APP_HEADERS,
    body: blob,
  });
  if (!response.ok) {
    throw errorFromResponse(response.status, await response.json().catch(() => null));
  }
  const { saved } = (await response.json()) as { saved: string | null };
  return saved === null ? null : L.savedAs(saved);
}

// --- Datei öffnen im Programmfenster (Wunschliste 7) ---

/** Startordner: Sicherungen des geöffneten Baums oder Sicherungen gelöschter Bäume. */
export type PickStart = 'backups' | 'deleted';

/**
 * Öffnet im Programmfenster den nativen Öffnen-Dialog gleich im passenden Datenordner. Das
 * Backend liefert die gewählte ZIP-Datei zurück; sie geht dann denselben Weg wie eine im Browser
 * gewählte Datei. null = im Dialog abgebrochen.
 */
export const pickZip = (start: PickStart, fetchFn: typeof fetch = fetch): Promise<File | null> =>
  pickFile(`/files/pick-zip?start=${start}`, 'sicherung.zip', 'application/zip', fetchFn);

/** Im Dialog gewählte GEDCOM-Datei (Plan 14): Der Server kennt den Pfad, die Oberfläche nur
 *  eine Einmal-Kennung – so findet der Import Fotos neben einer losen .ged. */
export interface PickedGedcom {
  token: string;
  name: string;
}

/** Nativer Öffnen-Dialog für eine GEDCOM-Datei, auch ZIP/GEDZIP (Plan 12, 14), startet im
 *  Download-Ordner. null = im Dialog abgebrochen. */
export async function pickGedcom(fetchFn: typeof fetch = fetch): Promise<PickedGedcom | null> {
  const response = await fetchFn('/api/files/pick-gedcom', { method: 'POST' });
  if (response.status === 204) return null;
  if (!response.ok) {
    throw errorFromResponse(response.status, await response.json().catch(() => null));
  }
  return (await response.json()) as PickedGedcom;
}

async function pickFile(
  path: string,
  fallback: string,
  type: string,
  fetchFn: typeof fetch,
): Promise<File | null> {
  const response = await fetchFn(`/api${path}`, { method: 'POST' });
  if (response.status === 204) return null;
  if (!response.ok) {
    throw errorFromResponse(response.status, await response.json().catch(() => null));
  }
  const name = filenameFromHeader(response.headers.get('Content-Disposition')) ?? fallback;
  return new File([await response.blob()], name, { type });
}
