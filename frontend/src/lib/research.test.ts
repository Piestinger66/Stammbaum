import { describe, expect, it } from 'vitest';
import {
  cleanInput,
  filterTasks,
  formatDay,
  draftDirty,
  editDraft,
  groupTasks,
  newDraft,
  openCount,
  sortTasks,
  taskInput,
} from './research';
import type { ResearchTask } from './types';

const task = (id: number, extra: Partial<ResearchTask> = {}): ResearchTask => ({
  id,
  person_id: 1,
  title: `Aufgabe ${id}`,
  done: false,
  location: null,
  priority: 'normal',
  note: null,
  done_at: null,
  created_at: `2026-11-23T10:00:0${id}`,
  person_name: 'Karl Berger',
  ...extra,
});

describe('sortTasks', () => {
  it('offen vor erledigt, dann Priorität, dann Anlegen', () => {
    const tasks = [
      task(1, { priority: 'low' }),
      task(2),
      task(3, { priority: 'high', done: true }),
      task(4, { priority: 'high' }),
      task(5),
    ];
    expect(sortTasks(tasks).map((t) => t.id)).toEqual([4, 2, 5, 1, 3]);
  });

  it('verändert die Eingabe nicht', () => {
    const tasks = [task(2), task(1)];
    sortTasks(tasks);
    expect(tasks.map((t) => t.id)).toEqual([2, 1]);
  });
});

describe('openCount', () => {
  it('zählt nur offene', () => {
    expect(openCount([task(1), task(2, { done: true }), task(3)])).toBe(2);
    expect(openCount([])).toBe(0);
  });
});

describe('taskInput / cleanInput', () => {
  it('übernimmt nur die Eingabefelder', () => {
    expect(taskInput(task(1, { location: 'Matricula' }))).toEqual({
      person_id: 1,
      title: 'Aufgabe 1',
      done: false,
      location: 'Matricula',
      priority: 'normal',
      note: null,
    });
  });

  it('leere Texte werden null, Titel und Ort ohne Rand', () => {
    const cleaned = cleanInput({
      person_id: null,
      title: '  Taufe  ',
      done: false,
      location: '   ',
      priority: 'low',
      note: '  ',
    });
    expect(cleaned).toMatchObject({ title: 'Taufe', location: null, note: null });
    expect(cleanInput({ ...cleaned, location: ' Ried ', note: ' Zeile\n' })).toMatchObject({
      location: 'Ried',
      note: ' Zeile\n', // Notiz bleibt wie eingegeben
    });
  });
});

describe('formatDay', () => {
  it('ISO-Datum auf Deutsch', () => {
    expect(formatDay('2026-11-23')).toBe('23.11.2026');
    expect(formatDay(null)).toBe('');
    expect(formatDay('kaputt')).toBe('kaputt');
  });
});

describe('filterTasks', () => {
  const tasks = [
    task(1, { title: 'Taufe suchen', location: 'Matricula Ried', person_name: 'Karl Berger' }),
    task(2, { title: 'Heirat prüfen', done: true, priority: 'high', person_name: 'Anna Berger' }),
    task(3, { title: 'Auswanderung', note: 'Schiffsliste Hamburg', person_id: null, person_name: null }),
  ];
  const all = { query: '', onlyOpen: false, priority: null };

  it('ohne Filter alle', () => {
    expect(filterTasks(tasks, all).map((t) => t.id)).toEqual([1, 2, 3]);
  });

  it('nur offene, Priorität', () => {
    expect(filterTasks(tasks, { ...all, onlyOpen: true }).map((t) => t.id)).toEqual([1, 3]);
    expect(filterTasks(tasks, { ...all, priority: 'high' }).map((t) => t.id)).toEqual([2]);
  });

  it('Suche über Titel, wo suchen, Notiz und Personenname, ohne Akzente', () => {
    expect(filterTasks(tasks, { ...all, query: 'ried' }).map((t) => t.id)).toEqual([1]);
    expect(filterTasks(tasks, { ...all, query: 'HAMBURG' }).map((t) => t.id)).toEqual([3]);
    expect(filterTasks(tasks, { ...all, query: 'berger prufen' }).map((t) => t.id)).toEqual([2]);
  });
});

describe('groupTasks', () => {
  it('allgemeine zuerst, Personen nach Namen, innen sortiert', () => {
    const groups = groupTasks([
      task(1, { person_id: 7, person_name: 'Zita Huber', priority: 'low' }),
      task(2, { person_id: null, person_name: null }),
      task(3, { person_id: 5, person_name: 'Anna Berger' }),
      task(4, { person_id: 7, person_name: 'Zita Huber', priority: 'high' }),
    ]);
    expect(groups.general.map((t) => t.id)).toEqual([2]);
    expect(groups.persons.map((g) => [g.name, g.tasks.map((t) => t.id)])).toEqual([
      ['Anna Berger', [3]],
      ['Zita Huber', [4, 1]],
    ]);
  });
});

describe('Entwürfe', () => {
  it('neue Aufgabe ist erst mit Titel ungespeichert', () => {
    const d = newDraft(null);
    expect(d.input.person_id).toBeNull();
    expect(draftDirty(d)).toBe(false);
    d.input.location = 'Matricula'; // ohne Titel zählt es noch nicht
    expect(draftDirty(d)).toBe(false);
    d.input.title = ' x ';
    expect(draftDirty(d)).toBe(true);
    expect(draftDirty(null)).toBe(false);
  });

  it('vorhandene Aufgabe ist bei jeder Änderung ungespeichert', () => {
    const d = editDraft(task(1, { location: null }));
    expect(d.input.location).toBe('');
    expect(draftDirty(d)).toBe(false);
    d.input.priority = 'high';
    expect(draftDirty(d)).toBe(true);
  });
});
