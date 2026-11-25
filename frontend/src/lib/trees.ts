// Mehrere Stammbäume (Plan 10) – reine Logik, ohne Oberfläche testbar.
import { L } from './labels.de';

/** Ein Stammbaum, wie ihn GET /api/trees liefert. */
export interface TreeInfo {
  id: string;
  name: string;
  /** gerade geöffnet */
  current: boolean;
}

/** Menüpunkte unter dem Baumnamen; jeder öffnet das Panel in seinem Modus. */
export type TreeAction = 'new' | 'backup' | 'gedcom' | 'rename' | 'delete';

/** Nur ein Baum mit diesem Namen wird von „Testfamilie laden“ ersetzt (wie trees.py). */
export const TEST_TREE_NAME = 'Testfamilie';

/** Gleiche Grenze wie im Backend (trees.MAX_NAME_LENGTH). */
export const MAX_TREE_NAME = 60;

/**
 * Prüft einen Namen vor dem Senden – damit die Meldung sofort am Feld steht. Maßgeblich bleibt
 * das Backend. ownId: beim Umbenennen der eigene Baum (sein Name zählt nicht als vergeben).
 * Liefert die Fehlermeldung oder null.
 */
export function checkTreeName(name: string, trees: TreeInfo[], ownId?: string): string | null {
  const cleaned = name.trim();
  if (!cleaned) return L.treeNameEmpty;
  if (cleaned.length > MAX_TREE_NAME) return L.treeNameTooLong;
  // toLocaleLowerCase('de') entspricht für deutsche Namen dem casefold() im Backend.
  const key = cleaned.toLocaleLowerCase('de');
  const taken = trees.some((t) => t.id !== ownId && t.name.toLocaleLowerCase('de') === key);
  return taken ? L.treeNameTaken(cleaned) : null;
}

export const currentTree = (trees: TreeInfo[]): TreeInfo | undefined =>
  trees.find((t) => t.current);

/** Browser-Tab und (über das Backend) Fenstertitel: Baumname zuerst. */
export const pageTitle = (name: string | undefined): string =>
  name ? `${name} – ${L.appTitle}` : L.appTitle;

/** Rückfrage vor „Testfamilie laden“: neu anlegen oder vorhandene „Testfamilie“ ersetzen.
 *  Schreibweise egal – wie im Backend (casefold). */
export function testfamilyQuestion(trees: TreeInfo[]): string {
  const key = TEST_TREE_NAME.toLocaleLowerCase('de');
  const exists = trees.some((t) => t.name.toLocaleLowerCase('de') === key);
  return exists ? L.testfamilyReplace : L.testfamilyNew;
}

/** Importbericht von POST /api/trees/from-gedcom (Plan 12, wie schemas.GedcomReportOut). */
export interface GedcomReport {
  persons: number;
  families: number;
  encoding: string;
  source: string | null;
  /** Art → Anzahl Zeilen, die in die Anmerkungen gingen */
  in_notes: Record<string, number>;
  dates: string[];
  not_imported: string[];
  problems: string[];
  /** übernommene Fotos (Plan 14) */
  photos: number;
  /** übernommene Quellen, Belege und Scans (Plan 18) – ältere Backends liefern sie nicht */
  sources?: number;
  citations?: number;
  scans?: number;
  /** übernommene Rechercheaufgaben (Plan 20) */
  tasks?: number;
}

/** Vorschlag für den Baumnamen: Dateiname ohne Endung, gekürzt auf die erlaubte Länge. */
export function nameFromFile(fileName: string): string {
  const base = fileName.trim().replace(/\.(ged|gedcom|gdz|zip)$/i, '');
  return base.trim().slice(0, MAX_TREE_NAME).trim();
}

export interface ReportSection {
  title: string;
  items: string[];
}

/** Bericht für die Anzeige: Überschrift, Herkunft, nicht-leere Abschnitte. */
export function reportSummary(report: GedcomReport): {
  headline: string;
  origin: string;
  sections: ReportSection[];
} {
  const notes = Object.entries(report.in_notes)
    .sort(([a, n], [b, m]) => m - n || a.localeCompare(b, 'de'))
    .map(([label, count]) => `${label}: ${count}`);
  const sections: ReportSection[] = [
    { title: L.gedcomInNotes, items: notes },
    { title: L.gedcomDates, items: report.dates },
    { title: L.gedcomNotImported, items: report.not_imported },
    { title: L.gedcomProblems, items: report.problems },
  ];
  const sources = report.sources ?? 0;
  const citations = report.citations ?? 0;
  return {
    headline:
      L.gedcomImported(report.persons, report.families, report.photos) +
      (sources > 0 || citations > 0
        ? ' ' + L.gedcomImportedSources(sources, citations, report.scans ?? 0)
        : '') +
      ((report.tasks ?? 0) > 0 ? ' ' + L.gedcomImportedTasks(report.tasks ?? 0) : ''),
    origin: L.gedcomOrigin(report.source, report.encoding),
    sections: sections.filter((s) => s.items.length > 0),
  };
}
