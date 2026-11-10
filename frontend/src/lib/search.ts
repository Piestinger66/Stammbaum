// Namenssuche – läuft komplett im Browser (bei ~200 Personen ohne spürbare Wartezeit).
import type { Person } from './types';

export const MAX_RESULTS = 10;

/**
 * Für den Vergleich vereinheitlichen: Kleinschreibung, Akzente und Umlaute auf den
 * Grundbuchstaben (ä → a, é → e), ß → ss. "Mueller" findet "Müller" bewusst nicht –
 * sonst gäbe es zu viele Fehltreffer (z. B. "Bauer" ↔ "Baür").
 */
export function normalize(text: string): string {
  return text
    .toLowerCase()
    .replace(/ß/g, 'ss')
    .normalize('NFD')
    .replace(/\p{M}/gu, '');
}

const nameFields = (p: Person) => [p.given_names, p.surname, p.birth_name ?? '', p.title ?? ''];

/**
 * Personen, bei denen jedes Suchwort in einem Namensfeld vorkommt.
 * Rangfolge: Treffer am Wortanfang vor Treffern mitten im Wort, dann alphabetisch.
 */
export function searchPersons(persons: Person[], query: string): Person[] {
  const terms = normalize(query).split(/\s+/).filter(Boolean);
  if (terms.length === 0) return [];

  const scored: { person: Person; score: number; sortKey: string }[] = [];
  for (const person of persons) {
    const words = nameFields(person).flatMap((field) => normalize(field).split(/[\s-]+/));
    let score = 0;
    let matchesAll = true;
    for (const term of terms) {
      if (words.some((w) => w.startsWith(term))) continue;
      if (words.some((w) => w.includes(term))) {
        score += 1; // Treffer mitten im Wort: weiter hinten einsortieren
        continue;
      }
      matchesAll = false;
      break;
    }
    if (matchesAll) {
      const sortKey = `${normalize(person.surname)} ${normalize(person.given_names)}`;
      scored.push({ person, score, sortKey });
    }
  }
  scored.sort(
    (a, b) => a.score - b.score || a.sortKey.localeCompare(b.sortKey, 'de') || a.person.id - b.person.id,
  );
  return scored.slice(0, MAX_RESULTS).map((s) => s.person);
}
