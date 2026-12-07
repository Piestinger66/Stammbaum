// PDF-Berichte (Plan 22): im Browser ein Download, im Programmfenster der native
// „Speichern unter“-Dialog (POST /api/reports/{kind}/save) – wie beim GEDCOM-Export.
import { L } from '../labels.de';
import { reportBody, reportMessage, reportQuery, type ReportOptions } from '../reports';
import { APP_HEADERS, errorFromResponse, request } from './client';
import { filenameFromHeader, nativeSaveDialog } from './files';

const PAGES_HEADER = 'X-Stammbaum-Seiten';

export interface ReportDeps {
  nativeSaveDialog(): Promise<boolean>;
  nativeSave(options: ReportOptions): Promise<{ saved: string | null; pages: number }>;
  download(options: ReportOptions): Promise<{ name: string; pages: number }>;
}

async function download(options: ReportOptions): Promise<{ name: string; pages: number }> {
  const response = await fetch(`/api/reports/${options.kind}?${reportQuery(options)}`, {
    headers: APP_HEADERS,
  });
  if (!response.ok) {
    throw errorFromResponse(response.status, await response.json().catch(() => null));
  }
  const name = filenameFromHeader(response.headers.get('Content-Disposition')) ?? 'Bericht.pdf';
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  link.click();
  URL.revokeObjectURL(url);
  return { name, pages: Number(response.headers.get(PAGES_HEADER) ?? 0) };
}

const browserDeps: ReportDeps = {
  nativeSaveDialog,
  nativeSave: (options) =>
    request('POST', `/reports/${options.kind}/save`, reportBody(options)),
  download,
};

/** Erstellt den Bericht. Liefert die Meldung für den Nutzer oder null (Dialog abgebrochen). */
export async function createReport(
  options: ReportOptions,
  deps: ReportDeps = browserDeps,
): Promise<string | null> {
  if (!(await deps.nativeSaveDialog())) {
    const { name, pages } = await deps.download(options);
    return L.reportDownloaded(name, pages);
  }
  const { saved, pages } = await deps.nativeSave(options);
  return reportMessage(saved, pages);
}

/** Gilt die Hauptperson als lebend? (Hinweis im Panel, wenn anonymisiert wird.) */
export const reportSummary = (personId: number): Promise<{ living_main: boolean }> =>
  request('GET', `/reports/summary?person_id=${personId}`);
