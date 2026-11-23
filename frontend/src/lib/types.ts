// TypeScript-Abbild der API-Schemas (backend/stammbaum/schemas.py).
import type { StyleId } from './theme/styles';
import type { CollapseState } from './tree/collapse';

export type Qualifier = 'exact' | 'about' | 'before' | 'after' | 'between';
export type Sex = 'M' | 'F' | 'X' | 'U';
export type FamilyKind = 'marriage' | 'partnership' | 'unknown';
export type ChildRelation = 'birth' | 'adopted' | 'foster';

export interface PartialDate {
  year: number;
  month?: number | null;
  day?: number | null;
}

export interface FuzzyDate {
  qualifier: Qualifier;
  date1: PartialDate;
  date2?: PartialDate | null;
}

export interface Warning {
  code: string;
  message: string;
}

export interface PersonInput {
  given_names: string;
  surname: string;
  birth_name: string | null;
  title: string | null;
  sex: Sex;
  birth_date: FuzzyDate | null;
  birth_place: string | null;
  death_date: FuzzyDate | null;
  death_place: string | null;
  /** verstorben, auch ohne bekanntes Sterbedatum (Datenschutz-Filter) */
  deceased: boolean;
  occupation: string | null;
  notes: string | null;
}

export interface Person extends PersonInput {
  id: number;
  /** Verweis auf den Ort (Plan 19); gespeichert wird über den Namen. Nur lesend. */
  birth_place_id?: number | null;
  death_place_id?: number | null;
  warnings: Warning[];
  /** Adresse des Originalfotos (mit Versionsparameter) oder null. Nur lesend. */
  photo_url: string | null;
  /** Ausschnitt fürs Vorschaubild (Pixel des Originals); null bei älteren Uploads. */
  photo_crop: Crop | null;
  /** Anzahl Belege je Angabe (Plan 18), z. B. { birth: 2 }. Nur lesend. */
  citation_counts?: Partial<Record<PersonFact, number>>;
  /** Anzahl offener Rechercheaufgaben (Plan 20). Nur lesend. */
  open_tasks?: number;
}

/** Quadratischer Bildausschnitt in Pixeln des Originalfotos. */
export interface Crop {
  left: number;
  top: number;
  size: number;
}

export interface ChildLink {
  child_id: number;
  relation: ChildRelation;
}

export interface FamilyInput {
  partner1_id: number | null;
  partner2_id: number | null;
  kind: FamilyKind;
  marriage_date: FuzzyDate | null;
  marriage_place: string | null;
  end_date: FuzzyDate | null;
  children: ChildLink[];
}

export interface Family extends FamilyInput {
  id: number;
  /** Verweis auf den Ort (Plan 19). Nur lesend. */
  marriage_place_id?: number | null;
  warnings: Warning[];
  /** Anzahl Belege je Angabe (Plan 18). Nur lesend. */
  citation_counts?: Partial<Record<FamilyFact, number>>;
}

// --- Quellen und Belege (Plan 18) – wie backend/stammbaum/schemas.py ---
export type PersonFact = 'general' | 'name' | 'birth' | 'death' | 'occupation';
export type FamilyFact = 'general' | 'marriage' | 'end';
export type Fact = PersonFact | FamilyFact;

export interface SourceInput {
  title: string;
  author: string | null;
  repository: string | null;
  call_number: string | null;
  url: string | null;
  note: string | null;
}

export interface Source extends SourceInput {
  id: number;
  /** Anzahl Belege, die diese Quelle verwenden. */
  uses: number;
}

export interface CitationInput {
  source_id: number;
  person_id?: number | null;
  family_id?: number | null;
  fact: Fact;
  page: string | null;
  note: string | null;
}

export interface CitationImage {
  id: number;
  url: string;
  thumb_url: string;
}

export interface Citation extends CitationInput {
  id: number;
  source_title: string;
  images: CitationImage[];
}

export interface SourceUse {
  citation_id: number;
  person_id: number | null;
  family_id: number | null;
  fact: Fact;
  page: string | null;
  owner_name: string;
}

/** Ort im Ortsverzeichnis (Plan 19). */
export interface PlaceInput {
  name: string;
  /** Kirchengemeinde */
  parish: string | null;
  /** Breite −90 … 90 und Länge −180 … 180 – nur gemeinsam */
  latitude: number | null;
  longitude: number | null;
  note: string | null;
}

export interface Place extends PlaceInput {
  id: number;
  /** Anzahl Verwendungen (Geburt, Tod, Heirat) */
  uses: number;
}

export type PlaceFact = 'birth' | 'death' | 'marriage';

export interface PlaceUse {
  person_id: number | null;
  family_id: number | null;
  fact: PlaceFact;
  owner_name: string;
}

export interface Tree {
  persons: Person[];
  families: Family[];
}

// --- Ansichten (Plan 5) – wie backend/stammbaum/schemas.py ----------------------------

export interface View {
  id: number;
  name: string;
  style: StyleId;
  /** Eingeklappte Zweige dieser Ansicht. */
  collapse: CollapseState;
  /** Hintergrundbild (Plan 6, Schritt 5) – Adresse mit Versionsparameter oder null. */
  background_url: string | null;
  /** Deckkraft des Hintergrundbilds, 0 < x ≤ 1. */
  background_opacity: number;
}

export interface ViewPosition {
  person_id: number;
  x: number;
  y: number;
  generation: number;
}

/** Gespeicherte Position mit Kartenfarbe dieser Ansicht (Plan 6, Schritt 3b). */
export interface ViewPositionOut extends ViewPosition {
  color: string | null;
}

/** Freier Text auf der Zeichenfläche einer Ansicht (Plan 6, Schritt 3). */
export interface TextInput {
  x: number;
  y: number;
  text: string;
  size: 'small' | 'medium' | 'large';
  bold: boolean;
  italic: boolean;
  /** null = Schriftfarbe der Darstellung */
  color: string | null;
  /** Rahmen mit Hintergrund */
  framed: boolean;
  /** Waagerechte Ausrichtung der Zeilen */
  align: 'left' | 'center' | 'right';
}

export interface ViewText extends TextInput {
  id: number;
}

export interface ViewDetail extends View {
  positions: ViewPositionOut[];
  texts: ViewText[];
}

/** Rechercheaufgabe (Plan 20): an einer Person oder allgemein (person_id null). */
export type Priority = 'high' | 'normal' | 'low';

export interface ResearchTaskInput {
  person_id: number | null;
  title: string;
  done: boolean;
  /** „wo suchen“ */
  location: string | null;
  priority: Priority;
  note: string | null;
}

export interface ResearchTask extends ResearchTaskInput {
  id: number;
  /** ISO-Datum, setzt das Programm beim Abhaken. Nur lesend. */
  done_at: string | null;
  created_at: string;
  person_name: string | null;
}
