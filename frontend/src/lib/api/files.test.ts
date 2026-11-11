import { describe, expect, it } from 'vitest';
import { L } from '../labels.de';
import { filenameFromHeader, saveFile, type FileDeps } from './files';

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
      nativeSave: async (kind) => {
        calls.push(`native:${kind}`);
        return { saved };
      },
      download: async (kind) => void calls.push(`download:${kind}`),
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
