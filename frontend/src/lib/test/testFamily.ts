// Lädt seed/testfamilie.json als Tree – wie es GET /api/tree liefern würde.
// IDs entsprechen der Reihenfolge in der Datei: p01 → 1, p02 → 2, …
import rawSeed from '../../../../seed/testfamilie.json';
import type { Family, FuzzyDate, Person, Tree } from '../types';

type SeedDate = {
  qualifier?: FuzzyDate['qualifier'];
  date1: FuzzyDate['date1'];
  date2?: FuzzyDate['date1'];
};
type SeedPerson = Partial<Omit<Person, 'id' | 'warnings' | 'birth_date' | 'death_date'>> & {
  key: string;
  birth_date?: SeedDate;
  death_date?: SeedDate;
};
type SeedFamily = {
  partner1?: string;
  partner2?: string;
  kind?: Family['kind'];
  marriage_date?: SeedDate;
  marriage_place?: string;
  end_date?: SeedDate;
  children?: { person: string; relation?: Family['children'][number]['relation'] }[];
};

const seed = rawSeed as unknown as { persons: SeedPerson[]; families: SeedFamily[] };

const toDate = (d?: SeedDate): FuzzyDate | null =>
  d ? { qualifier: d.qualifier ?? 'exact', date1: d.date1, date2: d.date2 ?? null } : null;

export function personId(key: string): number {
  return seed.persons.findIndex((p) => p.key === key) + 1;
}

export function loadTestFamily(): Tree {
  const persons: Person[] = seed.persons.map(({ key, birth_date, death_date, ...rest }) => ({
    given_names: '',
    surname: '',
    birth_name: null,
    title: null,
    sex: 'U',
    birth_place: null,
    death_place: null,
    deceased: false,
    occupation: null,
    notes: null,
    ...rest,
    birth_date: toDate(birth_date),
    death_date: toDate(death_date),
    id: personId(key),
    warnings: [],
    photo_url: null,
    photo_crop: null,
  }));
  const families: Family[] = seed.families.map((f, index) => ({
    id: index + 1,
    partner1_id: f.partner1 ? personId(f.partner1) : null,
    partner2_id: f.partner2 ? personId(f.partner2) : null,
    kind: f.kind ?? 'unknown',
    marriage_date: toDate(f.marriage_date),
    marriage_place: f.marriage_place ?? null,
    end_date: toDate(f.end_date),
    children: (f.children ?? []).map((c) => ({
      child_id: personId(c.person),
      relation: c.relation ?? 'birth',
    })),
    warnings: [],
  }));
  return { persons, families };
}
