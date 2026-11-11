// Zoom/Pan-Mathematik. Bildschirmpunkt = Weltpunkt * scale + (x, y).

export interface View {
  x: number;
  y: number;
  scale: number;
}

export const MIN_SCALE = 0.2;
export const MAX_SCALE = 3;

const clamp = (value: number) => Math.min(MAX_SCALE, Math.max(MIN_SCALE, value));

/** Zoomt so, dass der Punkt (px, py) auf dem Bildschirm an seiner Stelle bleibt. */
export function zoomAt(view: View, factor: number, px: number, py: number): View {
  const scale = clamp(view.scale * factor);
  const k = scale / view.scale;
  return { scale, x: px - (px - view.x) * k, y: py - (py - view.y) * k };
}

export function panBy(view: View, dx: number, dy: number): View {
  return { ...view, x: view.x + dx, y: view.y + dy };
}

/**
 * Rückt einen Weltpunkt (z. B. die Mitte einer Karte) in die Fenstermitte.
 * Ist die Ansicht so weit herausgezoomt, dass man nichts lesen könnte, wird auf minScale
 * vergrößert; ein stärkerer Zoom des Nutzers bleibt erhalten.
 */
export function centerOn(
  view: View,
  point: { x: number; y: number },
  viewport: { width: number; height: number },
  minScale = 0.8,
): View {
  const scale = clamp(Math.max(view.scale, minScale));
  return {
    scale,
    x: viewport.width / 2 - point.x * scale,
    y: viewport.height / 2 - point.y * scale,
  };
}

/** Passt den ganzen Baum ins Fenster (höchstens 100 %) und zentriert ihn. */
export function fitToView(
  content: { x?: number; y?: number; width: number; height: number },
  viewport: { width: number; height: number },
  padding = 40,
): View {
  if (content.width === 0 || content.height === 0) return { x: padding, y: padding, scale: 1 };
  const scale = clamp(
    Math.min(
      (viewport.width - 2 * padding) / content.width,
      (viewport.height - 2 * padding) / content.height,
      1,
    ),
  );
  return {
    scale,
    x: (viewport.width - content.width * scale) / 2 - (content.x ?? 0) * scale,
    y: (viewport.height - content.height * scale) / 2 - (content.y ?? 0) * scale,
  };
}
