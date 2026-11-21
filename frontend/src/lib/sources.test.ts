import { describe, expect, it } from 'vitest';
import { citationBadge, filterSources, safeLink } from './sources';
import type { Source } from './types';

const source = (id: number, title: string, extra: Partial<Source> = {}): Source => ({
  id,
  title,
  author: null,
  repository: null,
  call_number: null,
  url: null,
  note: null,
  uses: 0,
  ...extra,
});

const all = [
  source(1, 'Taufbuch Graz-St. Andrä 1915–1925', { repository: 'Diözesanarchiv Graz' }),
  source(2, 'Sterbebuch Wien', { call_number: 'Stb 7' }),
  source(3, 'Heimatschein'),
];

describe('filterSources', () => {
  it('findet über Titel, Archiv und Signatur, ohne Groß-/Kleinschreibung und Akzente', () => {
    expect(filterSources(all, 'andra').map((s) => s.id)).toEqual([1]);
    expect(filterSources(all, 'diözesan graz').map((s) => s.id)).toEqual([1]);
    expect(filterSources(all, 'stb 7').map((s) => s.id)).toEqual([2]);
  });

  it('leere Suche zeigt die ersten Quellen, begrenzt', () => {
    expect(filterSources(all, '').map((s) => s.id)).toEqual([1, 2, 3]);
    expect(filterSources(all, '', 2)).toHaveLength(2);
  });
});

describe('safeLink', () => {
  it('nur http(s)', () => {
    expect(safeLink('https://matricula-online.eu')).toBe('https://matricula-online.eu');
    expect(safeLink('javascript:alert(1)')).toBeNull();
    expect(safeLink(null)).toBeNull();
  });
});

describe('citationBadge', () => {
  it('mit und ohne Belege', () => {
    expect(citationBadge(2)).toBe('📎 2');
    expect(citationBadge(0)).toBe('📎');
  });
});
