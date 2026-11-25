import { describe, expect, it } from 'vitest';
import { L } from './labels.de';
import {
  checkTreeName,
  currentTree,
  nameFromFile,
  pageTitle,
  reportSummary,
  testfamilyQuestion,
  type GedcomReport,
  type TreeInfo,
} from './trees';

const trees: TreeInfo[] = [
  { id: 'meine-familie-3f9a', name: 'Meine Familie', current: true },
  { id: 'testfamilie-81c2', name: 'Testfamilie', current: false },
];

describe('Name eines Stammbaums prüfen (gleiche Regeln wie das Backend)', () => {
  it('gültiger Name → kein Fehler', () => {
    expect(checkTreeName('Großeltern', trees)).toBeNull();
    expect(checkTreeName('  Großeltern  ', trees)).toBeNull();
  });

  it('leer oder nur Leerzeichen', () => {
    expect(checkTreeName('', trees)).toBe(L.treeNameEmpty);
    expect(checkTreeName('   ', trees)).toBe(L.treeNameEmpty);
  });

  it('höchstens 60 Zeichen', () => {
    expect(checkTreeName('x'.repeat(60), trees)).toBeNull();
    expect(checkTreeName('x'.repeat(61), trees)).toBe(L.treeNameTooLong);
  });

  it('schon vergeben – auch in anderer Schreibweise', () => {
    expect(checkTreeName('testfamilie', trees)).toBe(L.treeNameTaken('testfamilie'));
    expect(checkTreeName(' MEINE FAMILIE ', trees)).toBe(L.treeNameTaken('MEINE FAMILIE'));
  });

  it('beim Umbenennen ist der eigene Name erlaubt', () => {
    expect(checkTreeName('meine familie', trees, 'meine-familie-3f9a')).toBeNull();
    expect(checkTreeName('Testfamilie', trees, 'meine-familie-3f9a')).toBe(
      L.treeNameTaken('Testfamilie'),
    );
  });
});

describe('geöffneter Baum und Seitentitel', () => {
  it('findet den geöffneten Baum', () => {
    expect(currentTree(trees)?.name).toBe('Meine Familie');
    expect(currentTree([])).toBeUndefined();
  });

  it('Titel nennt den Baum zuerst (Taskleiste, Browser-Tab)', () => {
    expect(pageTitle('Testfamilie')).toBe('Testfamilie – Ahnengrün');
    expect(pageTitle(undefined)).toBe('Ahnengrün');
  });
});

describe('Rückfrage vor „Testfamilie laden“', () => {
  it('ohne Baum „Testfamilie“: wird neu angelegt', () => {
    expect(testfamilyQuestion(trees.filter((t) => t.name !== 'Testfamilie'))).toBe(
      L.testfamilyNew,
    );
  });

  it('mit Baum „Testfamilie“ (auch andere Schreibweise): wird ersetzt', () => {
    expect(testfamilyQuestion(trees)).toBe(L.testfamilyReplace);
    const lower = [{ id: 'x', name: 'testfamilie', current: false }];
    expect(testfamilyQuestion(lower)).toBe(L.testfamilyReplace);
  });
});

describe('Name aus dem Dateinamen (GEDCOM-Import)', () => {
  it('ohne Endung und überzählige Leerzeichen', () => {
    expect(nameFromFile('Familie Müller.ged')).toBe('Familie Müller');
    expect(nameFromFile('  ahnen_2024 .GEDCOM')).toBe('ahnen_2024');
    expect(nameFromFile('ohne-endung')).toBe('ohne-endung');
    // Plan 14: Archive mit Fotos
    expect(nameFromFile('Ahnen Huber.gdz')).toBe('Ahnen Huber');
    expect(nameFromFile('export.ZIP')).toBe('export');
  });

  it('höchstens 60 Zeichen', () => {
    expect(nameFromFile(`${'x'.repeat(80)}.ged`)).toBe('x'.repeat(60));
  });
});

describe('Importbericht zusammenfassen', () => {
  const report: GedcomReport = {
    persons: 142,
    families: 57,
    encoding: 'ANSEL',
    source: 'Family Tree Maker',
    in_notes: { Taufe: 3, Quelle: 40, Wohnort: 3 },
    dates: ['Karl Berger: Geburt „(im Krieg)“'],
    not_imported: ['Lena Berger: Foto „lena.jpg“'],
    problems: [],
    photos: 0,
  };

  it('Überschrift, Herkunft und nur nicht-leere Abschnitte', () => {
    const summary = reportSummary(report);
    expect(summary.headline).toBe(L.gedcomImported(142, 57));
    expect(summary.origin).toBe(L.gedcomOrigin('Family Tree Maker', 'ANSEL'));
    expect(summary.sections.map((s) => s.title)).toEqual([
      L.gedcomInNotes,
      L.gedcomDates,
      L.gedcomNotImported,
    ]);
  });

  it('Anmerkungen nach Anzahl, bei Gleichstand alphabetisch', () => {
    expect(reportSummary(report).sections[0].items).toEqual([
      'Quelle: 40',
      'Taufe: 3',
      'Wohnort: 3',
    ]);
  });

  it('ohne Herkunftsprogramm nur der Zeichensatz', () => {
    expect(reportSummary({ ...report, source: null }).origin).toBe(
      L.gedcomOrigin(null, 'ANSEL'),
    );
  });
});

describe('Importbericht mit Fotos (Plan 14)', () => {
  const report: GedcomReport = {
    persons: 3,
    families: 1,
    encoding: 'UTF-8',
    source: null,
    in_notes: {},
    dates: [],
    not_imported: [],
    problems: [],
    photos: 0,
  };

  it('Fotos stehen in der Überschrift, nur wenn welche übernommen wurden', () => {
    expect(reportSummary(report).headline).toBe('Angelegt: 3 Personen und 1 Familie.');
    expect(reportSummary({ ...report, photos: 2 }).headline).toBe(
      'Angelegt: 3 Personen und 1 Familie, dazu 2 Fotos.',
    );
    expect(reportSummary({ ...report, photos: 1 }).headline).toBe(
      'Angelegt: 3 Personen und 1 Familie, dazu 1 Foto.',
    );
  });
});

describe('reportSummary mit Quellen (Plan 18)', () => {
  it('nennt Quellen, Belege und Scans', () => {
    const summary = reportSummary({
      persons: 2,
      families: 1,
      encoding: 'UTF-8',
      source: null,
      in_notes: {},
      dates: [],
      not_imported: [],
      problems: [],
      photos: 0,
      sources: 3,
      citations: 5,
      scans: 1,
    });
    expect(summary.headline).toBe(
      `${L.gedcomImported(2, 1, 0)} Quellen: 3, Belege: 5, Scans: 1.`,
    );
  });
});

describe('reportSummary mit Rechercheaufgaben (Plan 20)', () => {
  const base = {
    persons: 2,
    families: 1,
    encoding: 'UTF-8',
    source: null,
    in_notes: {},
    dates: [],
    not_imported: [],
    problems: [],
    photos: 0,
  };
  it('nennt die Zahl der Aufgaben', () => {
    expect(reportSummary({ ...base, tasks: 4 }).headline).toBe(
      `${L.gedcomImported(2, 1, 0)} Rechercheaufgaben: 4.`,
    );
  });
  it('schweigt ohne Aufgaben', () => {
    expect(reportSummary({ ...base, tasks: 0 }).headline).toBe(L.gedcomImported(2, 1, 0));
  });
});
