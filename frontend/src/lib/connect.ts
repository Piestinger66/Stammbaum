// Bestehende Personen verbinden (Plan 7) – reine Funktionen ohne Oberfläche.
// Sie bekommen den Baum und die Wahl und liefern Optionen bzw. genau eine Familienänderung.
import { emptyFamily, familyToInput } from './actions';
import type { Api } from './api/client';
import { fullName } from './format';
import { L } from './labels.de';
import type { Family, FamilyInput, Person, Tree } from './types';

/** Genau eine Änderung je Verbindung – ein API-Aufruf, also nie halb gespeichert. */
export type FamilyChange =
  | { op: 'create'; input: FamilyInput }
  | { op: 'update'; familyId: number; input: FamilyInput };

/** Eine Wahlmöglichkeit in der Rückfrage. */
export interface ConnectOption {
  label: string;
  change: FamilyChange;
}

export async function applyChange(api: Api, change: FamilyChange): Promise<void> {
  if (change.op === 'create') await api.createFamily(change.input);
  else await api.updateFamily(change.familyId, change.input);
}

const nameOf = (tree: Tree, personId: number): string => {
  const person = tree.persons.find((p) => p.id === personId);
  return person ? fullName(person) : L.unnamed;
};

/** Familien der Person, in denen die zweite Partnerstelle frei ist. */
const familiesWithFreeSlot = (tree: Tree, personId: number): Family[] =>
  tree.families.filter(
    (f) =>
      (f.partner1_id === personId && f.partner2_id === null) ||
      (f.partner2_id === personId && f.partner1_id === null),
  );

/**
 * Partner verbinden: in jede Familie der Person mit freier Partnerstelle eintragen (die Kinder
 * bekommen damit einen zweiten Elternteil) oder als neue, eigene Verbindung (Art „Ehe“ wie bei
 * „Partner/in hinzufügen“). Gibt es keine freie Stelle, bleibt nur die neue Verbindung.
 */
export function partnerOptions(tree: Tree, personId: number, otherId: number): ConnectOption[] {
  const fill: ConnectOption[] = familiesWithFreeSlot(tree, personId).map((family) => {
    const input = familyToInput(family);
    if (input.partner1_id === null) input.partner1_id = otherId;
    else input.partner2_id = otherId;
    const children = family.children.map((c) => nameOf(tree, c.child_id));
    return {
      label: children.length ? L.connectIntoFamily(children.join(', ')) : L.connectIntoChildless,
      change: { op: 'update', familyId: family.id, input },
    };
  });
  const create: ConnectOption = {
    label: L.connectNewFamily,
    change: {
      op: 'create',
      input: emptyFamily({ partner1_id: personId, partner2_id: otherId, kind: 'marriage' }),
    },
  };
  return [...fill, create];
}

/** Welche Beziehung die gewählte Person zur bearbeiteten Person bekommen soll. */
export type Relation = 'partner' | 'child' | 'parent';

const parentsOf = (tree: Tree, personId: number): number[] =>
  tree.families
    .filter((f) => f.children.some((c) => c.child_id === personId))
    .flatMap((f) => [f.partner1_id, f.partner2_id])
    .filter((pid): pid is number => pid !== null);

const childrenOf = (tree: Tree, personId: number): number[] =>
  tree.families
    .filter((f) => f.partner1_id === personId || f.partner2_id === personId)
    .flatMap((f) => f.children.map((c) => c.child_id));

const partnersOf = (tree: Tree, personId: number): number[] =>
  tree.families
    .flatMap((f) =>
      f.partner1_id === personId ? [f.partner2_id] : f.partner2_id === personId ? [f.partner1_id] : [],
    )
    .filter((pid): pid is number => pid !== null);

/** Alle über `next` erreichbaren Personen (ohne den Start). Zählt alle Kind-Arten,
 *  wie die Zyklus-Prüfung im Backend. */
function reachable(personId: number, next: (id: number) => number[]): Set<number> {
  const seen = new Set<number>();
  const stack = next(personId);
  while (stack.length) {
    const current = stack.pop()!;
    if (seen.has(current)) continue;
    seen.add(current);
    stack.push(...next(current));
  }
  return seen;
}

/**
 * Personen, die für diese Beziehung zur Wahl stehen. Ausgeblendet werden die Person selbst,
 * bereits genau so Verbundene und alle, die einen Zyklus erzeugen würden (ein Kind darf kein
 * Vorfahre sein, ein Elternteil kein Nachkomme). Das Backend prüft trotzdem weiter.
 */
export function candidates(tree: Tree, personId: number, relation: Relation): Person[] {
  const excluded = new Set<number>([personId]);
  const add = (pids: Iterable<number>) => {
    for (const pid of pids) excluded.add(pid);
  };
  if (relation === 'partner') {
    add(partnersOf(tree, personId));
  } else if (relation === 'child') {
    add(childrenOf(tree, personId));
    add(reachable(personId, (pid) => parentsOf(tree, pid)));
  } else {
    add(parentsOf(tree, personId));
    add(reachable(personId, (pid) => childrenOf(tree, pid)));
  }
  return tree.persons.filter((p) => !excluded.has(p.id));
}
