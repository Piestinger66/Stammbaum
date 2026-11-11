import schemas from '../../../../backend/stammbaum/schemas.py?raw';
import { describe, expect, it } from 'vitest';
import {
  cssVars,
  DEFAULT_APPEARANCE,
  DEFAULT_COLORS,
  isCustom,
  resetStyle,
  resolveColors,
  SLOT_IDS,
  STYLES,
  withColor,
} from './styles';

describe('Darstellungen und Farben', () => {
  it('liefert ohne Abweichungen die Standardfarben', () => {
    expect(resolveColors(DEFAULT_APPEARANCE)).toEqual(DEFAULT_COLORS.classic);
    expect(resolveColors({ style: 'branches', colors: {} })).toEqual(DEFAULT_COLORS.branches);
  });

  it('überlagert Standardfarben mit Abweichungen der gewählten Darstellung', () => {
    const appearance = {
      style: 'branches' as const,
      colors: { branches: { edge: '#000000' }, classic: { text: '#111111' } },
    };
    const colors = resolveColors(appearance);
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
