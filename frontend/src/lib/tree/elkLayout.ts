// Layout mit ELK.js (Entscheidung nach Layout-Spike, siehe docs/design.md).
// Personen und Familien-Knotenpunkte sind Knoten eines Graphen; ELK ordnet sie in
// Ebenen an: Partner → Knotenpunkt → Kinder – von oben nach unten oder (Äste) umgekehrt.
import type { ElkNode } from 'elkjs/lib/elk-api';
import type { Direction } from '../theme/styles';
import type { Tree } from '../types';
import {
  CARD_H,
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

export async function elkLayout(tree: Tree, options: LayoutOptions = {}): Promise<Layout> {
  const direction = options.direction ?? 'DOWN';
  if (tree.persons.length === 0) return EMPTY_LAYOUT;

  // Erst bei Bedarf laden: ELK ist groß (~1,5 MB) und landet so in einer eigenen Datei.
  const { default: ELK } = await import('elkjs/lib/elk.bundled.js');

  // Feste Eingabereihenfolge nach ID → gleiche Daten ergeben immer dasselbe Bild.
  // Hinweis: ELK ordnet bei jeder Änderung neu an; die Option considerModelOrder hilft
  // dagegen nachweislich nicht (Messung im Spike). Abhilfe: gespeicherte Positionen (Phase 3).
  const persons = [...tree.persons].sort((a, b) => a.id - b.id);
  const families = [...tree.families].sort((a, b) => a.id - b.id);

  const edges: { id: string; sources: string[]; targets: string[] }[] = [];
  for (const family of families) {
    for (const partnerId of [family.partner1_id, family.partner2_id]) {
      if (partnerId !== null) {
        edges.push({
          id: `f${family.id}p${partnerId}`,
          sources: [`p${partnerId}`],
          targets: [`f${family.id}`],
        });
      }
    }
    for (const { child_id } of family.children) {
      edges.push({
        id: `f${family.id}c${child_id}`,
        sources: [`f${family.id}`],
        targets: [`p${child_id}`],
      });
    }
  }

  const input: ElkNode = {
    id: 'root',
    layoutOptions: {
      'elk.algorithm': 'layered',
      'elk.direction': direction,
      'elk.spacing.nodeNode': '30',
      'elk.layered.spacing.nodeNodeBetweenLayers': String(options.layerSpacing ?? 40),
      'elk.padding': `[top=${MARGIN},left=${MARGIN},bottom=${MARGIN},right=${MARGIN}]`,
    },
    children: [
      ...persons.map((p) => ({ id: `p${p.id}`, width: CARD_W, height: CARD_H })),
      ...families.map((f) => ({ id: `f${f.id}`, width: JUNCTION, height: JUNCTION })),
    ],
    edges,
  };
  const graph = await new ELK().layout(input);

  const personNodes: PersonNode[] = [];
  const familyNodes: Layout['families'] = [];
  for (const node of graph.children ?? []) {
    const id = Number(node.id.slice(1));
    if (node.id.startsWith('p')) {
      personNodes.push({ id, x: node.x ?? 0, y: node.y ?? 0, generation: 0 });
    } else {
      familyNodes.push({ id, x: (node.x ?? 0) + JUNCTION / 2, y: (node.y ?? 0) + JUNCTION / 2 });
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
