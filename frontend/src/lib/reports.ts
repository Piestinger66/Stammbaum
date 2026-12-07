// PDF-Berichte (Plan 22): Standardwerte, Prüfung und Anfrageparameter des Berichte-Panels.
// Den Inhalt baut allein das Backend (services/reports) – hier nur die Auswahl.
import { L } from './labels.de';

export type ReportKind = 'person' | 'ancestors' | 'descendants';

export interface ReportOptions {
  kind: ReportKind;
  personId: number | null;
  /** Eingabefeld: leer = alle Generationen, sonst 1–99 (nur Ahnen-/Nachkommenliste). */
  generations: string;
  photos: boolean;
  sources: boolean;
  notes: boolean;
  anonymizeLiving: boolean;
}

export const MAX_GENERATIONS = 99;

/** Nutzerwahl 2026-12-07: Inhalte an, Anonymisieren aus, alle Generationen. */
export const defaultOptions = (personId: number | null = null): ReportOptions => ({
  kind: 'person',
  personId,
  generations: '',
  photos: true,
  sources: true,
  notes: true,
  anonymizeLiving: false,
});

export const isList = (kind: ReportKind): boolean => kind !== 'person';

/** Fehlertext oder null (gültig). Nur ganze Zahlen 1–99; leer = alle. */
export function validGenerations(value: string): string | null {
  const trimmed = value.trim();
  if (trimmed === '') return null;
  if (!/^\d{1,2}$/.test(trimmed) || Number(trimmed) < 1) return L.reportGenerationsInvalid;
  return null;
}

function fields(options: ReportOptions): Record<string, number | boolean> {
  if (options.personId === null) throw new Error(L.reportChoosePerson);
  const result: Record<string, number | boolean> = {
    person_id: options.personId,
    photos: options.photos,
    sources: options.sources,
    notes: options.notes,
    anonymize_living: options.anonymizeLiving,
  };
  const generations = options.generations.trim();
  if (isList(options.kind) && generations !== '') result.generations = Number(generations);
  return result;
}

/** Abfrage für den Download (GET /api/reports/{kind}). */
export const reportQuery = (options: ReportOptions): string =>
  new URLSearchParams(
    Object.entries(fields(options)).map(([key, value]) => [key, String(value)]),
  ).toString();

/** Body für das Speichern im Programmfenster (POST /api/reports/{kind}/save). */
export const reportBody = (options: ReportOptions): Record<string, number | boolean> =>
  fields(options);

/** Meldung nach dem Speichern; null nach Abbruch im Dialog. */
export const reportMessage = (saved: string | null, pages: number): string | null =>
  saved === null ? null : L.reportSaved(saved, pages);
