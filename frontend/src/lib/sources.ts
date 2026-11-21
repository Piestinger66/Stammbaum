// Reine Hilfen für Quellen und Belege (Plan 18) – ohne Svelte, gut testbar.
import type { Source } from './types';

const fold = (s: string) => s.toLocaleLowerCase('de').normalize('NFKD').replace(/\p{M}/gu, '');

/** Quellen, deren Titel, Autor, Archiv oder Signatur alle Suchwörter enthält. */
export function filterSources(sources: Source[], query: string, max = 8): Source[] {
  const words = fold(query).split(/\s+/).filter(Boolean);
  const hits = sources.filter((s) => {
    const text = fold([s.title, s.author, s.repository, s.call_number].filter(Boolean).join(' '));
    return words.every((w) => text.includes(w));
  });
  return hits.slice(0, max);
}

/** Nur Webadressen werden anklickbar (Backend prüft dasselbe beim Speichern). */
export function safeLink(url: string | null | undefined): string | null {
  return url && /^https?:\/\//i.test(url) ? url : null;
}

/** Text am Quellen-Symbol: „📎 2“ bzw. „📎“ ohne Belege. */
export function citationBadge(count: number): string {
  return count > 0 ? `📎 ${count}` : '📎';
}
