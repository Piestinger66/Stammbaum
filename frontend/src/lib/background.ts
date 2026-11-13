// Hintergrundbild der Ansicht – was tatsächlich gezeichnet (und damit auch exportiert) wird.
import type { View } from './types';

/**
 * Bild und Deckkraft der Ansicht, oder null, wenn keins da ist oder es vorübergehend
 * ausgeblendet wurde (Schalter im Panel „Darstellung“, wird nicht gespeichert).
 */
export function visibleBackground(
  view: Pick<View, 'background_url' | 'background_opacity'> | undefined,
  shown: boolean,
): { url: string; opacity: number } | null {
  if (!shown || !view?.background_url) return null;
  return { url: view.background_url, opacity: view.background_opacity };
}
