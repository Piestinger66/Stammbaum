// Datei-Abstraktion (Spielregel aus docs/design.md): Im Browser ein normaler Download.
// Im späteren pywebview-Fenster wird nur diese Datei auf native Dialoge umgestellt.
import { errorFromResponse } from './client';

export function filenameFromHeader(header: string | null): string | null {
  const match = header ? /filename="?([^";]+)"?/i.exec(header) : null;
  return match ? match[1] : null;
}

async function download(path: string, method: 'GET' | 'POST', fallbackName: string) {
  const response = await fetch(`/api${path}`, { method });
  if (!response.ok) {
    throw errorFromResponse(response.status, await response.json().catch(() => null));
  }
  const name = filenameFromHeader(response.headers.get('Content-Disposition')) ?? fallbackName;
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  link.click();
  URL.revokeObjectURL(url);
}

export const exportGedcom = () => download('/export/gedcom', 'GET', 'stammbaum.ged');
export const createBackup = () => download('/backup', 'POST', 'stammbaum-sicherung.zip');
