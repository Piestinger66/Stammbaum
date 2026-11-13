import { describe, expect, it } from 'vitest';
import { L } from '../labels.de';
import { exportGedcom, filenameFromHeader, gedcomQuery, saveFile, type FileDeps } from './files';

describe('filenameFromHeader', () => {
  it('liest den Dateinamen aus Content-Disposition', () => {
    expect(filenameFromHeader('attachment; filename="stammbaum.ged"')).toBe('stammbaum.ged');
    expect(filenameFromHeader('attachment; filename=stammbaum-20261109.db')).toBe(
      'stammbaum-20261109.db',
    );
  });

  it('liefert null ohne Dateinamen', () => {
    expect(filenameFromHeader(null)).toBeNull();
    expect(filenameFromHeader('inline')).toBeNull();
  });
});

describe('saveFile', () => {
  function fakeDeps(native: boolean, saved: string | null = 'x.ged') {
    const calls: string[] = [];
    const deps: FileDeps = {
      nativeSaveDialog: async () => native,
      nativeSave: async (kind, options) => {
        calls.push(`native:${kind}${options ? JSON.stringify(options) : ''}`);
        return { saved };
      },
      download: async (kind, options) =>
        void calls.push(`download:${kind}${options ? JSON.stringify(options) : ''}`),
    };
    return { deps, calls };
  }

  it('lädt im Browser herunter und meldet nichts', async () => {
    const { deps, calls } = fakeDeps(false);
    expect(await saveFile('backup', deps)).toBeNull();
    expect(calls).toEqual(['download:backup']);
  });

  it('nutzt im Fenster den nativen Dialog und meldet den Dateinamen', async () => {
    const { deps, calls } = fakeDeps(true, 'familie.ged');
    expect(await saveFile('gedcom', deps)).toBe(L.savedAs('familie.ged'));
    expect(calls).toEqual(['native:gedcom']);
  });

  it('meldet nichts, wenn der Dialog abgebrochen wurde', async () => {
    const { deps } = fakeDeps(true, null);
    expect(await saveFile('gedcom', deps)).toBeNull();
  });
});

describe('exportGedcom (Datenschutz-Filter)', () => {
  function recordingDeps(native: boolean) {
    const calls: unknown[] = [];
    const deps: FileDeps = {
      nativeSaveDialog: async () => native,
      nativeSave: async (kind, options) => {
        calls.push({ kind, options });
        return { saved: 'x.ged' };
      },
      download: async (kind, options) => void calls.push({ kind, options }),
    };
    return { deps, calls };
  }

  it('gibt die Wahl im Browser und im Fenster weiter', async () => {
    for (const native of [false, true]) {
      const { deps, calls } = recordingDeps(native);
      await exportGedcom(false, deps);
      expect(calls).toEqual([{ kind: 'gedcom', options: { anonymizeLiving: false } }]);
    }
  });

  it('anonymisiert standardmäßig', async () => {
    const { deps, calls } = recordingDeps(false);
    await exportGedcom(undefined, deps);
    expect(calls).toEqual([{ kind: 'gedcom', options: { anonymizeLiving: true } }]);
  });

  it('baut die Abfrage für den Download', () => {
    expect(gedcomQuery({ anonymizeLiving: false })).toBe('?anonymize_living=false');
    expect(gedcomQuery({ anonymizeLiving: true })).toBe('?anonymize_living=true');
    expect(gedcomQuery(undefined)).toBe('');
  });
});
