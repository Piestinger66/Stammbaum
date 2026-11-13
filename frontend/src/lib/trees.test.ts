import { describe, expect, it } from 'vitest';
import { L } from './labels.de';
import { checkTreeName, currentTree, pageTitle, testfamilyQuestion, type TreeInfo } from './trees';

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
    expect(pageTitle('Testfamilie')).toBe('Testfamilie – Stammbaum');
    expect(pageTitle(undefined)).toBe('Stammbaum');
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
