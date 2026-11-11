import { describe, expect, it } from 'vitest';
import { MAX_SCALE, MIN_SCALE, centerOn, fitToView, panBy, zoomAt } from './panzoom';

describe('zoomAt', () => {
  it('hält den Punkt unter dem Mauszeiger fest', () => {
    const view = { x: 10, y: 20, scale: 1 };
    const next = zoomAt(view, 2, 110, 120);
    // Weltpunkt unter dem Zeiger vorher: (100, 100) → nachher an derselben Bildschirmstelle.
    expect(100 * next.scale + next.x).toBeCloseTo(110);
    expect(100 * next.scale + next.y).toBeCloseTo(120);
  });

  it('begrenzt den Zoom', () => {
    expect(zoomAt({ x: 0, y: 0, scale: 1 }, 100, 0, 0).scale).toBe(MAX_SCALE);
    expect(zoomAt({ x: 0, y: 0, scale: 1 }, 0.001, 0, 0).scale).toBe(MIN_SCALE);
  });
});

describe('panBy', () => {
  it('verschiebt die Ansicht', () => {
    expect(panBy({ x: 1, y: 2, scale: 1.5 }, 10, -5)).toEqual({ x: 11, y: -3, scale: 1.5 });
  });
});

describe('fitToView', () => {
  it('passt einen großen Baum ein und zentriert ihn', () => {
    const view = fitToView({ width: 2000, height: 1000 }, { width: 1040, height: 600 }, 20);
    expect(view.scale).toBeCloseTo(0.5);
    expect(view.x).toBeCloseTo(20);
    expect(view.y).toBeCloseTo((600 - 500) / 2);
  });

  it('vergrößert kleine Bäume nicht über 100 %', () => {
    expect(fitToView({ width: 100, height: 100 }, { width: 1000, height: 800 }).scale).toBe(1);
  });

  it('berücksichtigt den Ursprung des Inhalts (frei verschobene Karten)', () => {
    const content = { x: -200, y: 100, width: 2000, height: 1000 };
    const view = fitToView(content, { width: 1040, height: 600 }, 20);
    // Linke obere Ecke des Inhalts landet dort, wo sie ohne Ursprung läge.
    expect(-200 * view.scale + view.x).toBeCloseTo(20);
    expect(100 * view.scale + view.y).toBeCloseTo((600 - 500) / 2);
  });
});

describe('centerOn', () => {
  const viewport = { width: 1000, height: 600 };

  it('rückt den Punkt in die Fenstermitte', () => {
    const view = centerOn({ x: 0, y: 0, scale: 1.5 }, { x: 300, y: 200 }, viewport);
    expect(view.scale).toBe(1.5); // stärkerer Zoom des Nutzers bleibt
    expect(300 * view.scale + view.x).toBeCloseTo(500);
    expect(200 * view.scale + view.y).toBeCloseTo(300);
  });

  it('vergrößert eine weit herausgezoomte Ansicht auf Lesegröße', () => {
    expect(centerOn({ x: 0, y: 0, scale: 0.3 }, { x: 0, y: 0 }, viewport).scale).toBe(0.8);
  });
});
