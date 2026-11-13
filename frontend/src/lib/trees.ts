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
export type TreeAction = 'new' | 'backup' | 'rename' | 'delete';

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
