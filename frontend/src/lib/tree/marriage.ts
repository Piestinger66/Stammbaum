// Ehe-Symbol am Familien-Knotenpunkt: verschlungene Ringe (⚭) für eine bestehende Ehe,
// getrennte Ringe (⚮) für eine beendete. Der Tod eines Partners beendet die Ehe hier nicht –
// sonst hätten fast alle Vorfahren-Ehen keine Ringe.
import type { Family } from '../types';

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
