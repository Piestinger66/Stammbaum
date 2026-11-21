// Layout mit ELK.js (Entscheidung nach Layout-Spike, siehe docs/design.md).
// Personen und Familien-Knotenpunkte sind Knoten eines Graphen; ELK ordnet sie in
// Ebenen an: Partner → Knotenpunkt → Kinder – von oben nach unten oder (Äste) umgekehrt.
//
// Paare als Block (Wunschliste 8, Layout bei Ahnenschwund): Über Partnerschaften verbundene
// Personen gehen als EIN Knoten an ELK – eine Reihe fester Breite, die ELK nicht auseinanderreißen
// kann. Jede Person darin hat feste Anschlüsse (oben von den Eltern, unten zum Knotenpunkt), damit
// ELK beim Ordnen weiß, wo im Block welche Linie ankommt. Gemessen an der Testfamilie (Nutzerwahl
// „Block + linear“): alle Paare nebeneinander, 22 % schmaler, keine Kreuzungen.
import type { ElkNode } from 'elkjs/lib/elk-api';
import type { Direction } from '../theme/styles';
import type { Tree } from '../types';
import { cardHeight, maxCardHeight } from './cardContent';
import { coupleBlocks } from './couples';
import {
  CARD_W,
  EMPTY_LAYOUT,
  JUNCTION,
  MARGIN,
  type Layout,
  type PersonNode,
} from './layout';

export interface LayoutOptions {
  /** DOWN = Älteste oben (Klassisch), UP = Älteste unten (Baum mit Ästen). */
  direction?: Direction;
  /** Abstand zwischen den Ebenen in px (Standard 40). */
  layerSpacing?: number;
}

/** Abstand zwischen Karten einer Reihe – auch zwischen Partnern im Block. */
const NODE_GAP = 30;

export async function elkLayout(tree: Tree, options: LayoutOptions = {}): Promise<Layout> {
  const direction = options.direction ?? 'DOWN';
  if (tree.persons.length === 0) return EMPTY_LAYOUT;

  // Erst bei Bedarf laden: ELK ist groß (~1,5 MB) und landet so in einer eigenen Datei.
  const { default: ELK } = await import('elkjs/lib/elk.bundled.js');

  // Feste Eingabereihenfolge nach ID → gleiche Daten ergeben immer dasselbe Bild.
  // Hinweis: ELK ordnet bei jeder Änderung neu an; die Option considerModelOrder hilft
  // dagegen nachweislich nicht (Messung im Spike). Abhilfe: gespeicherte Positionen (Phase 3).
  const families = [...tree.families].sort((a, b) => a.id - b.id);

  // Alle Blöcke so hoch wie die höchste Karte (Plan 17): ELK hält die Reihen gleichmäßig, die
  // Karten liegen oben bündig, jede Linie beginnt an der Unterkante ihrer Karte.
  const rowH = maxCardHeight(tree.persons);
  const heights = new Map(tree.persons.map((p) => [p.id, cardHeight(p)]));

  const blocks = coupleBlocks(tree);
  const blockOf = new Map<number, number>(); // Person → Block-Index
  blocks.forEach((members, b) => members.forEach((id) => blockOf.set(id, b)));
  const offset = (id: number) => blocks[blockOf.get(id)!].indexOf(id) * (CARD_W + NODE_GAP);
  // Bei UP (Äste) liegen die Eltern unten – die Seiten der Anschlüsse tauschen.
  const [inSide, outSide] = direction === 'UP' ? ['SOUTH', 'NORTH'] : ['NORTH', 'SOUTH'];
  const portIn = (id: number) => `p${id}in`;
  const portOut = (id: number) => `p${id}out`;
  const port = (id: string, x: number, side: string) => ({
    id,
    x,
    y: side === 'NORTH' ? 0 : rowH,
    width: 0,
    height: 0,
    layoutOptions: { 'elk.port.side': side },
  });

  const edges: { id: string; sources: string[]; targets: string[] }[] = [];
  for (const family of families) {
    for (const partnerId of [family.partner1_id, family.partner2_id]) {
      if (partnerId !== null && blockOf.has(partnerId)) {
        edges.push({
          id: `f${family.id}p${partnerId}`,
          sources: [portOut(partnerId)],
          targets: [`f${family.id}`],
        });
      }
    }
    for (const { child_id } of family.children) {
      if (!blockOf.has(child_id)) continue;
      edges.push({
        id: `f${family.id}c${child_id}`,
        sources: [`f${family.id}`],
        targets: [portIn(child_id)],
      });
    }
  }

  const input: ElkNode = {
    id: 'root',
    layoutOptions: {
      'elk.algorithm': 'layered',
      'elk.direction': direction,
      'elk.spacing.nodeNode': String(NODE_GAP),
      'elk.layered.spacing.nodeNodeBetweenLayers': String(options.layerSpacing ?? 40),
      'elk.padding': `[top=${MARGIN},left=${MARGIN},bottom=${MARGIN},right=${MARGIN}]`,
      // Gemessen (Wunschliste 8): mit Blöcken stehen Kinder so am nächsten unter ihren Eltern.
      'elk.layered.nodePlacement.strategy': 'LINEAR_SEGMENTS',
      'elk.layered.thoroughness': '50',
    },
    children: [
      ...blocks.map((members, b) => ({
        id: `b${b}`,
        width: members.length * CARD_W + (members.length - 1) * NODE_GAP,
        height: rowH,
        layoutOptions: { 'elk.portConstraints': 'FIXED_POS' },
        ports: members.flatMap((id) => {
          const x = offset(id) + CARD_W / 2;
          return [port(portIn(id), x, inSide), port(portOut(id), x, outSide)];
        }),
      })),
      ...families.map((f) => ({ id: `f${f.id}`, width: JUNCTION, height: JUNCTION })),
    ],
    edges,
  };
  const graph = await new ELK().layout(input);

  const personNodes: PersonNode[] = [];
  const familyNodes: Layout['families'] = [];
  for (const node of graph.children ?? []) {
    const index = Number(node.id.slice(1));
    if (node.id.startsWith('b')) {
      for (const id of blocks[index]) {
        personNodes.push({
          id,
          x: (node.x ?? 0) + offset(id),
          y: node.y ?? 0,
          generation: 0,
          h: heights.get(id) ?? rowH,
        });
      }
    } else {
      familyNodes.push({
        id: index,
        x: (node.x ?? 0) + JUNCTION / 2,
        y: (node.y ?? 0) + JUNCTION / 2,
      });
    }
  }
  // Generation = Rang der Zeile (ELK legt Personen einer Ebene auf dieselbe Höhe).
  // Gezählt wird immer ab der ältesten Generation – bei UP liegt sie unten (größtes y).
  const levels = [...new Set(personNodes.map((p) => p.y))].sort((a, b) =>
    direction === 'UP' ? b - a : a - b,
  );
  for (const p of personNodes) p.generation = levels.indexOf(p.y);
  return {
    persons: personNodes,
    families: familyNodes,
    x: 0,
    y: 0,
    width: graph.width ?? 0,
    height: graph.height ?? 0,
  };
}
