// Bild der aktuellen Ansicht (Plan 6, Schritt 6): SVG, PNG oder PDF.
//
// Vorgehen: Das sichtbare Baum-SVG wird geklont und „eigenständig“ gemacht – Farben und Schriften
// kommen in der App aus CSS (Variablen, Klassen), die eine exportierte Datei nicht kennt. Deshalb
// wird der Klon kurz unsichtbar ins Dokument gehängt, die berechneten Stile werden je Element als
// style-Attribut festgeschrieben, Fotos als data-URL eingebettet. Aus diesem SVG entstehen PNG
// (über ein Canvas) und PDF (jsPDF + svg2pdf.js, erst bei Bedarf nachgeladen).

export type ImageFormat = 'png' | 'svg' | 'pdf';

export interface Frame {
  x: number;
  y: number;
  width: number;
  height: number;
}

/** Rand in Baum-Koordinaten (px) um den Inhalt. */
const PADDING = 24;

/** Bildausschnitt: Inhalt plus Rand, auf ganze Pixel nach außen gerundet. */
export function exportFrame(box: Frame, padding = PADDING): Frame {
  const x = Math.floor(box.x - padding);
  const y = Math.floor(box.y - padding);
  return {
    x,
    y,
    width: Math.ceil(box.x + box.width + padding) - x,
    height: Math.ceil(box.y + box.height + padding) - y,
  };
}

/** PDF-Seitengröße in Punkt: eine Seite genau in Bildgröße (1 px = 0,75 pt). */
const PDF_MAX_PT = 14400; // Obergrenze des PDF-Formats je Seitenkante

export function pdfPage(frame: Frame) {
  const factor = Math.min(0.75, PDF_MAX_PT / Math.max(frame.width, frame.height));
  return {
    orientation: frame.width >= frame.height ? ('landscape' as const) : ('portrait' as const),
    width: frame.width * factor,
    height: frame.height * factor,
  };
}

/** Dateiname aus dem Ansichtsnamen – dieselbe Regel wie im Backend (_safe_name). */
export function imageFileName(viewName: string, format: ImageFormat): string {
  const cleaned = viewName.replace(/[^\p{L}\p{N}_\- ]/gu, ' ').split(/\s+/).join(' ').trim();
  return `${cleaned.slice(0, 60).trim() || 'stammbaum'}.${format}`;
}

// Was für die Darstellung zählt; Werte, die ohnehin Standard sind, lassen wir weg.
const STYLE_PROPS = [
  'fill', 'fill-opacity', 'stroke', 'stroke-width', 'stroke-dasharray', 'stroke-opacity',
  'opacity', 'font-family', 'font-size', 'font-weight', 'font-style', 'text-anchor',
  // Hochzeitsdatum: Rand hinter der Schrift – ohne paint-order deckt er sie im Bild zu.
  'paint-order', 'stroke-linejoin',
];
const NEUTRAL: Record<string, string> = {
  opacity: '1', 'fill-opacity': '1', 'stroke-opacity': '1', 'stroke-dasharray': 'none',
  'font-style': 'normal', 'paint-order': 'normal', 'stroke-linejoin': 'miter',
};

/** style-Attribut aus berechneten Werten (get = getComputedStyle(el).getPropertyValue). */
export function styleText(get: (prop: string) => string): string {
  return STYLE_PROPS.flatMap((prop) => {
    const value = get(prop).trim();
    return value && value !== NEUTRAL[prop] ? [`${prop}:${value}`] : [];
  }).join(';');
}

// Nur Bedienelemente und Zustände der App – gehören nicht ins Bild.
export const EXPORT_REMOVE = '.toggle, .warn, .research, .band, .text-hit:not(.framed), title';
const STATE_CLASSES = ['dimmed', 'selected', 'marked', 'flash', 'hl-up', 'hl-down', 'focused'];

async function toDataUrl(url: string): Promise<string> {
  const blob = await (await fetch(url)).blob();
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result as string);
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(blob);
  });
}

