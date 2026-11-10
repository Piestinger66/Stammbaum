// Zweige ein- und ausblenden.
//
// Der Stammbaum ist ein Graph, kein Baum: Eingeheiratete bringen ihre eigenen Eltern mit,
// Cousins können heiraten. Deshalb eine graphbasierte Regel statt Sonderfällen:
//
// 1. Knoten = Personen und Familien; Kanten = Partner–Familie und Familie–Kind.
// 2. Jedes Einklappen schneidet Kanten: "Nachkommen von P" alle Familie→Kind-Kanten der
//    Familien, in denen P Partner ist; "Vorfahren von P" die Kanten von P zu seinen
//    Herkunftsfamilien. Jede Schnittkante zeigt von P weg zur abgeschnittenen Seite.
// 3. Ohne die Schnittkanten zerfällt der Graph in Teile. Sichtbar sind die Teile, in die
//    keine Schnittkante hineinzeigt – so verschwinden auch verschachtelte Zweige korrekt.
// 4. Widerspruch (jeder Teil hat eine eingehende Schnittkante, z. B. Opa-Nachkommen und
//    Vater-Vorfahren eingeklappt): Der Teil mit der zuletzt geklappten Person bleibt sichtbar.
// 5. Verbindet ein zweiter Weg beide Seiten (Heirat unter Cousins), verbirgt der Schnitt
//    nichts – der Schalter zeigt dann ehrlich "+0".
import type { Tree } from '../types';

export type Direction = 'up' | 'down';

export interface CollapseState {
  up: number[]; // Personen mit eingeklappten Vorfahren
  down: number[]; // Personen mit eingeklappten Nachkommen
  order: string[]; // Schlüssel in Klapp-Reihenfolge, zuletzt geklappt am Ende (für Regel 4)
}

/** Zustand eines Klapp-Schalters auf der Karte. */
export interface ToggleState {
  collapsed: boolean;
  hidden: number;
}

export const EMPTY_COLLAPSE: CollapseState = { up: [], down: [], order: [] };

export const toggleKey = (personId: number, direction: Direction) => `${direction}:${personId}`;

export function isCollapsed(state: CollapseState, personId: number, direction: Direction) {
  return state[direction].includes(personId);
}

export function isEmpty(state: CollapseState): boolean {
  return state.up.length === 0 && state.down.length === 0;
}

/** Schalter umlegen – liefert einen neuen Zustand (unveränderlich, gut für Svelte-$state). */
export function toggle(state: CollapseState, personId: number, direction: Direction): CollapseState {
  const key = toggleKey(personId, direction);
  const order = state.order.filter((k) => k !== key);
  if (isCollapsed(state, personId, direction)) {
    return { ...state, [direction]: state[direction].filter((id) => id !== personId), order };
  }
  return { ...state, [direction]: [...state[direction], personId], order: [...order, key] };
}

/** Wer hat überhaupt Vorfahren bzw. Nachkommen zum Einklappen? */
export function collapsible(tree: Tree): { up: Set<number>; down: Set<number> } {
  const up = new Set<number>();
  const down = new Set<number>();
  for (const family of tree.families) {
    for (const { child_id } of family.children) up.add(child_id);
    if (family.children.length > 0) {
      for (const partner of [family.partner1_id, family.partner2_id]) {
        if (partner !== null) down.add(partner);
      }
    }
  }
  return { up, down };
}

// --- Analyse --------------------------------------------------------------------------------

const P = (id: number) => `p${id}`;
const F = (id: number) => `f${id}`;

interface Cut {
  owner: string; // toggleKey der klappenden Person
  from: string; // Knoten auf der Seite der klappenden Person
  to: string; // Knoten auf der abgeschnittenen Seite
}

interface Analysis {
  componentOf: Map<string, number>;
  visible: Set<number>; // sichtbare Teile
  /** Wirksame Schnitte: verbinden verschiedene Teile (Schnitte innerhalb eines Teils zählen nicht). */
  cuts: (Cut & { fromComp: number; toComp: number })[];
}

