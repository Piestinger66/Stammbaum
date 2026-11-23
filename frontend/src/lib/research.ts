// Reine Hilfen für Rechercheaufgaben (Plan 20) – ohne Svelte, gut testbar.
import type { Priority, ResearchTask, ResearchTaskInput } from './types';

export const PRIORITIES: Priority[] = ['high', 'normal', 'low'];
const RANK: Record<Priority, number> = { high: 0, normal: 1, low: 2 };

/** Wie das Backend: offen vor erledigt, dann Priorität hoch → niedrig, dann Anlegen. */
export function sortTasks(tasks: ResearchTask[]): ResearchTask[] {
  return [...tasks].sort(
    (a, b) =>
      Number(a.done) - Number(b.done) ||
      (RANK[a.priority] ?? 1) - (RANK[b.priority] ?? 1) ||
      a.created_at.localeCompare(b.created_at) ||
      a.id - b.id,
  );
}

export const openCount = (tasks: ResearchTask[]): number => tasks.filter((t) => !t.done).length;

export function taskInput(task: ResearchTask): ResearchTaskInput {
  const { person_id, title, done, location, priority, note } = task;
  return { person_id, title, done, location, priority, note };
}

/** Leere Texte → null, Titel ohne Rand – wie beim Speichern im Backend. */
export function cleanInput(input: ResearchTaskInput): ResearchTaskInput {
  const text = (v: string | null) => (v && v.trim() ? v.trim() : null);
  return {
    ...input,
    title: input.title.trim(),
    location: text(input.location),
    note: input.note?.trim() ? input.note : null,
  };
}

/** „2026-11-23“ → „23.11.2026“ (ungültig → unverändert). */
export function formatDay(iso: string | null): string {
  const m = iso && /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
  return m ? `${m[3]}.${m[2]}.${m[1]}` : (iso ?? '');
}

const fold = (s: string) => s.toLocaleLowerCase('de').normalize('NFKD').replace(/\p{M}/gu, '');

export interface TaskFilter {
  query: string;
  onlyOpen: boolean;
  /** null = alle Prioritäten */
  priority: Priority | null;
}

/** Aufgaben, die zum Filter passen: alle Suchwörter in Titel, „wo suchen“, Notiz oder Name. */
export function filterTasks(tasks: ResearchTask[], filter: TaskFilter): ResearchTask[] {
  const words = fold(filter.query).split(/\s+/).filter(Boolean);
  return tasks.filter((t) => {
    if (filter.onlyOpen && t.done) return false;
    if (filter.priority && t.priority !== filter.priority) return false;
    const text = fold([t.title, t.location, t.note, t.person_name].filter(Boolean).join(' '));
    return words.every((w) => text.includes(w));
  });
}

export interface TaskGroups {
  general: ResearchTask[];
  persons: { personId: number; name: string; tasks: ResearchTask[] }[];
}

/** Allgemeine Aufgaben und je Person (nach Namen sortiert), innerhalb wie sortTasks. */
export function groupTasks(tasks: ResearchTask[]): TaskGroups {
  const sorted = sortTasks(tasks);
  const byPerson = new Map<number, TaskGroups['persons'][number]>();
  const general: ResearchTask[] = [];
  for (const t of sorted) {
    if (t.person_id === null) {
      general.push(t);
      continue;
    }
    let group = byPerson.get(t.person_id);
    if (!group) {
      group = { personId: t.person_id, name: t.person_name ?? '', tasks: [] };
      byPerson.set(t.person_id, group);
    }
    group.tasks.push(t);
  }
  const persons = [...byPerson.values()].sort(
    (a, b) => a.name.localeCompare(b.name, 'de') || a.personId - b.personId,
  );
  return { general, persons };
}

/** Bearbeitungsstand im Eingabekasten; id null = neue Aufgabe. `original` erkennt Änderungen. */
export interface TaskDraft {
  id: number | null;
  input: ResearchTaskInput;
  original: string;
}

const draftOf = (id: number | null, input: ResearchTaskInput): TaskDraft => ({
  id,
  input,
  original: JSON.stringify(input),
});

/** Leere neue Aufgabe – an einer Person oder allgemein (null). */
export const newDraft = (personId: number | null): TaskDraft =>
  draftOf(null, {
    person_id: personId,
    title: '',
    done: false,
    location: '',
    priority: 'normal',
    note: '',
  });

/** Vorhandene Aufgabe bearbeiten – Texte als '' für die Eingabefelder. */
export const editDraft = (task: ResearchTask): TaskDraft =>
  draftOf(task.id, { ...taskInput(task), location: task.location ?? '', note: task.note ?? '' });

/** Neue Aufgabe zählt ab dem ersten Zeichen im Titel als ungespeichert, vorhandene bei jeder
 *  Änderung. */
export function draftDirty(d: TaskDraft | null): boolean {
  if (!d) return false;
  return d.id === null ? d.input.title.trim() !== '' : JSON.stringify(d.input) !== d.original;
}
