// Rechtwinklige Verbindungslinien: Partner → Knotenpunkt → Kinder.
// Funktioniert mit jedem Layout, das Personen und Knotenpunkte positioniert.
import type { Tree } from '../types';
import { CARD_W, nodeH, type Layout } from './layout';

export interface EdgePath {
  key: string;
  kind: 'partner' | 'child';
  d: string;
  /** Linienbreite; fehlt sie, gilt die Standardbreite der Darstellung. */
  width?: number;
}

/** Bis zu diesem Versatz (px) läuft eine Kindlinie gerade statt mit Stufe (= 1 Rasterschritt). */
const STRAIGHT_TOLERANCE = 10;

export function familyPaths(tree: Tree, layout: Layout): EdgePath[] {
  const nodes = new Map(layout.persons.map((n) => [n.id, n]));
  const junctions = new Map(layout.families.map((j) => [j.id, j]));
  const paths: EdgePath[] = [];
  const buses: Bus[] = [];

  for (const family of tree.families) {
    const j = junctions.get(family.id);
    if (!j) continue;
    for (const partnerId of [family.partner1_id, family.partner2_id]) {
      const p = partnerId === null ? undefined : nodes.get(partnerId);
      if (!p) continue;
      const px = p.x + CARD_W / 2;
      paths.push({
        key: `${family.id}-p${partnerId}`,
        kind: 'partner',
        d: `M ${px} ${p.y + nodeH(p)} V ${j.y} H ${j.x}`,
      });
    }
    // Kinder je Reihe sammeln: Kinder einer Familie in derselben Reihe teilen eine waagerechte Linie.
    const rows = new Map<number, Bus>();
    for (const { child_id } of family.children) {
      const c = nodes.get(child_id);
      if (!c) continue;
      const cx = c.x + CARD_W / 2;
      const key = `${family.id}-c${child_id}`;
      // Liegt das Kind nur knapp neben dem Knotenpunkt (Raster vs. Mitte der Eltern), gerade
      // hinunter – sonst entsteht eine sichtbare Mini-Stufe. Der Versatz an der Karte fällt nicht auf.
      if (Math.abs(cx - j.x) < STRAIGHT_TOLERANCE) {
        paths.push({ key, kind: 'child', d: `M ${j.x} ${j.y} V ${c.y}` });
        continue;
      }
      let bus = rows.get(c.y);
      if (!bus) {
        bus = { j, childY: c.y, base: j.y + (c.y - j.y) / 2, min: j.x, max: j.x, children: [] };
        rows.set(c.y, bus);
        buses.push(bus);
      }
      bus.children.push({ key, cx });
      bus.min = Math.min(bus.min, cx);
      bus.max = Math.max(bus.max, cx);
    }
  }

  assignLanes(buses);
  for (const bus of buses) {
    const y = busHeight(bus);
    for (const { key, cx } of bus.children) {
      const x = dropPoint(bus, cx, layout.families);
      paths.push({ key, kind: 'child', d: `M ${bus.j.x} ${bus.j.y} V ${y} H ${x} V ${bus.childY}` });
    }
  }
  return paths;
}

/** Wie weit ein Kind-Anschluss neben einen fremden Knotenpunkt rückt (px). */
const DROP_SHIFT = 30;

/**
 * Anschlusspunkt an der Kinderkarte (normal: Mitte). Liegt genau darüber der Knotenpunkt einer
 * anderen Familie derselben Reihe, gingen dessen Linie und der Anschluss nahtlos ineinander über –
 * es sähe aus, als gehöre das Kind zu dieser Familie. Dann rückt der Anschluss zur eigenen Familie.
 */
function dropPoint(bus: Bus, cx: number, junctions: { x: number; y: number }[]): number {
  const blocked = junctions.some(
    (o) => o !== bus.j && Math.abs(o.y - bus.j.y) < 1 && Math.abs(o.x - cx) < STRAIGHT_TOLERANCE,
  );
  if (!blocked) return cx;
  return cx + Math.sign(bus.j.x - cx) * DROP_SHIFT;
}

/** Waagerechte Linie einer Familie zu ihren Kindern in einer Reihe. */
interface Bus {
  j: { x: number; y: number };
  childY: number;
  /** Höhe ohne Ausweichen: Mitte zwischen Knotenpunkt und Kindern. */
  base: number;
  min: number;
  max: number;
  children: { key: string; cx: number }[];
  /** Spur und Spurenzahl in ihrer Gruppe (nur bei Überlappung > 1). */
  lane?: number;
  lanes?: number;
  gap?: number;
}

/** Abstand zwischen zwei ausweichenden Linien und Mindestabstand zu Knotenpunkt/Karte (px). */
const LANE_GAP = 8;
const LANE_CLEARANCE = 6;