/** Einfaches Union-Find über Knotennamen. */
class Components {
  private parent = new Map<string, string>();
  add(node: string) {
    if (!this.parent.has(node)) this.parent.set(node, node);
  }
  find(node: string): string {
    let root = node;
    while (this.parent.get(root) !== root) root = this.parent.get(root)!;
    this.parent.set(node, root);
    return root;
  }
  union(a: string, b: string) {
    this.parent.set(this.find(a), this.find(b));
  }
  nodes() {
    return [...this.parent.keys()];
  }
}

function analyze(tree: Tree, state: CollapseState): Analysis {
  const upSet = new Set(state.up);
  const downSet = new Set(state.down);

  const all = new Components(); // ganzer Graph (für Regel 4: je zusammenhängendes Stück)
  const parts = new Components(); // Graph ohne Schnittkanten
  for (const p of tree.persons) {
    all.add(P(p.id));
    parts.add(P(p.id));
  }
  const cuts: Cut[] = [];

  for (const family of tree.families) {
    const f = F(family.id);
    all.add(f);
    parts.add(f);
    const partners = [family.partner1_id, family.partner2_id].filter(
      (id): id is number => id !== null,
    );
    // Partnerkanten werden nie geschnitten.
    for (const partner of partners) {
      all.union(P(partner), f);
      parts.union(P(partner), f);
    }
    for (const { child_id } of family.children) {
      const c = P(child_id);
      all.union(c, f);
      let cut = false;
      for (const partner of partners) {
        if (downSet.has(partner)) {
          cuts.push({ owner: toggleKey(partner, 'down'), from: f, to: c });
          cut = true;
        }
      }
      if (upSet.has(child_id)) {
        cuts.push({ owner: toggleKey(child_id, 'up'), from: c, to: f });
        cut = true;
      }
      if (!cut) parts.union(c, f);
    }
  }

  const componentIds = new Map<string, number>();
  const componentOf = new Map<string, number>();
  for (const node of parts.nodes()) {
    const root = parts.find(node);
    if (!componentIds.has(root)) componentIds.set(root, componentIds.size);
    componentOf.set(node, componentIds.get(root)!);
  }

  const effective = cuts
    .map((cut) => ({
      ...cut,
      fromComp: componentOf.get(cut.from)!,
      toComp: componentOf.get(cut.to)!,
    }))
    .filter((cut) => cut.fromComp !== cut.toComp);

  // Regel 3: Teile ohne eingehende Schnittkante sind sichtbar.
  const hasIncoming = new Set(effective.map((cut) => cut.toComp));
  const visible = new Set<number>();
  for (const comp of componentOf.values()) if (!hasIncoming.has(comp)) visible.add(comp);

  // Regel 4: Hat ein zusammenhängendes Stück keinen sichtbaren Teil, gewinnt die zuletzt
  // geklappte Person darin.
  const pieceHasVisible = new Set<string>();
  for (const [node, comp] of componentOf) {
    if (visible.has(comp)) pieceHasVisible.add(all.find(node));
  }
  for (const key of [...state.order].reverse()) {
    const node = P(Number(key.split(':')[1]));
    if (!componentOf.has(node)) continue;
    const piece = all.find(node);
    if (!pieceHasVisible.has(piece)) {
      visible.add(componentOf.get(node)!);
      pieceHasVisible.add(piece);
    }
  }

  return { componentOf, visible, cuts: effective };
}

// --- Ergebnis -------------------------------------------------------------------------------

export interface Visibility {
  /** Gefilterter Baum – geht unverändert in Layout und Zeichnung. */
  tree: Tree;
  hiddenPersons: Set<number>;
  /** Anzahl verborgener Personen hinter einem Schalter (Schlüssel: toggleKey). */
  hiddenCount: Map<string, number>;
}

