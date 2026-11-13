// Hilfsfunktionen und Schnellaktionen. Alles läuft über die übergebene Api –
// dadurch ohne Backend testbar.
import type { Api } from './api/client';
import { fullName } from './format';
import { L } from './labels.de';
import type { Family, FamilyInput, Person, PersonInput, Sex, Tree } from './types';

export function blankPerson(overrides: Partial<PersonInput> = {}): PersonInput {
  return {
    given_names: '',
    surname: '',
    birth_name: null,
    title: null,
    sex: 'U',
    birth_date: null,
    birth_place: null,
    death_date: null,
    death_place: null,
    deceased: false,
    occupation: null,
    notes: null,
    ...overrides,
  };
}

export function emptyFamily(overrides: Partial<FamilyInput> = {}): FamilyInput {
  return {
    partner1_id: null,
    partner2_id: null,
    kind: 'unknown',
    marriage_date: null,
    marriage_place: null,
    end_date: null,
    children: [],
    ...overrides,
  };
}

export function toPersonInput(person: Person): PersonInput {
  const { id: _id, warnings: _warnings, photo_url: _url, photo_crop: _crop, ...input } = person;
  return input;
}

export function familyToInput(family: Family): FamilyInput {
  const { id: _id, warnings: _warnings, ...input } = family;
  return { ...input, children: input.children.map((c) => ({ ...c })) };
}

const NULLABLE_TEXT = [
  'birth_name',
  'title',
  'birth_place',
  'death_place',
  'occupation',
  'notes',
] as const;

/** Trimmt Texte; leere optionale Felder werden zu null. */
export function normalizePersonInput(input: PersonInput): PersonInput {
  const result = { ...input, given_names: input.given_names.trim(), surname: input.surname.trim() };
  for (const field of NULLABLE_TEXT) {
    const value = input[field]?.trim() ?? '';
    result[field] = value === '' ? null : value;
  }
  return result;
}

/**
 * Häkchen „verstorben“ im Formular: Ein Sterbedatum macht die Person ohnehin verstorben –
 * dann angehakt und gesperrt. Gespeichert wird trotzdem nur der eigene Wert (deceased),
 * damit nach dem Löschen des Sterbedatums wieder gilt, was angekreuzt war.
 */
export function deceasedCheckbox(input: Pick<PersonInput, 'deceased' | 'death_date'>): {
  checked: boolean;
  disabled: boolean;
} {
  const fromDate = input.death_date !== null;
  return { checked: fromDate || input.deceased, disabled: fromDate };
}

export const familiesAsPartner = (tree: Tree, personId: number): Family[] =>
  tree.families.filter((f) => f.partner1_id === personId || f.partner2_id === personId);

export const parentFamily = (tree: Tree, personId: number): Family | undefined =>
  tree.families.find((f) => f.children.some((c) => c.child_id === personId));

export function familyLabel(tree: Tree, family: Family, personId: number): string {
  const otherId = family.partner1_id === personId ? family.partner2_id : family.partner1_id;
  const other = tree.persons.find((p) => p.id === otherId);
  return other ? L.withPartner(fullName(other)) : L.withoutPartner;
}

const oppositeSex = (sex: Sex): Sex => (sex === 'M' ? 'F' : sex === 'F' ? 'M' : 'U');

function findPerson(tree: Tree, id: number): Person {
  const person = tree.persons.find((p) => p.id === id);
  if (!person) throw new Error(`Person ${id} nicht gefunden.`);
  return person;
}

/** Führt step aus; scheitert er, wird die gerade angelegte Person wieder gelöscht. */
async function withCleanup(api: Api, newPersonId: number, step: () => Promise<unknown>) {
  try {
    await step();
  } catch (error) {
    await api.deletePerson(newPersonId).catch(() => undefined);
    throw error;
  }
}

/** Legt eine Partnerin/einen Partner samt Ehe an. Gibt die neue Personen-ID zurück. */
export async function addPartner(api: Api, tree: Tree, personId: number): Promise<number> {
  const person = findPerson(tree, personId);
  const partner = await api.createPerson(blankPerson({ sex: oppositeSex(person.sex) }));
  await withCleanup(api, partner.id, () =>
    api.createFamily(
      emptyFamily({ partner1_id: personId, partner2_id: partner.id, kind: 'marriage' }),
    ),
  );
  return partner.id;
}

/**
 * Legt ein Kind an. familyId = Familie, in die es gehört; null = neue Ein-Eltern-Familie.
 */
export async function addChild(
  api: Api,
  tree: Tree,
  personId: number,
  familyId: number | null,
): Promise<number> {
  const person = findPerson(tree, personId);
  const child = await api.createPerson(blankPerson({ surname: person.surname }));
  const link = { child_id: child.id, relation: 'birth' as const };
  const family = familyId === null ? undefined : tree.families.find((f) => f.id === familyId);
  await withCleanup(api, child.id, () => {
    if (family) {
      const input = familyToInput(family);
      return api.updateFamily(family.id, { ...input, children: [...input.children, link] });
    }
    return api.createFamily(emptyFamily({ partner1_id: personId, children: [link] }));
  });
  return child.id;
}

/** Legt einen Elternteil an – in der bestehenden Elternfamilie oder in einer neuen. */
export async function addParent(api: Api, tree: Tree, personId: number): Promise<number> {
  const person = findPerson(tree, personId);
  const family = parentFamily(tree, personId);
  if (family && family.partner1_id !== null && family.partner2_id !== null) {
    throw new Error(L.bothParentsSet);
  }
  const parent = await api.createPerson(blankPerson({ surname: person.surname }));
  await withCleanup(api, parent.id, () => {
    if (family) {
      const input = familyToInput(family);
      if (input.partner1_id === null) input.partner1_id = parent.id;
      else input.partner2_id = parent.id;
      return api.updateFamily(family.id, input);
    }
    return api.createFamily(
      emptyFamily({ partner1_id: parent.id, children: [{ child_id: personId, relation: 'birth' }] }),
    );
  });
  return parent.id;
}

/**
 * Person löschen – über denselben Weg wie das Löschen markierter Personen, damit das Backend
 * vorher eine Sicherung anlegt. Liefert den Hinweistext mit dem Dateinamen der Sicherung.
 */
export async function deletePersonWithBackup(api: Api, person: Person): Promise<string> {
  const { backup } = await api.deletePersons([person.id]);
  return L.personDeleted(fullName(person), backup);
}
