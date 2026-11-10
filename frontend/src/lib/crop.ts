// Mathematik für den quadratischen Bildausschnitt (Vorschaubild auf der Karte).
// Alle Werte in Pixeln des Originalfotos; die Umrechnung auf die Bildschirmgröße macht
// die Komponente mit einem einzigen Faktor.
import type { Crop } from './types';

/** Gleicher Wert wie im Backend (services/photos.py). */
export const MIN_CROP = 32;

/** Startausschnitt wie im Backend: 2/3 der kürzeren Seite, mittig, oben mit 10 % Abstand. */
export function defaultCrop(width: number, height: number): Crop {
  const size = Math.round((Math.min(width, height) * 2) / 3);
  return {
    left: Math.floor((width - size) / 2),
    top: Math.min(Math.round(height * 0.1), height - size),
    size,
  };
}

/** Ganzzahlig, mindestens MIN_CROP, höchstens die kürzere Bildseite, vollständig im Bild. */
export function clampCrop(crop: Crop, width: number, height: number): Crop {
  const maxSize = Math.min(width, height);
  const size = Math.round(Math.min(maxSize, Math.max(Math.min(MIN_CROP, maxSize), crop.size)));
  const clamp = (value: number, max: number) => Math.round(Math.min(max, Math.max(0, value)));
  return { left: clamp(crop.left, width - size), top: clamp(crop.top, height - size), size };
}

export function moveCrop(crop: Crop, dx: number, dy: number, width: number, height: number) {
  return clampCrop({ ...crop, left: crop.left + dx, top: crop.top + dy }, width, height);
}

/** Größe ändern und dabei den Mittelpunkt halten (fühlt sich beim Zoomen natürlich an). */
export function resizeCrop(crop: Crop, size: number, width: number, height: number): Crop {
  const cx = crop.left + crop.size / 2;
  const cy = crop.top + crop.size / 2;
  return clampCrop({ left: cx - size / 2, top: cy - size / 2, size }, width, height);
}

/**
 * CSS für eine Vorschau mit Kantenlänge `box`: das Originalbild als Hintergrund,
 * so skaliert und verschoben, dass genau der Ausschnitt sichtbar ist.
 */
export function previewStyle(crop: Crop, width: number, height: number, box: number): string {
  const k = box / crop.size;
  return [
    `background-size: ${width * k}px ${height * k}px`,
    `background-position: ${-crop.left * k}px ${-crop.top * k}px`,
  ].join('; ');
}
