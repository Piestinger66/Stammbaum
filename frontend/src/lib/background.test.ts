import { describe, expect, it } from 'vitest';
import { visibleBackground } from './background';

describe('visibleBackground', () => {
  const view = { background_url: '/api/views/1/background?v=1', background_opacity: 0.4 };

  it('liefert Bild und Deckkraft, wenn es angezeigt werden soll', () => {
    expect(visibleBackground(view, true)).toEqual({ url: view.background_url, opacity: 0.4 });
  });

  it('liefert nichts, wenn es vorübergehend ausgeblendet ist', () => {
    expect(visibleBackground(view, false)).toBeNull();
  });

  it('liefert nichts ohne Bild oder ohne Ansicht', () => {
    expect(visibleBackground({ ...view, background_url: null }, true)).toBeNull();
    expect(visibleBackground(undefined, true)).toBeNull();
  });
});
