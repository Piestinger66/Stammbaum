import { describe, expect, it } from 'vitest';
import { blankPerson } from './actions';
import { normalize, searchPersons } from './search';
import { loadTestFamily } from './test/testFamily';
import type { Person } from './types';

const persons = loadTestFamily().persons;
const names = (result: Person[]) => result.map((p) => `${p.given_names} ${p.surname}`);

let nextId = 100;
const person = (given: string, surname: string, birth_name: string | null = null): Person => ({
  ...blankPerson(),
  given_names: given,
  surname,
  birth_name,
  id: nextId++,
  warnings: [],
  photo_url: null,
  photo_crop: null,
});

describe('normalize', () => {
  it('vereinheitlicht Groß-/Kleinschreibung, Umlaute, Akzente und ß', () => {
    expect(normalize('Müller')).toBe('muller');
    expect(normalize('STRAßE')).toBe('strasse');
    expect(normalize('Renée Åström')).toBe('renee astrom');
  });
});

describe('searchPersons', () => {
  it('findet unabhängig von Umlauten und Schreibweise', () => {
    const list = [person('Anna', 'Müller'), person('Karl', 'Muller'), person('Eva', 'Mueller')];
    expect(names(searchPersons(list, 'muller'))).toEqual(['Anna Müller', 'Karl Muller']);
    expect(names(searchPersons(list, 'MÜLL'))).toEqual(['Anna Müller', 'Karl Muller']);
  });

  it('sucht auch im Geburtsnamen', () => {
    expect(names(searchPersons(persons, 'huber'))).toEqual(['Maria Berger']);
  });

  it('verlangt jedes Suchwort', () => {
    expect(names(searchPersons(persons, 'karl berger'))).toEqual(['Karl Berger']);
    expect(searchPersons(persons, 'karl lindner')).toEqual([]);
  });

  it('sortiert Wortanfang vor Wortmitte, dann alphabetisch', () => {
    const list = [person('Bernd', 'Albers'), person('Erna', 'Bergmann'), person('Anton', 'Berger')];
    // "er" steht in "Erna" am Anfang, in "Albers"/"Berger"/"Bergmann"/"Bernd" mittendrin.
    expect(names(searchPersons(list, 'er'))).toEqual([
      'Erna Bergmann',
      'Bernd Albers',
      'Anton Berger',
    ]);
  });

  it('liefert höchstens 10 Treffer und nichts bei leerer Eingabe', () => {
    expect(searchPersons(persons, 'e').length).toBe(10);
    expect(searchPersons(persons, '   ')).toEqual([]);
  });
});
