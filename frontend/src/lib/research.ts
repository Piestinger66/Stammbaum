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
