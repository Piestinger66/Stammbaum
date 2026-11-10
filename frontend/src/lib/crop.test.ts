import { describe, expect, it } from 'vitest';
import { clampCrop, defaultCrop, MIN_CROP, moveCrop, previewStyle, resizeCrop } from './crop';

describe('defaultCrop', () => {
  it('entspricht dem Startausschnitt des Backends', () => {
    expect(defaultCrop(400, 300)).toEqual({ left: 100, top: 30, size: 200 });
    expect(defaultCrop(1000, 3000)).toEqual({ left: 166, top: 300, size: 667 });
  });
});

describe('clampCrop', () => {
  it('hält den Ausschnitt im Bild', () => {
    expect(clampCrop({ left: -20, top: 500, size: 100 }, 400, 300)).toEqual({
      left: 0,
      top: 200,
      size: 100,
    });
  });

  it('begrenzt die Größe auf kürzere Bildseite und Mindestgröße', () => {
    expect(clampCrop({ left: 0, top: 0, size: 999 }, 400, 300).size).toBe(300);
    expect(clampCrop({ left: 0, top: 0, size: 5 }, 400, 300).size).toBe(MIN_CROP);
  });

  it('rundet auf ganze Pixel', () => {
    expect(clampCrop({ left: 10.6, top: 3.2, size: 99.5 }, 400, 300)).toEqual({
      left: 11,
      top: 3,
      size: 100,
    });
  });
});

describe('moveCrop / resizeCrop', () => {
  it('verschiebt und stößt am Rand an', () => {
    const crop = { left: 100, top: 30, size: 200 };
    expect(moveCrop(crop, 50, 10, 400, 300)).toEqual({ left: 150, top: 40, size: 200 });
    expect(moveCrop(crop, 500, 500, 400, 300)).toEqual({ left: 200, top: 100, size: 200 });
  });

  it('ändert die Größe um den Mittelpunkt', () => {
    expect(resizeCrop({ left: 100, top: 50, size: 200 }, 100, 400, 300)).toEqual({
      left: 150,
      top: 100,
      size: 100,
    });
  });

  it('schiebt beim Vergrößern am Rand nach innen', () => {
    expect(resizeCrop({ left: 0, top: 0, size: 100 }, 200, 400, 300)).toEqual({
      left: 0,
      top: 0,
      size: 200,
    });
  });
});

describe('previewStyle', () => {
  it('skaliert und verschiebt das Bild auf den Ausschnitt', () => {
    expect(previewStyle({ left: 100, top: 50, size: 200 }, 400, 300, 100)).toBe(
      'background-size: 200px 150px; background-position: -50px -25px',
    );
  });
});
