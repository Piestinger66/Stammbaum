import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  addChild,
  addParent,
  addPartner,
  blankPerson,
  deceasedCheckbox,
  deletePersonWithBackup,
  emptyFamily,
  familyLabel,
  normalizePersonInput,
} from './actions';
import type { Api } from './api/client';
import { L } from './labels.de';
import type { Family, FamilyInput, Person, PersonInput, Tree } from './types';

/** Speicher-Attrappe statt echtem Backend. */
class FakeApi implements Api {
  persons = new Map<number, Person>();
  families = new Map<number, Family>();
  failFamilies = false;
  private next = 1;

  tree(): Tree {
    return { persons: [...this.persons.values()], families: [...this.families.values()] };
  }
  async getTree() {
    return this.tree();
  }
  async createPerson(input: PersonInput) {
    const person = { ...input, id: this.next++, warnings: [], photo_url: null, photo_crop: null };
    this.persons.set(person.id, person);
    return person;
  }
  async updatePerson(id: number, input: PersonInput) {
    const person = { ...input, id, warnings: [], photo_url: null, photo_crop: null };
    this.persons.set(id, person);
    return person;
  }
  async deletePerson(id: number) {
    this.persons.delete(id);
  }
  async deletePersons(ids: number[]) {
    ids.forEach((id) => this.persons.delete(id));
    return { deleted: ids.length, backup: 'test.zip' };
  }
  async createFamily(input: FamilyInput) {
    if (this.failFamilies) throw new Error('kaputt');
    const family = { ...input, id: this.next++, warnings: [] };
    this.families.set(family.id, family);
    return family;
  }
  async updateFamily(id: number, input: FamilyInput) {
    if (this.failFamilies) throw new Error('kaputt');
    const family = { ...input, id, warnings: [] };
    this.families.set(id, family);
    return family;
  }
  async deleteFamily(id: number) {
    this.families.delete(id);
  }
}

let api: FakeApi;
let karl: Person;

beforeEach(async () => {
  api = new FakeApi();
  karl = await api.createPerson(blankPerson({ given_names: 'Karl', surname: 'Berger', sex: 'M' }));
});

describe('addPartner', () => {
  it('legt Partnerin und Ehe an', async () => {
    const id = await addPartner(api, api.tree(), karl.id);
    expect(api.persons.get(id)!.sex).toBe('F');
    const [family] = api.families.values();
    expect(family).toMatchObject({ partner1_id: karl.id, partner2_id: id, kind: 'marriage' });
  });

  it('räumt die neue Person wieder ab, wenn die Familie scheitert', async () => {
    api.failFamilies = true;
    await expect(addPartner(api, api.tree(), karl.id)).rejects.toThrow('kaputt');
    expect([...api.persons.keys()]).toEqual([karl.id]);
  });
});

describe('addChild', () => {
  it('legt ohne Familie eine Ein-Eltern-Familie an und vererbt den Nachnamen', async () => {
    const id = await addChild(api, api.tree(), karl.id, null);
    expect(api.persons.get(id)!.surname).toBe('Berger');
    const [family] = api.families.values();
    expect(family.partner1_id).toBe(karl.id);
    expect(family.children).toEqual([{ child_id: id, relation: 'birth' }]);
  });

  it('hängt das Kind an eine bestehende Familie an', async () => {
    const first = await api.createPerson(blankPerson());
    const family = await api.createFamily(
      emptyFamily({ partner1_id: karl.id, children: [{ child_id: first.id, relation: 'birth' }] }),
    );
    const id = await addChild(api, api.tree(), karl.id, family.id);
    expect(api.families.get(family.id)!.children.map((c) => c.child_id)).toEqual([first.id, id]);
  });
});

describe('addParent', () => {
  it('legt ohne Elternfamilie eine neue an', async () => {
    const id = await addParent(api, api.tree(), karl.id);
    const [family] = api.families.values();
    expect(family.partner1_id).toBe(id);
    expect(family.children).toEqual([{ child_id: karl.id, relation: 'birth' }]);
  });

  it('füllt den freien Platz einer bestehenden Elternfamilie', async () => {
    const mother = await api.createPerson(blankPerson());
    const family = await api.createFamily(
      emptyFamily({ partner1_id: mother.id, children: [{ child_id: karl.id, relation: 'birth' }] }),
    );
    const id = await addParent(api, api.tree(), karl.id);
    expect(api.families.get(family.id)!.partner2_id).toBe(id);
  });

  it('lehnt einen dritten Elternteil ab, ohne eine Person anzulegen', async () => {
    const [a, b] = [await api.createPerson(blankPerson()), await api.createPerson(blankPerson())];
    await api.createFamily(
      emptyFamily({
        partner1_id: a.id,
        partner2_id: b.id,
        children: [{ child_id: karl.id, relation: 'birth' }],
      }),
    );
    const before = api.persons.size;
    await expect(addParent(api, api.tree(), karl.id)).rejects.toThrow('bereits eingetragen');
    expect(api.persons.size).toBe(before);
  });
});

describe('Hilfsfunktionen', () => {
  it('wandelt leere Texte in null und trimmt', () => {
    const input = normalizePersonInput(blankPerson({ given_names: ' Karl ', birth_name: '  ' }));
    expect(input.given_names).toBe('Karl');
    expect(input.birth_name).toBeNull();
  });

  it('beschreibt eine Familie aus Sicht einer Person', async () => {
    const rosa = await api.createPerson(blankPerson({ given_names: 'Rosa', surname: 'Berger' }));
    const family = await api.createFamily(
      emptyFamily({ partner1_id: karl.id, partner2_id: rosa.id }),
    );
    expect(familyLabel(api.tree(), family, karl.id)).toBe('mit Rosa Berger');
    const single = await api.createFamily(emptyFamily({ partner1_id: karl.id }));
    expect(familyLabel(api.tree(), single, karl.id)).toBe('ohne Partner/in');
  });
});

describe('deletePersonWithBackup', () => {
  it('löscht über den Weg mit Sicherung und meldet deren Dateinamen', async () => {
    const single = vi.spyOn(api, 'deletePerson');
    const withBackup = vi.spyOn(api, 'deletePersons');
    const message = await deletePersonWithBackup(api, karl);
    expect(withBackup).toHaveBeenCalledWith([karl.id]);
    expect(single).not.toHaveBeenCalled(); // der alte Weg ohne Sicherung
    expect(api.persons.has(karl.id)).toBe(false);
    expect(message).toBe(L.personDeleted('Karl Berger', 'test.zip'));
  });
});

describe('deceasedCheckbox', () => {
  const death = { qualifier: 'exact' as const, date1: { year: 1950 }, date2: null };

  it('zeigt den eigenen Wert, solange kein Sterbedatum eingetragen ist', () => {
    expect(deceasedCheckbox(blankPerson())).toEqual({ checked: false, disabled: false });
    expect(deceasedCheckbox(blankPerson({ deceased: true }))).toEqual({
      checked: true,
      disabled: false,
    });
  });

  it('ist mit Sterbedatum angehakt und gesperrt', () => {
    expect(deceasedCheckbox(blankPerson({ death_date: death }))).toEqual({
      checked: true,
      disabled: true,
    });
  });
});
