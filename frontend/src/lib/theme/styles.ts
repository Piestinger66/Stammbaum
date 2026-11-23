// Darstellungen und Farben (Entscheidung Plan 4): Jede Darstellung legt Form und Layout-Richtung
// fest und bringt Standardfarben mit. Gespeichert werden nur die Abweichungen vom Standard –
// so wirken spätere Änderungen an den Standardfarben auch für bestehende Einstellungen.
// Felder und Darstellungen müssen mit backend/stammbaum/schemas.py übereinstimmen (Test).

export const STYLES = ['classic', 'branches'] as const;
export type StyleId = (typeof STYLES)[number];

/** Farbfeld → CSS-Variable, die Karten, Linien und Oberfläche verwenden (app.css). */
export const COLOR_SLOTS = {
  background: '--bg',
  card: '--card-fill',
  cardMale: '--card-male',
  cardFemale: '--card-female',
  cardStroke: '--card-stroke',
  edge: '--edge',
  selected: '--selected',
  text: '--text',
} as const;
export type ColorSlot = keyof typeof COLOR_SLOTS;
export const SLOT_IDS = Object.keys(COLOR_SLOTS) as ColorSlot[];

export type Colors = Record<ColorSlot, string>;

/** Farben je Darstellung (nur Abweichungen). Welche Darstellung gilt, legt die Ansicht fest. */
export interface Appearance {
  colors: Partial<Record<StyleId, Partial<Colors>>>;
  /** Kartenzeichen „🔍 n“ für offene Rechercheaufgaben (Plan 20); fehlt → an. */
  show_research?: boolean;
}

export const DEFAULT_APPEARANCE: Appearance = { colors: {}, show_research: true };

/** Kartenzeichen für Rechercheaufgaben zeigen? Ältere Werte ohne das Feld: ja. */
export const showsResearch = (appearance: Appearance): boolean =>
  appearance.show_research !== false;

export const DEFAULT_COLORS: Record<StyleId, Colors> = {
  // Die bisherigen Werte aus app.css.
  classic: {
    background: '#f6f4ef',
    card: '#ffffff',
    cardMale: '#e8eef6',
    cardFemale: '#f6e9ee',
    cardStroke: '#9a8f7a',
    edge: '#8a8170',
    selected: '#2f6f5e',
    text: '#2b2b2b',
  },
  // Rinde und Laub: braune Äste, heller Pergamentgrund. Männlich = frisches Grün,
  // weiblich = Herbstgelb – zwei Grüntöne waren auf einen Blick nicht zu unterscheiden.
  branches: {
    background: '#f4f0e2',
    card: '#eef3e2',
    cardMale: '#dcebc9',
    cardFemale: '#f5e3b3',
    cardStroke: '#6b8f47',
    edge: '#6b4a2f',
    selected: '#b5651d',
    text: '#2f2a1f',
  },
};

/** Richtung, in die der Baum wächst: DOWN = Älteste oben, UP = Älteste unten (Stamm). */
export type Direction = 'DOWN' | 'UP';

/** Layout je Darstellung. */
export interface StyleLayout {
  direction: Direction;
  /** Abstand zwischen den Ebenen (Personen ↔ Knotenpunkte) in px. */
  layerSpacing: number;
}
export const STYLE_LAYOUT: Record<StyleId, StyleLayout> = {
  classic: { direction: 'DOWN', layerSpacing: 40 },
  // Mehr Abstand, damit die Äste Raum zum Schwingen haben – bei 40 px liefen lange Äste
  // fast waagerecht als Balken unter den Karten durch.
  branches: { direction: 'UP', layerSpacing: 80 },
};

/** Vollständiger Farbsatz einer Darstellung: Standard plus gespeicherte Abweichungen. */
export function resolveColors(appearance: Appearance, style: StyleId): Colors {
  return { ...DEFAULT_COLORS[style], ...appearance.colors[style] };
}

/** CSS-Variablen für einen Farbsatz, z. B. `{ '--bg': '#f6f4ef', … }`. */
export function cssVars(colors: Colors): Record<string, string> {
  return Object.fromEntries(SLOT_IDS.map((slot) => [COLOR_SLOTS[slot], colors[slot]]));
}

/** Setzt eine Farbe. Entspricht sie dem Standard, wird die Abweichung entfernt. */
export function withColor(
  appearance: Appearance,
  style: StyleId,
  slot: ColorSlot,
  color: string,
): Appearance {
  const value = color.toLowerCase();
  const slots = { ...appearance.colors[style] };
  if (value === DEFAULT_COLORS[style][slot]) delete slots[slot];
  else slots[slot] = value;
  const colors = { ...appearance.colors, [style]: slots };
  if (Object.keys(slots).length === 0) delete colors[style];
  return { ...appearance, colors };
}

/** Alle Farben einer Darstellung auf Standard zurücksetzen. */
export function resetStyle(appearance: Appearance, style: StyleId): Appearance {
  const colors = { ...appearance.colors };
  delete colors[style];
  return { ...appearance, colors };
}

/** Hat das Farbfeld einen vom Standard abweichenden Wert? */
export const isCustom = (appearance: Appearance, style: StyleId, slot: ColorSlot): boolean =>
  appearance.colors[style]?.[slot] !== undefined;
