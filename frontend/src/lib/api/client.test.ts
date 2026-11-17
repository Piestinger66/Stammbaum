import { afterEach, describe, expect, it, vi } from 'vitest';
import { errorFromResponse, MAX_PHOTO_BYTES, request, thumbUrl, uploadPhoto } from './client';

describe('Fotos', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('bildet die Adresse des Vorschaubilds', () => {
    expect(thumbUrl('/api/persons/3/photo?v=ab12cd34')).toBe(
      '/api/persons/3/photo?v=ab12cd34&size=thumb',
    );
    expect(thumbUrl('/api/persons/3/photo')).toBe('/api/persons/3/photo?size=thumb');
  });

  it('schickt das Bild als rohen Body per PUT', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ id: 3, photo_url: '/x' }), { status: 200 }),
    );
    vi.stubGlobal('fetch', fetchMock);
    const file = new Blob(['bild'], { type: 'image/png' });
    const person = await uploadPhoto(3, file);
    expect(person.photo_url).toBe('/x');
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/api/persons/3/photo');
    expect(init).toMatchObject({ method: 'PUT', body: file });
    expect(init.headers['Content-Type']).toBe('image/png');
    expect(init.headers['X-Stammbaum']).toBe('1');
  });

  it('schickt bei jeder Anfrage den Pflicht-Header (Security F2)', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
    vi.stubGlobal('fetch', fetchMock);
    await request('DELETE', '/persons/3');
    await request('POST', '/persons', { given_names: 'A' });
    expect(fetchMock.mock.calls[0][1].headers).toEqual({ 'X-Stammbaum': '1' });
    expect(fetchMock.mock.calls[1][1].headers).toEqual({
      'X-Stammbaum': '1',
      'Content-Type': 'application/json',
    });
  });

  it('lehnt zu große Dateien schon im Browser ab', async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
    const big = { size: MAX_PHOTO_BYTES + 1, type: 'image/jpeg' } as Blob;
    await expect(uploadPhoto(3, big)).rejects.toMatchObject({ code: 'image_too_large' });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('meldet Fehler des Backends', async () => {
    const body = { detail: { code: 'invalid_image', message: 'Kein Bild.' } };
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(new Response(JSON.stringify(body), { status: 422 })),
    );
    await expect(uploadPhoto(3, new Blob(['x']))).rejects.toMatchObject({
      code: 'invalid_image',
      message: 'Kein Bild.',
    });
  });
});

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
