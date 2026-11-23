import { describe, expect, it } from 'vitest';
import { cleanInput, formatDay, openCount, sortTasks, taskInput } from './research';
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
