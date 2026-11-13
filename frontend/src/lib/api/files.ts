// Datei-Abstraktion (Spielregel aus docs/design.md): Im Browser ein normaler Download,
// im pywebview-Fenster ein nativer „Speichern unter“-Dialog (POST /api/files/save).
// Auch im Fenster läuft alles über die HTTP-API – das Backend öffnet den Dialog.
import { L } from '../labels.de';
import { errorFromResponse, request } from './client';
import { imageFileName, type ImageFormat } from '../export/image';

export type FileKind = 'gedcom' | 'backup';

/** Nur für GEDCOM: Lebende anonymisieren (Plan 9). Fehlt die Angabe, anonymisiert das Backend. */
export interface SaveOptions {
  anonymizeLiving: boolean;
}

export const gedcomQuery = (options: SaveOptions | undefined): string =>
  options ? `?anonymize_living=${options.anonymizeLiving}` : '';

export function filenameFromHeader(header: string | null): string | null {
  const match = header ? /filename="?([^";]+)"?/i.exec(header) : null;
  return match ? match[1] : null;
}

const DOWNLOADS: Record<FileKind, { path: string; method: 'GET' | 'POST'; fallback: string }> = {
  gedcom: { path: '/export/gedcom', method: 'GET', fallback: 'stammbaum.ged' },
  backup: { path: '/backup', method: 'POST', fallback: 'stammbaum-sicherung.zip' },
};

async function download(kind: FileKind, options?: SaveOptions) {
  const { path, method, fallback } = DOWNLOADS[kind];
  const response = await fetch(`/api${path}${gedcomQuery(options)}`, { method });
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
let capabilities: Promise<boolean> | undefined;

const browserDeps: FileDeps = {
  nativeSaveDialog: () =>
    (capabilities ??= request<{ native_save_dialog: boolean }>('GET', '/capabilities').then(
      (c) => c.native_save_dialog,
    )),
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
  const response = await fetch(`/api/files/save-image?${query}`, { method: 'POST', body: blob });
  if (!response.ok) {
    throw errorFromResponse(response.status, await response.json().catch(() => null));
  }
  const { saved } = (await response.json()) as { saved: string | null };
  return saved === null ? null : L.savedAs(saved);
}
