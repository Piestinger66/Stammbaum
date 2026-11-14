import { describe, expect, it } from 'vitest';
import { loadCollapsed, saveCollapsed, SIDEBAR_KEY } from './sidebar';

function memoryStore() {
  const data = new Map<string, string>();
  return {
    getItem: (k: string) => data.get(k) ?? null,
    setItem: (k: string, v: string) => void data.set(k, v),
  };
}

describe('Seitenleiste merken', () => {
  it('startet ausgeklappt, wenn nichts gemerkt ist', () => {
    expect(loadCollapsed(memoryStore())).toBe(false);
  });

  it('merkt sich den eingeklappten Zustand und wieder den ausgeklappten', () => {
    const store = memoryStore();
    saveCollapsed(true, store);
    expect(store.getItem(SIDEBAR_KEY)).toBe('collapsed');
    expect(loadCollapsed(store)).toBe(true);
    saveCollapsed(false, store);
    expect(loadCollapsed(store)).toBe(false);
  });

  it('übersteht gesperrten Speicher', () => {
    const broken = {
      getItem: () => {
        throw new Error('gesperrt');
      },
      setItem: () => {
        throw new Error('gesperrt');
      },
    };
    expect(loadCollapsed(broken)).toBe(false);
    expect(() => saveCollapsed(true, broken)).not.toThrow();
    expect(loadCollapsed(null)).toBe(false);
  });
});
