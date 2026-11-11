// Fokus-Hervorhebung (Plan 6, Schritt 1): Wer gehört zur ausgewählten Person? Partner, Eltern und
// Kinder bleiben kräftig, alles andere wird blass. Linien werden nach Richtung eingestuft:
// `down` = eigene Familie (Partner → Knotenpunkt → Kinder), `up` = Eltern → Person.
import type { Tree } from '../types';

export type EdgeFocus = 'down' | 'up' | null;

export interface Focus {
  persons: Set<number>;
  /** Knotenpunkte, die kräftig bleiben (eigene und Herkunftsfamilien). */
  families: Set<number>;
  /** Einstufung einer Linie anhand ihres Schlüssels (`<familie>-p<id>` / `<familie>-c<id>`). */
  edge: (key: string) => EdgeFocus;
}

export function focusOf(tree: Tree, personId: number): Focus {
  const persons = new Set([personId]);
  const families = new Set<number>();
  const edges = new Map<string, EdgeFocus>();
  const partnersOf = (f: Tree['families'][number]) =>
    [f.partner1_id, f.partner2_id].filter((id): id is number => id !== null);

  for (const f of tree.families) {
    const partners = partnersOf(f);
    if (partners.includes(personId)) {
      // Eigene Familie: Partner und alle Kinder
      families.add(f.id);
      for (const id of partners) {
        persons.add(id);
        edges.set(`${f.id}-p${id}`, 'down');
      }
      for (const { child_id } of f.children) {
        persons.add(child_id);
        edges.set(`${f.id}-c${child_id}`, 'down');
      }
    }
    if (f.children.some((c) => c.child_id === personId)) {
      // Herkunftsfamilie: Eltern und die Linie zur Person (nicht zu den Geschwistern)
      families.add(f.id);
      for (const id of partners) {
        persons.add(id);
        edges.set(`${f.id}-p${id}`, 'up');
      }
      edges.set(`${f.id}-c${personId}`, 'up');
    }
  }
  return { persons, families, edge: (key) => edges.get(key) ?? null };
}