export function visibleTree(tree: Tree, state: CollapseState): Visibility {
  if (isEmpty(state)) {
    return { tree, hiddenPersons: new Set(), hiddenCount: new Map() };
  }
  const { componentOf, visible, cuts } = analyze(tree, state);
  const isVisible = (node: string) => visible.has(componentOf.get(node)!);

  const hiddenPersons = new Set(tree.persons.filter((p) => !isVisible(P(p.id))).map((p) => p.id));
  const filtered: Tree = {
    persons: tree.persons.filter((p) => !hiddenPersons.has(p.id)),
    families: tree.families
      .filter((f) => isVisible(F(f.id)))
      .map((f) => ({
        ...f,
        children: f.children.filter((c) => !hiddenPersons.has(c.child_id)),
      })),
  };

  // Personen je verborgenem Teil
  const personsInComp = new Map<number, number>();
  for (const p of tree.persons) {
    const comp = componentOf.get(P(p.id))!;
    personsInComp.set(comp, (personsInComp.get(comp) ?? 0) + 1);
  }
  const next = new Map<number, number[]>();
  for (const cut of cuts) next.set(cut.fromComp, [...(next.get(cut.fromComp) ?? []), cut.toComp]);

  // Je Schalter: alle verborgenen Teile, die über seine Schnitte (und dahinter liegende
  // weitere Schnitte) erreichbar sind.
  const hiddenCount = new Map<string, number>();
  const owners = [
    ...state.up.map((id) => toggleKey(id, 'up')),
    ...state.down.map((id) => toggleKey(id, 'down')),
  ];
  for (const owner of owners) {
    const seen = new Set<number>();
    const queue = cuts.filter((c) => c.owner === owner).map((c) => c.toComp);
    while (queue.length) {
      const comp = queue.pop()!;
      if (seen.has(comp) || visible.has(comp)) continue;
      seen.add(comp);
      queue.push(...(next.get(comp) ?? []));
    }
    hiddenCount.set(
      owner,
      [...seen].reduce((sum, comp) => sum + (personsInComp.get(comp) ?? 0), 0),
    );
  }
  return { tree: filtered, hiddenPersons, hiddenCount };
}

/**
 * Klappt so viele Zweige auf, dass die Person sichtbar wird – z. B. nach einem Suchtreffer.
 * Öffnet nur Schalter, deren Schnitte in den Teil der Person hineinzeigen.
 */
export function reveal(tree: Tree, state: CollapseState, personId: number): CollapseState {
  let current = state;
  for (let guard = 0; guard < 1000; guard++) {
    const { componentOf, visible, cuts } = analyze(tree, current);
    const comp = componentOf.get(P(personId));
    if (comp === undefined || visible.has(comp)) return current;
    // Bevorzugt Schnitte, die von einem sichtbaren Teil kommen (äußerster Zweig zuerst).
    const incoming = cuts.filter((c) => c.toComp === comp);
    const pick = incoming.find((c) => visible.has(c.fromComp)) ?? incoming[0];
    if (!pick) return current;
    const [direction, id] = pick.owner.split(':') as [Direction, string];
    current = toggle(current, Number(id), direction);
  }
  return current;
}

/** Entfernt Personen, die es nicht mehr gibt (z. B. gelöscht oder nach seed --reset). */
export function prune(state: CollapseState, tree: Tree): CollapseState {
  const ids = new Set(tree.persons.map((p) => p.id));
  const { up: canUp, down: canDown } = collapsible(tree);
  const up = state.up.filter((id) => ids.has(id) && canUp.has(id));
  const down = state.down.filter((id) => ids.has(id) && canDown.has(id));
  const keys = new Set([...up.map((id) => toggleKey(id, 'up')), ...down.map((id) => toggleKey(id, 'down'))]);
  return { up, down, order: state.order.filter((k) => keys.has(k)) };
}
