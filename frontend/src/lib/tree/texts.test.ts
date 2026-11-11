import { describe, expect, it } from 'vitest';
import { alignLines, LINE_HEIGHT, TEXT_SIZES, textBox } from './texts';

const base = { size: 'medium' as const, bold: false, framed: false };

describe('textBox', () => {
  it('teilt in Zeilen und schätzt Breite nach der längsten Zeile', () => {
    const box = textBox({ ...base, text: 'Kurz\nEine längere Zeile' });
    expect(box.lines).toEqual(['Kurz', 'Eine längere Zeile']);
    expect(box.fontSize).toBe(TEXT_SIZES.medium);
    expect(box.height).toBe(Math.ceil(2 * TEXT_SIZES.medium * LINE_HEIGHT));
    expect(box.width).toBeGreaterThan(textBox({ ...base, text: 'Kurz' }).width);
  });

  it('wächst mit Schriftgröße, Fett und Rahmen', () => {
    const plain = textBox({ ...base, text: 'Familie' });
    expect(textBox({ ...base, text: 'Familie', size: 'large' }).width).toBeGreaterThan(plain.width);
    expect(textBox({ ...base, text: 'Familie', bold: true }).width).toBeGreaterThan(plain.width);
    const framed = textBox({ ...base, text: 'Familie', framed: true });
    expect(framed.padding).toBeGreaterThan(0);
    expect(framed.width).toBe(plain.width + 2 * framed.padding);
  });
});

describe('alignLines', () => {
  const box = textBox({ ...base, text: 'Familie', framed: true });
  it('setzt Zeilen links, mittig oder rechts in den Kasten', () => {
    expect(alignLines('left', box)).toEqual({ x: box.padding, anchor: 'start' });
    expect(alignLines('center', box)).toEqual({ x: box.width / 2, anchor: 'middle' });
    expect(alignLines('right', box)).toEqual({ x: box.width - box.padding, anchor: 'end' });
  });
});
