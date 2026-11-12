// Anzeige von Datum und Namen sowie Auswertung der Datumseingabe.
import { L } from './labels.de';
import type { FuzzyDate, PartialDate, Person } from './types';

const pad = (n: number) => String(n).padStart(2, '0');

export function formatPartialDate(date: PartialDate): string {
  if (date.day && date.month) return `${pad(date.day)}.${pad(date.month)}.${date.year}`;
  if (date.month) return `${pad(date.month)}.${date.year}`;
  return String(date.year);
}

export function formatFuzzyDate(date: FuzzyDate | null | undefined): string {
  if (!date) return '';
  const first = formatPartialDate(date.date1);
  switch (date.qualifier) {
    case 'about':
      return `um ${first}`;
    case 'before':
      return `vor ${first}`;
    case 'after':
      return `nach ${first}`;
    case 'between':
      return `zwischen ${first} und ${date.date2 ? formatPartialDate(date.date2) : '?'}`;
    default:
      return first;
  }
}

export function fullName(p: Pick<Person, 'title' | 'given_names' | 'surname'>): string {
  return [p.title, p.given_names, p.surname].filter(Boolean).join(' ') || L.unnamed;
}

/** Initialen für den Foto-Platzhalter: erster Vorname + Nachname, z. B. „AS“; leer → „?“. */
export function initials(p: Pick<Person, 'given_names' | 'surname'>): string {
  const first = (s: string) => Array.from(s.trim())[0]?.toUpperCase() ?? '';
  return first(p.given_names) + first(p.surname) || '?';
}

export function birthNameSuffix(p: Pick<Person, 'birth_name'>): string {
  return p.birth_name ? `geb. ${p.birth_name}` : '';
}

export function lifeSpan(p: Pick<Person, 'birth_date' | 'death_date'>): string {
  const parts: string[] = [];
  if (p.birth_date) parts.push(`* ${formatFuzzyDate(p.birth_date)}`);
  if (p.death_date) parts.push(`† ${formatFuzzyDate(p.death_date)}`);
  return parts.join('  ');
}

/**
 * Wertet eine Datumseingabe aus: "TT.MM.JJJJ", "MM.JJJJ" oder "JJJJ".
 * Leere Eingabe → null. Ob es einen Tag wirklich gibt (29.02.), prüft das Backend.
 */
export function parsePartialDate(text: string): PartialDate | null {
  const value = text.trim();
  if (value === '') return null;
  const full = /^(\d{1,2})\.(\d{1,2})\.(\d{1,4})$/.exec(value);
  const monthYear = /^(\d{1,2})\.(\d{1,4})$/.exec(value);
  const yearOnly = /^(\d{1,4})$/.exec(value);
  let result: PartialDate | null = null;
  if (full) result = { year: +full[3], month: +full[2], day: +full[1] };
  else if (monthYear) result = { year: +monthYear[2], month: +monthYear[1], day: null };
  else if (yearOnly) result = { year: +yearOnly[1], month: null, day: null };
  const valid =
    result !== null &&
    result.year >= 1 &&
    (result.month == null || (result.month >= 1 && result.month <= 12)) &&
    (result.day == null || (result.day >= 1 && result.day <= 31));
  if (!valid) throw new Error(L.invalidDate(value));
  return result;
}

export function truncate(text: string, max: number): string {
  return text.length <= max ? text : `${text.slice(0, max - 1)}…`;
}

/** Namen untereinander für eine Rückfrage; ab `max` Einträgen gekürzt. */
export function nameList(names: string[], max = 15): string {
  const shown = names.slice(0, max);
  const rest = names.length - shown.length;
  return [...shown, ...(rest > 0 ? [`… und ${rest} weitere`] : [])].join('\n');
}

/** Seitenverhältnis wie „2,8 : 1“ (quer) oder „1 : 1,5“ (hoch) – für die Bildsuche. */
export function aspectRatio(width: number, height: number): string {
  const num = (v: number) => v.toLocaleString('de-DE', { maximumFractionDigits: 1 });
  return width >= height ? `${num(width / height)} : 1` : `1 : ${num(height / width)}`;
}
