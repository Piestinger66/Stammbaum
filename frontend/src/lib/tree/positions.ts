// Gespeicherte Kartenpositionen einer Ansicht (Plan 5). ELK rechnet nur noch beim ersten Anzeigen
// und bei „Neu anordnen“; sonst bleibt jede Karte, wo sie ist. Neue Personen bekommen einen
// freien Platz neben einem Verwandten, Familien-Knotenpunkte werden aus den Partnern berechnet.
import type { StyleLayout } from '../theme/styles';
import type { Tree } from '../types';
import { cardHeight, maxCardHeight } from './cardContent';
import { CARD_H, CARD_W, EMPTY_LAYOUT, JUNCTION, MARGIN, type FamilyNode, type Layout } from './layout';

/** Position einer Karte (linke obere Ecke) und ihre Generation (steuert die Astbreite). */
export interface Pos {
  x: number;
  y: number;
  generation: number;
}
export type Positions = Map<number, Pos>;

/** Raster, auf dem verschobene und neu platzierte Karten einrasten. */
export const GRID = 10;
/** Waagerechter Abstand zwischen Karten – wie bei ELK (elk.spacing.nodeNode). */
export const GAP = 30;

export const snap = (value: number, grid = GRID) => Math.round(value / grid) * grid;

/**
 * Abstand zweier Generationen (Oberkante zu Oberkante) – wie ELK sie anordnet. `cardH` ist die
 * Höhe der höchsten Karte im Baum (Plan 17).
 */
export const rowStep = (style: StyleLayout, cardH = CARD_H) =>
  cardH + 2 * style.layerSpacing + JUNCTION;

/** Abstand Karte ↔ Knotenpunkt: genau zwischen zwei Generationen. */
const junctionOffset = (style: StyleLayout) => style.layerSpacing + JUNCTION / 2;

/** Liste aus der API (`person_id`, …) ↔ Positions. */
export const toPositions = (list: (Pos & { person_id: number })[]): Positions =>
  new Map(list.map(({ person_id, x, y, generation }) => [person_id, { x, y, generation }]));

export const toList = (positions: Positions) =>
  [...positions].map(([person_id, p]) => ({ person_id, ...p }));

/** `base` mit den Einträgen aus `changes` überschrieben (neue Map). */
export const merge = (base: Positions, changes: Positions): Positions =>
  new Map([...base, ...changes]);

export function fromLayout(layout: Layout): Positions {
  return new Map(layout.persons.map((n) => [n.id, { x: n.x, y: n.y, generation: n.generation }]));
}

/** Höhe je Person (Plan 17) – für Überlappung und Kanten. */
type Heights = Map<number, number>;
const heightsOf = (tree: Tree): Heights => new Map(tree.persons.map((p) => [p.id, cardHeight(p)]));

/** Zwei Karten (linke obere Ecke + Höhe) überdecken sich. */
const overlaps = (a: { x: number; y: number; h: number }, b: { x: number; y: number; h: number }) =>
  Math.abs(a.x - b.x) < CARD_W && a.y < b.y + b.h && b.y < a.y + a.h;

const center = (p: Pos) => p.x + CARD_W / 2;
const mean = (values: number[]) => values.reduce((s, v) => s + v, 0) / values.length;

/** Platz neben einem Verwandten, der schon eine Position hat – oder null. */
function nearRelative(tree: Tree, id: number, all: Positions, style: StyleLayout): Pos | null {
  // Kinder liegen bei Klassisch unter den Eltern, bei Ästen darüber.
  const down = style.direction === 'DOWN' ? 1 : -1;
  const step = rowStep(style, maxCardHeight(tree.persons));

  // 1. Partner
  for (const f of tree.families) {
    const other =
      f.partner1_id === id ? f.partner2_id : f.partner2_id === id ? f.partner1_id : null;
    const p = other === null ? undefined : all.get(other);
    if (p) return { x: p.x + CARD_W + GAP, y: p.y, generation: p.generation };
  }
  // 2. Eltern
  for (const f of tree.families) {
    if (!f.children.some((c) => c.child_id === id)) continue;
    const parents = [f.partner1_id, f.partner2_id]
      .map((pid) => (pid === null ? undefined : all.get(pid)))
      .filter((p): p is Pos => p !== undefined);
    if (parents.length === 0) continue;
    const y = down > 0 ? Math.max(...parents.map((p) => p.y)) : Math.min(...parents.map((p) => p.y));
    return {
      x: mean(parents.map(center)) - CARD_W / 2,
      y: y + down * step,
      generation: Math.max(...parents.map((p) => p.generation)) + 1,
    };
  }
  // 3. Kinder
  for (const f of tree.families) {
    if (f.partner1_id !== id && f.partner2_id !== id) continue;
    const child = f.children.map((c) => all.get(c.child_id)).find((p) => p !== undefined);
    if (child) return { x: child.x, y: child.y - down * step, generation: child.generation - 1 };
  }
  return null;
}

/** Rechts neben allem in der obersten Reihe – für Personen ohne platzierte Verwandte. */
function besideEverything(all: Positions): Pos {
  if (all.size === 0) return { x: MARGIN, y: MARGIN, generation: 0 };
  const values = [...all.values()];
  return {
    x: Math.max(...values.map((p) => p.x + CARD_W)) + GAP,
    y: Math.min(...values.map((p) => p.y)),
    generation: 0,
  };
}

