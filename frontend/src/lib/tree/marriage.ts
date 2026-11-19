// Ehe-Symbol am Familien-Knotenpunkt: verschlungene Ringe (⚭) für eine bestehende Ehe,
// getrennte Ringe (⚮) für eine beendete. Der Tod eines Partners beendet die Ehe hier nicht –
// sonst hätten fast alle Vorfahren-Ehen keine Ringe.
import { formatFuzzyDate } from '../format';
import { L } from '../labels.de';
import type { Family, FuzzyDate } from '../types';

export type FamilyMark = 'married' | 'ended' | 'plain';

export function familyMark(family: Pick<Family, 'kind' | 'end_date'>): FamilyMark {
  if (family.kind !== 'marriage') return 'plain';
  return family.end_date ? 'ended' : 'married';
}

/** Mittelpunkte der beiden Ringe relativ zum Knotenpunkt (px). */
export const RING_R = 6;
export const RING_OFFSET: Record<Exclude<FamilyMark, 'plain'>, number> = {
  married: 4.5, // überlappend
  ended: 7.5, // knapp getrennt
};

// Hochzeitsdatum am Knotenpunkt: klein unter den Ringen, ausführlich im Tooltip.
type Dated = Pick<Family, 'kind' | 'marriage_date' | 'marriage_place' | 'end_date'>;

/** Schriftgröße der Beschriftung (px) und grob geschätzte Zeichenbreite dafür. */
export const MARRIAGE_FONT = 11;
const CHAR_W = 6.2;
/** Mindestabstand zwischen zwei Beschriftungen nebeneinander (px). */
const LABEL_GAP = 10;

/** Ungefähre Breite einer Beschriftung in px. */
export function labelWidth(text: string): number {
  return Array.from(text).length * CHAR_W;
}

/**
 * Text unter dem Knotenpunkt: „⚭ 12.05.1950“ – reicht der Platz `room` (px Breite) nicht,
 * nur das Jahr („⚭ 1950“). Ohne Datum: null. Das Ringsymbol nur bei einer Ehe.
 */
export function marriageLabel(family: Dated, room = Infinity): string | null {
  const date = family.marriage_date;
  if (!date) return null;
  const prefix = family.kind === 'marriage' ? '⚭ ' : '';
  const full = prefix + formatFuzzyDate(date);
  if (labelWidth(full) + LABEL_GAP <= room) return full;
  const yearOnly: FuzzyDate = {
    ...date,
    date1: { year: date.date1.year },
    date2: date.date2 ? { year: date.date2.year } : null,
  };
  return prefix + formatFuzzyDate(yearOnly);
}

/** Tooltip am Knotenpunkt: Heirat (Datum, Ort), ggf. Ende, dann der Klick-Hinweis. */
export function marriageTooltip(family: Dated): string {
  const lines: string[] = [];
  const date = formatFuzzyDate(family.marriage_date);
  const place = family.marriage_place?.trim();
  if (date || place) {
    const head = family.kind === 'marriage' ? L.marriage : L.family;
    lines.push([head, date, place && `in ${place}`].filter(Boolean).join(' '));
  }
  if (family.end_date) lines.push(`${L.endShort} ${formatFuzzyDate(family.end_date)}`);
  lines.push(L.familyLabel);
  return lines.join('\n');
}

/**
 * Platz für jede Beschriftung: Abstand zum nächsten Knotenpunkt auf derselben Höhe. Beide
 * Beschriftungen sind mittig – jede darf bis zur halben Strecke reichen, also insgesamt so
 * breit sein wie der Abstand.
 */
export function labelRooms(junctions: { id: number; x: number; y: number }[]): Map<number, number> {
  const rooms = new Map<number, number>();
  for (const j of junctions) {
    let nearest = Infinity;
    for (const o of junctions) {
      if (o.id === j.id || Math.abs(o.y - j.y) > 20) continue;
      nearest = Math.min(nearest, Math.abs(o.x - j.x));
    }
    rooms.set(j.id, nearest);
  }
  return rooms;
}