/** Eigenständiges SVG der ganzen Ansicht (ohne Fokus, Markierung, Schalter). */
export async function buildExportSvg(svg: SVGSVGElement): Promise<{ svg: SVGSVGElement; frame: Frame }> {
  const clone = svg.cloneNode(true) as SVGSVGElement;
  clone.querySelectorAll(EXPORT_REMOVE).forEach((el) => el.remove());
  for (const el of [clone, ...clone.querySelectorAll('*')]) el.classList.remove(...STATE_CLASSES);
  const content = clone.querySelector(':scope > g') as SVGGElement;
  content.removeAttribute('transform'); // Zoom/Verschiebung der Ansicht spielen keine Rolle

  // Kurz unsichtbar einhängen: erst dann gibt es berechnete Stile und eine Bounding-Box.
  // Neu eingefügte Elemente starten ohne CSS-Übergang – blasse Karten sind sofort wieder kräftig.
  Object.assign(clone.style, { position: 'absolute', left: '-100000px', visibility: 'hidden' });
  svg.parentElement!.appendChild(clone);
  let frame: Frame;
  try {
    frame = exportFrame(content.getBBox());
    for (const el of [clone, ...clone.querySelectorAll('*')]) {
      const css = getComputedStyle(el);
      const style = styleText((p) => css.getPropertyValue(p));
      if (style) el.setAttribute('style', style);
      else el.removeAttribute('style');
    }
  } finally {
    clone.remove();
  }

  for (const attr of ['class', 'role', 'aria-label', 'tabindex']) {
    for (const el of [clone, ...clone.querySelectorAll(`[${attr}]`)]) el.removeAttribute(attr);
  }
  clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
  clone.setAttribute('viewBox', `${frame.x} ${frame.y} ${frame.width} ${frame.height}`);
  clone.setAttribute('width', String(frame.width));
  clone.setAttribute('height', String(frame.height));

  const bg = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
  for (const [k, v] of Object.entries(frame)) bg.setAttribute(k, String(v));
  bg.setAttribute('fill', getComputedStyle(document.documentElement).getPropertyValue('--bg').trim() || '#fff');
  clone.insertBefore(bg, clone.firstChild);

  await Promise.all(
    [...clone.querySelectorAll('image')].map(async (img) => {
      const href = img.getAttribute('href');
      if (href && !href.startsWith('data:')) img.setAttribute('href', await toDataUrl(href));
    }),
  );
  return { svg: clone, frame };
}

function svgBlob(svg: SVGSVGElement): Blob {
  return new Blob([new XMLSerializer().serializeToString(svg)], { type: 'image/svg+xml' });
}

/** Doppelte Auflösung für scharfe Ausdrucke – begrenzt, weil Browser-Canvas nicht beliebig groß sein darf. */
function pngScale(frame: Frame): number {
  return Math.min(2, 16000 / Math.max(frame.width, frame.height), Math.sqrt(100e6 / (frame.width * frame.height)));
}

async function pngBlob(svg: SVGSVGElement, frame: Frame): Promise<Blob> {
  const url = URL.createObjectURL(svgBlob(svg));
  try {
    const img = new Image();
    img.src = url;
    await img.decode();
    const scale = pngScale(frame);
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(frame.width * scale);
    canvas.height = Math.round(frame.height * scale);
    canvas.getContext('2d')!.drawImage(img, 0, 0, canvas.width, canvas.height);
    return await new Promise((resolve, reject) =>
      canvas.toBlob((b) => (b ? resolve(b) : reject(new Error('PNG konnte nicht erzeugt werden.'))), 'image/png'),
    );
  } finally {
    URL.revokeObjectURL(url);
  }
}

async function pdfBlob(svg: SVGSVGElement, frame: Frame): Promise<Blob> {
  // Erst hier laden: die PDF-Bibliotheken sind groß und werden selten gebraucht.
  const [{ jsPDF }, { svg2pdf }] = await Promise.all([import('jspdf'), import('svg2pdf.js')]);
  const page = pdfPage(frame);
  const doc = new jsPDF({ orientation: page.orientation, unit: 'pt', format: [page.width, page.height] });
  await svg2pdf(svg, doc, { x: 0, y: 0, width: page.width, height: page.height });
  return doc.output('blob');
}

/** Bild der Ansicht im gewünschten Format. */
export async function renderImage(source: SVGSVGElement, format: ImageFormat): Promise<Blob> {
  const { svg, frame } = await buildExportSvg(source);
  if (format === 'svg') return svgBlob(svg);
  return format === 'png' ? pngBlob(svg, frame) : pdfBlob(svg, frame);
}
