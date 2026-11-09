import { describe, expect, it } from 'vitest';
import { errorFromResponse } from './client';

describe('errorFromResponse', () => {
  it('übernimmt fachliche Fehler des Backends', () => {
    const error = errorFromResponse(422, {
      detail: { code: 'cycle', message: 'Person 3 wäre dadurch ihr eigener Vorfahre.' },
    });
    expect(error.code).toBe('cycle');
    expect(error.message).toBe('Person 3 wäre dadurch ihr eigener Vorfahre.');
  });

  it('fasst Validierungsfehler zusammen und entfernt den englischen Vorspann', () => {
    const error = errorFromResponse(422, {
      detail: [{ msg: 'Value error, Den 29.2.1927 gibt es nicht.' }],
    });
    expect(error.code).toBe('validation');
    expect(error.message).toBe('Den 29.2.1927 gibt es nicht.');
  });

  it('liefert eine allgemeine Meldung bei unbekanntem Inhalt', () => {
    expect(errorFromResponse(500, null).message).toBe('Der Server meldet einen Fehler (500).');
  });
});
