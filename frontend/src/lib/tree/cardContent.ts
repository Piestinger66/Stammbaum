// Inhalt und Höhe einer Personenkarte (Plan 17): Name auf bis zu zwei Zeilen, darunter
// Geburtsname, Geburt und Tod je mit Ort, Beruf. Die Höhe wächst mit den Zeilen – so passt
// alles hinein, ohne dass jede Karte gleich hoch sein muss.
import { birthNameSuffix, formatFuzzyDate, fullName, truncate } from '../format';
import type { Person } from '../types';
import { CARD_H } from './layout';

type CardPerson = Pick<
  Person,
  | 'title'
  | 'given_names'
  | 'surname'
  | 'birth_name'
  | 'birth_date'
  | 'birth_place'
  | 'death_date'
  | 'death_place'
  | 'occupation'
>;

/** Zeichen je Namenszeile bzw. Infozeile (grob geschätzte Breite, wie bisher). */
const NAME_CHARS = 22;
const LINE_CHARS = 28;
const MAX_NAME_LINES = 2;

/** Grundlinien (px ab Oberkante): erste Namenszeile, Abstand der Namens- bzw. Infozeilen. */
export const NAME_Y = 22;
export const NAME_STEP = 18;
export const LINE_STEP = 16;
/** Rand unter der letzten Grundlinie. */
const BOTTOM = 8;

/** Name umgebrochen an Leerzeichen; höchstens zwei Zeilen, sonst endet die letzte mit „…“. */
export function nameLines(p: CardPerson): string[] {
  const words = fullName(p).split(/\s+/).filter(Boolean);
  const lines: string[] = [];
  let i = 0;
  while (i < words.length && lines.length < MAX_NAME_LINES) {
    let line = words[i++];
    while (i < words.length && `${line} ${words[i]}`.length <= NAME_CHARS) line += ` ${words[i++]}`;
    lines.push(line);
  }
  const last = lines.length - 1;
  if (i < words.length) {
    // Rest passt nicht mehr: anhängen und kürzen, damit das „…“ sichtbar ist.
    lines[last] = truncate(`${lines[last]} ${words.slice(i).join(' ')}`, NAME_CHARS);
  }
  return lines.map((l) => truncate(l, NAME_CHARS));
}

function event(sign: string, date: Person['birth_date'], place: string | null): string {
  const text = [formatFuzzyDate(date), place?.trim()].filter(Boolean).join(' ');
  return text ? `${sign} ${text}` : '';
}

/** Zeilen unter dem Namen – leere entfallen, lange werden gekürzt. */
export function infoLines(p: CardPerson): string[] {
  return [
    birthNameSuffix(p),
    event('*', p.birth_date, p.birth_place),
    event('†', p.death_date, p.death_place),
    p.occupation?.trim() ?? '',
  ]
    .filter(Boolean)
    .map((l) => truncate(l, LINE_CHARS));
}

/** y der ersten Infozeile – direkt unter der letzten Namenszeile. */
export function infoTop(nameCount: number): number {
  return NAME_Y + (nameCount - 1) * NAME_STEP + NAME_STEP;
}

/** Kartenhöhe: mindestens CARD_H (Platz fürs Foto), sonst so hoch wie die Zeilen. */
export function cardHeight(p: CardPerson): number {
  const names = nameLines(p).length;
  const infos = infoLines(p).length;
  const last = infos > 0 ? infoTop(names) + (infos - 1) * LINE_STEP : NAME_Y + (names - 1) * NAME_STEP;
  return Math.max(CARD_H, last + BOTTOM);
}

/** Höhe der höchsten Karte – danach richtet sich der Reihenabstand beim Anordnen. */
export function maxCardHeight(persons: CardPerson[]): number {
  return persons.reduce((h, p) => Math.max(h, cardHeight(p)), CARD_H);
}
