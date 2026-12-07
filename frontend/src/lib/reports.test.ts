import { describe, expect, it } from 'vitest';
import { L } from './labels.de';
import {
  defaultOptions,
  reportBody,
  reportMessage,
  reportQuery,
  validGenerations,
} from './reports';

describe('defaultOptions', () => {
  it('Fotos, Quellen, Anmerkungen an, Anonymisieren aus, alle Generationen', () => {
    expect(defaultOptions()).toEqual({
      kind: 'person',
      personId: null,
      generations: '',
      photos: true,
      sources: true,
      notes: true,
      anonymizeLiving: false,
    });
  });

  it('übernimmt eine vorausgewählte Person', () => {
    expect(defaultOptions(12).personId).toBe(12);
  });
});

describe('validGenerations', () => {
  it('leer heißt alle', () => {
    expect(validGenerations('')).toBeNull();
    expect(validGenerations('  ')).toBeNull();
  });

  it('nimmt 1 bis 99', () => {
    expect(validGenerations('1')).toBeNull();
    expect(validGenerations(' 99 ')).toBeNull();
  });

  it.each(['0', '100', 'abc', '2.5', '-3', '1e2'])('lehnt „%s“ ab', (value) => {
    expect(validGenerations(value)).toBe(L.reportGenerationsInvalid);
  });
});

describe('reportQuery und reportBody', () => {
  const options = { ...defaultOptions(7), kind: 'ancestors' as const };

  it('lässt leere Generationen weg', () => {
    expect(reportQuery(options)).toBe(
      'person_id=7&photos=true&sources=true&notes=true&anonymize_living=false',
    );
  });

  it('gibt Generationen bei Listen mit', () => {
    expect(reportQuery({ ...options, generations: ' 5 ' })).toContain('&generations=5');
    expect(reportBody({ ...options, generations: '5' })).toEqual({
      person_id: 7,
      photos: true,
      sources: true,
      notes: true,
      anonymize_living: false,
      generations: 5,
    });
  });

  it('nie beim Personenblatt', () => {
    const sheet = { ...options, kind: 'person' as const, generations: '5' };
    expect(reportQuery(sheet)).not.toContain('generations');
    expect(reportBody(sheet)).not.toHaveProperty('generations');
  });

  it('ohne Person ein Fehler', () => {
    expect(() => reportQuery(defaultOptions())).toThrow();
  });
});

describe('reportMessage', () => {
  it('meldet Datei und Seitenzahl', () => {
    expect(reportMessage('Ahnenliste Karl.pdf', 12)).toBe(
      'Gespeichert: „Ahnenliste Karl.pdf“ (12 Seiten).',
    );
    expect(reportMessage('A.pdf', 1)).toBe('Gespeichert: „A.pdf“ (1 Seite).');
  });

  it('Abbruch im Dialog → keine Meldung', () => {
    expect(reportMessage(null, 0)).toBeNull();
  });
});
