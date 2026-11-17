import { describe, expect, it } from 'vitest';
import { createTreeFromGedcom } from './trees';

const answer = () =>
  Response.json(
    { tree: { id: 't1', name: 'X', current: false }, report: {} },
    { status: 201 },
  );

describe('createTreeFromGedcom (Plan 14)', () => {
  it('mit Kennung aus dem Dialog: kein Body, Kennung als Parameter', async () => {
    const calls: { url: string; init?: RequestInit }[] = [];
    const fn = (async (url: string, init?: RequestInit) => {
      calls.push({ url, init });
      return answer();
    }) as typeof fetch;
    await createTreeFromGedcom('Familie & Co', { token: 'a/b', name: 'x.ged' }, fn);
    expect(calls[0].url).toBe('/api/trees/from-gedcom?name=Familie+%26+Co&pick=a%2Fb');
    expect(calls[0].init?.method).toBe('POST');
    expect(calls[0].init?.body).toBeUndefined();
    expect(calls[0].init?.headers).toEqual({ 'X-Stammbaum': '1' }); // Security F2
  });

  it('mit Datei aus dem Browser: Datei als Body', async () => {
    const calls: { url: string; init?: RequestInit }[] = [];
    const fn = (async (url: string, init?: RequestInit) => {
      calls.push({ url, init });
      return answer();
    }) as typeof fetch;
    const file = new File(['PK'], 'ahnen.zip');
    await createTreeFromGedcom('Ahnen', file, fn);
    expect(calls[0].url).toBe('/api/trees/from-gedcom?name=Ahnen');
    expect(calls[0].init?.body).toBe(file);
    expect(calls[0].init?.headers).toEqual({
      'X-Stammbaum': '1',
      'Content-Type': 'application/octet-stream',
    });
  });

  it('Fehler des Backends kommen als Meldung an', async () => {
    const fn = (async () =>
      Response.json(
        { detail: { code: 'pick_expired', message: 'Bitte die Datei erneut auswählen.' } },
        { status: 410 },
      )) as typeof fetch;
    await expect(createTreeFromGedcom('A', { token: 't', name: 'a.ged' }, fn)).rejects.toThrow(
      'Bitte die Datei erneut auswählen.',
    );
  });
});
