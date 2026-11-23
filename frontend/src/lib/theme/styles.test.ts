import schemas from '../../../../backend/stammbaum/schemas.py?raw';
import { describe, expect, it } from 'vitest';
import {
  cssVars,
  DEFAULT_APPEARANCE,
  DEFAULT_COLORS,
  isCustom,
  resetStyle,
  resolveColors,
  showsResearch,
  SLOT_IDS,
  STYLES,
  withColor,
} from './styles';

describe('Darstellungen und Farben', () => {
  it('liefert ohne Abweichungen die Standardfarben', () => {
    expect(resolveColors(DEFAULT_APPEARANCE, 'classic')).toEqual(DEFAULT_COLORS.classic);
    expect(resolveColors({ colors: {} }, 'branches')).toEqual(DEFAULT_COLORS.branches);
  });

  it('überlagert Standardfarben mit Abweichungen der gewählten Darstellung', () => {
    const appearance = {
      colors: { branches: { edge: '#000000' }, classic: { text: '#111111' } },
    };
    const colors = resolveColors(appearance, 'branches');
    expect(colors.edge).toBe('#000000');
    expect(colors.text).toBe(DEFAULT_COLORS.branches.text);
  });

  it('übersetzt Farben in CSS-Variablen', () => {
    const vars = cssVars(DEFAULT_COLORS.classic);
    expect(vars['--bg']).toBe('#f6f4ef');
    expect(vars['--edge']).toBe('#8a8170');
    expect(Object.keys(vars)).toHaveLength(SLOT_IDS.length);
  });

  it('merkt eine geänderte Farbe nur als Abweichung', () => {
    const changed = withColor(DEFAULT_APPEARANCE, 'classic', 'edge', '#AABBCC');
    expect(changed.colors).toEqual({ classic: { edge: '#aabbcc' } });
    expect(isCustom(changed, 'classic', 'edge')).toBe(true);
    expect(isCustom(changed, 'classic', 'text')).toBe(false);
  });

  it('entfernt die Abweichung, wenn wieder die Standardfarbe gewählt wird', () => {
    const changed = withColor(DEFAULT_APPEARANCE, 'classic', 'edge', '#000000');
    const back = withColor(changed, 'classic', 'edge', DEFAULT_COLORS.classic.edge);
    expect(back.colors).toEqual({});
  });

  it('setzt nur die gewählte Darstellung zurück', () => {
    let appearance = withColor(DEFAULT_APPEARANCE, 'classic', 'edge', '#000000');
    appearance = withColor(appearance, 'branches', 'edge', '#000000');
    expect(resetStyle(appearance, 'branches').colors).toEqual({
      classic: { edge: '#000000' },
    });
  });

  it('nutzt dieselben Darstellungen und Farbfelder wie das Backend', () => {
    const literal = (name: string) =>
      [
        ...(new RegExp(`${name} = Literal\\[([^\\]]*)\\]`).exec(schemas)?.[1] ?? '').matchAll(
          /"(\w+)"/g,
        ),
      ].map((m) => m[1]);
    expect(literal('StyleId')).toEqual([...STYLES]);
    expect(literal('ColorSlot')).toEqual(SLOT_IDS);
  });
});

describe('showsResearch (Plan 20)', () => {
  it('Standard an, ältere Werte ohne Feld ebenfalls an', () => {
    expect(showsResearch(DEFAULT_APPEARANCE)).toBe(true);
    expect(showsResearch({ colors: {} })).toBe(true);
    expect(showsResearch({ colors: {}, show_research: false })).toBe(false);
  });

  it('Farbänderungen lassen den Schalter stehen', () => {
    const off = { ...DEFAULT_APPEARANCE, show_research: false };
    expect(withColor(off, 'classic', 'edge', '#123456').show_research).toBe(false);
    expect(resetStyle(off, 'classic').show_research).toBe(false);
  });
});
