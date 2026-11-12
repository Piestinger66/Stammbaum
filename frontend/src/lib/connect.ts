// Bestehende Personen verbinden (Plan 7) – reine Funktionen ohne Oberfläche.
// Sie bekommen den Baum und die Wahl und liefern Optionen bzw. genau eine Familienänderung.
import { emptyFamily, familyToInput } from './actions';
import type { Api } from './api/client';
import { fullName } from './format';
import { L } from './labels.de';
import type { ChildRelation, Family, FamilyInput, Person, Tree } from './types';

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

/**
 * Vorschlag für die Art, wenn eine bestehende Person als Kind verbunden wird: „leiblich“, außer
 * sie hat schon leibliche Eltern – dann „adoptiert“, und die Eltern werden für den Hinweis genannt.
 * Adoptiv- oder Pflegeeltern zählen nicht: Wer nur adoptiert ist, kann leibliche Eltern bekommen.
 */
export function suggestedRelation(
  tree: Tree,
  childId: number,
): { relation: ChildRelation; birthParents: string | null } {
  const parents = tree.families
    .filter((f) => f.children.some((c) => c.child_id === childId && c.relation === 'birth'))
    .flatMap((f) => [f.partner1_id, f.partner2_id])
    .filter((pid): pid is number => pid !== null);
  if (parents.length === 0) return { relation: 'birth', birthParents: null };
  const names = [...new Set(parents)].map((pid) => nameOf(tree, pid));
  return { relation: 'adopted', birthParents: names.join(` ${L.and} `) };
}

/**
 * Kind verbinden: an die gewählte Verbindung der Person anhängen (Auswahl wie bei „Kind aus
 * Verbindung“) oder – ohne Verbindung – eine neue Familie mit der Person als einzigem Elternteil,
 * genau wie „Kind hinzufügen“.
 */
export function childChange(
  tree: Tree,
  personId: number,
  childId: number,
  familyId: number | null,
  relation: ChildRelation,
): FamilyChange {
  const link = { child_id: childId, relation };
  const family = familyId === null ? undefined : tree.families.find((f) => f.id === familyId);
  if (family) {
    const input = familyToInput(family);
    return { op: 'update', familyId: family.id, input: { ...input, children: [...input.children, link] } };
  }
  return { op: 'create', input: emptyFamily({ partner1_id: personId, children: [link] }) };
}

/** „A und B“ bzw. „A“ – die Partner einer Familie für Texte. */
const partnerNames = (tree: Tree, family: Family): string =>
  [family.partner1_id, family.partner2_id]
    .filter((pid): pid is number => pid !== null)
    .map((pid) => nameOf(tree, pid))
    .join(` ${L.and} `);

/**
 * Elternteil verbinden. Hat das Kind eine Elternfamilie mit freier Stelle, wird sie gefüllt (wie
 * „Elternteil hinzufügen“). Sind alle Stellen besetzt → Fehler „Beide Elternteile …“.
 * Hat das Kind keine Eltern: in jede Familie des Elternteils als Kind eintragen (der Partner
 * wird damit ebenfalls Elternteil) oder nur dieser Elternteil in einer neuen Familie.
 */
export function parentOptions(tree: Tree, childId: number, parentId: number): ConnectOption[] {
  const childFamilies = tree.families.filter((f) => f.children.some((c) => c.child_id === childId));
  if (childFamilies.length > 0) {
    const free = childFamilies.filter((f) => f.partner1_id === null || f.partner2_id === null);
    if (free.length === 0) throw new Error(L.bothParentsSet);
    return free.map((family) => {
      const input = familyToInput(family);
      if (input.partner1_id === null) input.partner1_id = parentId;
      else input.partner2_id = parentId;
      return {
        label: L.connectAsParentNext(partnerNames(tree, family) || L.unknownPerson),
        change: { op: 'update', familyId: family.id, input },
      };
    });
  }
  const join: ConnectOption[] = tree.families
    .filter((f) => f.partner1_id === parentId || f.partner2_id === parentId)
    .map((family) => {
      const input = familyToInput(family);
      return {
        label: L.connectAsChildOf(partnerNames(tree, family)),
        change: {
          op: 'update',
          familyId: family.id,
          input: { ...input, children: [...input.children, { child_id: childId, relation: 'birth' }] },
        },
      };
    });
  const alone: ConnectOption = {
    label: L.connectOnlyParent(nameOf(tree, parentId)),
    change: {
      op: 'create',
      input: emptyFamily({ partner1_id: parentId, children: [{ child_id: childId, relation: 'birth' }] }),
    },
  };
  return [...join, alone];
}