/**
 * Überlappen sich die waagerechten Linien mehrerer Familien auf derselben Höhe, bekommt jede eine
 * eigene Spur – sonst sieht es aus, als hinge ein Kind an der falschen Familie. Die Spuren liegen
 * symmetrisch um die Mitte und bleiben zwischen Knotenpunkt und Karten.
 */
function assignLanes(buses: Bus[]) {
  const groups = new Map<number, Bus[]>();
  for (const bus of buses) {
    const key = Math.round(bus.base);
    groups.set(key, [...(groups.get(key) ?? []), bus]);
  }
  for (const group of groups.values()) {
    group.sort((a, b) => a.min - b.min || a.max - b.max);
    // Nur Linien, die sich (über Ketten) überlappen, weichen einander aus – andere bleiben mittig.
    let cluster: Bus[] = [];
    let clusterEnd = -Infinity;
    for (const bus of group) {
      if (bus.min > clusterEnd + LANE_CLEARANCE) {
        spreadCluster(cluster);
        cluster = [];
      }
      cluster.push(bus);
      clusterEnd = Math.max(clusterEnd, bus.max);
    }
    spreadCluster(cluster);
  }
}

function spreadCluster(cluster: Bus[]) {
  const laneEnds: number[] = []; // rechtes Ende der letzten Linie je Spur
  for (const bus of cluster) {
    let lane = laneEnds.findIndex((end) => end < bus.min - LANE_CLEARANCE);
    if (lane === -1) lane = laneEnds.length;
    laneEnds[lane] = bus.max;
    bus.lane = lane;
  }
  const lanes = laneEnds.length;
  if (lanes < 2) return;
  // Platz: halber Abstand Knotenpunkt ↔ Karten, abzüglich Mindestabstand – für alle im Cluster.
  const room = Math.min(...cluster.map((b) => Math.abs(b.childY - b.j.y) / 2 - LANE_CLEARANCE));
  const gap = Math.max(0, Math.min(LANE_GAP, (2 * room) / (lanes - 1)));
  for (const bus of cluster) Object.assign(bus, { lanes, gap });
}

function busHeight(bus: Bus): number {
  if (!bus.lanes || bus.lane === undefined) return bus.base;
  const direction = Math.sign(bus.childY - bus.j.y) || 1;
  return bus.base + direction * (bus.lane - (bus.lanes - 1) / 2) * (bus.gap ?? 0);
}

/** Astbreite: an der ältesten Generation am dicksten, nach oben dünner, nie unter 2 px. */
export function branchWidth(generation: number): number {
  return Math.max(2, 10 - 2.5 * generation);
}

/** Geschwungene Linie (kubische Bezier-Kurve), senkrecht an beiden Enden. */
function curve(x1: number, y1: number, x2: number, y2: number): string {
  const mid = (y1 + y2) / 2;
  return `M ${x1} ${y1} C ${x1} ${mid} ${x2} ${mid} ${x2} ${y2}`;
}

/** Ankerpunkt einer Karte: Mitte der Kante, die zum Knotenpunkt zeigt. */
function anchor(node: { x: number; y: number; h?: number }, towardY: number): [number, number] {
  return [node.x + CARD_W / 2, towardY < node.y ? node.y : node.y + nodeH(node)];
}

// Astlinien für „Baum mit Ästen“: geschwungen, Breite nach Generation. Die Kanten werden
// abhängig von der Lage des Knotenpunkts gewählt – funktioniert also in beiden Richtungen.
export function branchPaths(tree: Tree, layout: Layout): EdgePath[] {
  const nodes = new Map(layout.persons.map((n) => [n.id, n]));
  const junctions = new Map(layout.families.map((j) => [j.id, j]));
  const paths: EdgePath[] = [];

  for (const family of tree.families) {
    const j = junctions.get(family.id);
    if (!j) continue;
    for (const partnerId of [family.partner1_id, family.partner2_id]) {
      const p = partnerId === null ? undefined : nodes.get(partnerId);
      if (!p) continue;
      const [x, y] = anchor(p, j.y);
      paths.push({
        key: `${family.id}-p${partnerId}`,
        kind: 'partner',
        d: curve(x, y, j.x, j.y),
        width: branchWidth(p.generation),
      });
    }
    for (const { child_id } of family.children) {
      const c = nodes.get(child_id);
      if (!c) continue;
      const [x, y] = anchor(c, j.y);
      paths.push({
        key: `${family.id}-c${child_id}`,
        kind: 'child',
        // Halbe Generation: Der Ast verjüngt sich zwischen Eltern und Kind.
        d: curve(j.x, j.y, x, y),
        width: branchWidth(c.generation - 0.5),
      });
    }
  }
  return paths;
}
