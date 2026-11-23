import { describe, expect, it } from 'vitest';
import { EXPORT_REMOVE, exportFrame, imageFileName, pdfPage, styleText } from './image';

describe('exportFrame', () => {
  it('legt einen Rand um den Inhalt und rundet nach außen', () => {
    expect(exportFrame({ x: 10.4, y: -5.2, width: 100, height: 50 }, 20)).toEqual({
      x: -10, y: -26, width: 141, height: 91,
    });
  });
});

describe('pdfPage', () => {
  it('wählt das Seitenformat passend zum Bild (px → pt)', () => {
    expect(pdfPage({ x: 0, y: 0, width: 800, height: 400 })).toEqual({
      orientation: 'landscape', width: 600, height: 300,
    });
    expect(pdfPage({ x: 0, y: 0, width: 400, height: 800 }).orientation).toBe('portrait');
  });
});

describe('imageFileName', () => {
  it('nimmt den Ansichtsnamen ohne problematische Zeichen', () => {
    expect(imageFileName('Ganzer Baum', 'png')).toBe('Ganzer Baum.png');
    expect(imageFileName('../böse:name', 'pdf')).toBe('böse name.pdf');
    expect(imageFileName('  ', 'svg')).toBe('stammbaum.svg');
  });
});

describe('styleText', () => {
  it('übernimmt nur gesetzte, nicht-neutrale Werte', () => {
    const style = { fill: 'rgb(1, 2, 3)', stroke: 'none', opacity: '1', 'font-size': '14px' };
    expect(styleText((p) => style[p as keyof typeof style] ?? '')).toBe(
      'fill:rgb(1, 2, 3);stroke:none;font-size:14px',
    );
  });

  it('übernimmt die Malreihenfolge (Rand hinter der Schrift), lässt Standardwerte weg', () => {
    const halo = { 'paint-order': 'stroke', 'stroke-linejoin': 'round' };
    expect(styleText((p) => halo[p as keyof typeof halo] ?? '')).toBe(
      'paint-order:stroke;stroke-linejoin:round',
    );
    const plain = { 'paint-order': 'normal', 'stroke-linejoin': 'miter' };
    expect(styleText((p) => plain[p as keyof typeof plain] ?? '')).toBe('');
  });
});

describe('EXPORT_REMOVE', () => {
  it('lässt Bedienelemente und das Recherche-Zeichen weg (Plan 20)', () => {
    const selectors = EXPORT_REMOVE.split(',').map((s) => s.trim());
    expect(selectors).toEqual(expect.arrayContaining(['.toggle', '.warn', '.research']));
  });
});
