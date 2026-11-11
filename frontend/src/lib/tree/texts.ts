// Freie Texte (Plan 6, Schritt 3): Schriftgrößen und die ungefähre Größe des Textkastens.
// SVG kann Text vor dem Zeichnen nicht messen – für Rahmen und Abstände reicht eine Schätzung.
import type { TextInput } from '../types';

export const TEXT_SIZES = { small: 14, medium: 20, large: 32 } as const;
export const LINE_HEIGHT = 1.3;
/** Innenabstand des Rahmens (px bei Schriftgröße „Mittel“, skaliert mit der Größe). */
const PADDING = 0.5;
/** Mittlere Zeichenbreite im Verhältnis zur Schriftgröße (Systemschrift, grob). */
const CHAR_WIDTH = 0.55;

export interface TextBox {
  lines: string[];
  fontSize: number;
  /** Abstand der Textkante vom Kasten (0 ohne Rahmen). */
  padding: number;
  width: number;
  height: number;
}

export function textBox(t: Pick<TextInput, 'text' | 'size' | 'bold' | 'framed'>): TextBox {
  const lines = t.text.split('\n');
  const fontSize = TEXT_SIZES[t.size];
  const padding = t.framed ? Math.round(fontSize * PADDING) : 0;
  const longest = Math.max(...lines.map((l) => l.length));
  const charWidth = fontSize * (CHAR_WIDTH + (t.bold ? 0.05 : 0));
  return {
    lines,
    fontSize,
    padding,
    width: Math.ceil(longest * charWidth) + 2 * padding,
    height: Math.ceil(lines.length * fontSize * LINE_HEIGHT) + 2 * padding,
  };
}

export const NEW_TEXT: Omit<TextInput, 'x' | 'y'> = {
  text: 'Neuer Text',
  size: 'medium',
  bold: false,
  italic: false,
  color: null,
  framed: false,
  align: 'left',
};

/** x-Position und text-anchor der Zeilen je Ausrichtung (innerhalb des Kastens). */
export function alignLines(align: TextInput['align'], box: TextBox) {
  if (align === 'center') return { x: box.width / 2, anchor: 'middle' };
  if (align === 'right') return { x: box.width - box.padding, anchor: 'end' };
  return { x: box.padding, anchor: 'start' };
}
