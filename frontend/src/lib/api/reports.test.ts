import { describe, expect, it } from 'vitest';
import { L } from '../labels.de';
import { defaultOptions } from '../reports';
import { createReport, type ReportDeps } from './reports';

function fakeDeps(native: boolean, saved: string | null = 'Ahnenliste A.pdf') {
  const calls: string[] = [];
  const deps: ReportDeps = {
    nativeSaveDialog: async () => native,
    nativeSave: async (options) => {
      calls.push(`native:${options.kind}`);
      return { saved, pages: saved === null ? 0 : 3 };
    },
    download: async (options) => {
      calls.push(`download:${options.kind}`);
      return { name: 'Ahnenliste A.pdf', pages: 3 };
    },
  };
  return { deps, calls };
}

const options = { ...defaultOptions(1), kind: 'ancestors' as const };

describe('createReport', () => {
  it('lädt im Browser herunter und nennt Datei und Seiten', async () => {
    const { deps, calls } = fakeDeps(false);
    expect(await createReport(options, deps)).toBe(L.reportDownloaded('Ahnenliste A.pdf', 3));
    expect(calls).toEqual(['download:ancestors']);
  });

  it('speichert im Fenster über den Dialog', async () => {
    const { deps, calls } = fakeDeps(true);
    expect(await createReport(options, deps)).toBe(L.reportSaved('Ahnenliste A.pdf', 3));
    expect(calls).toEqual(['native:ancestors']);
  });

  it('Abbruch im Dialog → keine Meldung', async () => {
    const { deps } = fakeDeps(true, null);
    expect(await createReport(options, deps)).toBeNull();
  });
});