/**
 * Nächster freier Platz in derselben Reihe, auf dem Raster: abwechselnd rechts und links vom
 * Wunschplatz (rechts zuerst), damit die Karte nahe beim Verwandten bleibt.
 */
function free(candidate: Pos, h: number, all: Positions, heights: Heights): Pos {
  const base = { ...candidate, x: snap(candidate.x), y: snap(candidate.y) };
  const others = [...all].map(([id, o]) => ({ ...o, h: heights.get(id) ?? CARD_H }));
  const isFree = (x: number) => !others.some((o) => overlaps({ x, y: base.y, h }, o));
  const step = CARD_W + GAP;
  for (let i = 0; ; i++) {
    for (const x of i === 0 ? [base.x] : [base.x + i * step, base.x - i * step]) {
      if (isFree(x)) return { ...base, x };
    }
  }
}

/**
 * Positionen für Personen, die noch keine haben (z. B. gerade angelegt). Liefert nur die neuen.
 * Personen, deren Verwandte ebenfalls neu sind, kommen in einer späteren Runde dran.
 */
export function placeMissing(tree: Tree, positions: Positions, style: StyleLayout): Positions {
  const all: Positions = new Map(positions);
  const placed: Positions = new Map();
  const heights = heightsOf(tree);
  const heightOf = (id: number) => heights.get(id) ?? CARD_H;
  let missing = tree.persons.map((p) => p.id).filter((id) => !all.has(id)).sort((a, b) => a - b);

  while (missing.length > 0) {
    const rest: number[] = [];
    for (const id of missing) {
      const near = nearRelative(tree, id, all, style);
      if (near === null) {
        rest.push(id);
        continue;
      }
      const pos = free(near, heightOf(id), all, heights);
      all.set(id, pos);
      placed.set(id, pos);
    }
    if (rest.length === missing.length) {
      // Niemand kam weiter: den Ersten ohne Verwandte an den Rand setzen, dann erneut versuchen.
      const id = rest.shift()!;
      const pos = free(besideEverything(all), heightOf(id), all, heights);
      all.set(id, pos);
      placed.set(id, pos);
    }
    missing = rest;
  }
  return placed;
}

/** Layout für die Zeichenfläche: sichtbare Personen mit Position plus berechnete Knotenpunkte. */
export function buildLayout(tree: Tree, positions: Positions, style: StyleLayout): Layout {
  const persons = tree.persons
    .filter((p) => positions.has(p.id))
    .map((p) => ({ id: p.id, ...positions.get(p.id)!, h: cardHeight(p) }));
  if (persons.length === 0) return EMPTY_LAYOUT;

  const byId = new Map(persons.map((p) => [p.id, p]));
  const offset = junctionOffset(style);
  const down = style.direction === 'DOWN';
  const families: FamilyNode[] = [];
  for (const f of tree.families) {
    const partners = [f.partner1_id, f.partner2_id]
      .map((id) => (id === null ? undefined : byId.get(id)))
      .filter((p) => p !== undefined);
    const children = f.children.map((c) => byId.get(c.child_id)).filter((p) => p !== undefined);
    if (partners.length > 0) {
      // Senkrecht in die Mitte zwischen Eltern und Kindern – so bleibt der Knotenpunkt auch
      // nach dem Verschieben zwischen den Generationen. Ohne Kinder: fester Abstand.
      const edge = down
        ? Math.max(...partners.map((p) => p.y + p.h))
        : Math.min(...partners.map((p) => p.y));
      const childEdge = down
        ? Math.min(...children.map((p) => p.y))
        : Math.max(...children.map((p) => p.y + p.h));
      const between = down ? childEdge > edge : childEdge < edge;
      families.push({
        id: f.id,
        x: mean(partners.map(center)),
        y: children.length > 0 && between ? (edge + childEdge) / 2 : edge + (down ? offset : -offset),
      });
      continue;
    }
    // Kein Partner sichtbar (unbekannt oder ausgeblendet): Knotenpunkt an die Kinder hängen.
    if (children.length === 0) continue;
    families.push({
      id: f.id,
      x: mean(children.map(center)),
      y: down
        ? Math.min(...children.map((p) => p.y)) - offset
        : Math.max(...children.map((p) => p.y + p.h)) + offset,
    });
  }

  const xs = [...persons.flatMap((p) => [p.x, p.x + CARD_W]), ...families.map((f) => f.x)];
  const ys = [...persons.flatMap((p) => [p.y, p.y + p.h]), ...families.map((f) => f.y)];
  const x = Math.min(...xs) - MARGIN;
  const y = Math.min(...ys) - MARGIN;
  return {
    persons,
    families,
    x,
    y,
    width: Math.max(...xs) + MARGIN - x,
    height: Math.max(...ys) + MARGIN - y,
  };
}

/**
 * Senkrecht spiegeln (Klassisch ↔ Äste): oben wird unten, die oberste Reihe bleibt auf ihrer
 * Höhe. `factor` streckt die senkrechten Abstände, weil Äste mehr Ebenenabstand brauchen
 * (Verhältnis der `rowStep`-Werte beider Darstellungen).
 */
export function flip(positions: Positions, factor = 1): Positions {
  const ys = [...positions.values()].map((p) => p.y);
  const top = Math.min(...ys);
  const bottom = Math.max(...ys);
  return new Map(
    [...positions].map(([id, p]) => [id, { ...p, y: snap(top + (bottom - p.y) * factor) }]),
  );
}
