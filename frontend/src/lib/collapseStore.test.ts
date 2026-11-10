import { describe, expect, it } from 'vitest';
import { loadCollapse, saveCollapse, STORAGE_KEY } from './collapseStore';
import { EMPTY_COLLAPSE } from './tree/collapse';

function memoryStorage(initial?: string) {
  const data = new Map<string, string>();
  if (initial !== undefined) data.set(STORAGE_KEY, initial);
  return {
    getItem: (key: string) => data.get(key) ?? null,
    setItem: (key: string, value: string) => void data.set(key, value),
  };
}

describe('collapseStore', () => {
  it('speichert und lädt den Zustand', () => {
    const storage = memoryStorage();
    const state = { up: [7], down: [1, 5], order: ['down:1', 'up:7', 'down:5'] };
    saveCollapse(storage, state);
    expect(loadCollapse(storage)).toEqual(state);
  });

  it('startet leer ohne gespeicherten Zustand', () => {
    expect(loadCollapse(memoryStorage())).toEqual(EMPTY_COLLAPSE);
    expect(loadCollapse(undefined)).toEqual(EMPTY_COLLAPSE);
  });

  it('übersteht kaputte oder fremde Inhalte', () => {
    expect(loadCollapse(memoryStorage('{kaputt'))).toEqual(EMPTY_COLLAPSE);
    expect(loadCollapse(memoryStorage('{"up":"x","down":[]}'))).toEqual(EMPTY_COLLAPSE);
    expect(loadCollapse(memoryStorage('{"up":[1],"down":[],"order":[3,"up:1"]}'))).toEqual({
      up: [1],
      down: [],
      order: ['up:1'],
    });
  });

  it('übersteht einen gesperrten Speicher', () => {
    const locked = {
      getItem: () => {
        throw new Error('SecurityError');
      },
      setItem: () => {
        throw new Error('QuotaExceededError');
      },
    };
    expect(loadCollapse(locked)).toEqual(EMPTY_COLLAPSE);
    expect(() => saveCollapse(locked, EMPTY_COLLAPSE)).not.toThrow();
  });
});
