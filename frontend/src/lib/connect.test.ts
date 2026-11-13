import { describe, expect, it } from 'vitest';
import type { Api } from './api/client';
import {
  applyChange,
  candidates,
  childChange,
  parentOptions,
  partnerOptions,
  suggestedRelation,
  type FamilyChange,
} from './connect';
import { L } from './labels.de';
import { loadTestFamily, personId as id } from './test/testFamily';
import type { Family, Tree } from './types';

// Testfamilie (seed/testfamilie.json), u. a.:
//   Johann (p01) + Maria (p02)      → Karl (p05), Elisabeth (p06)
//   Friedrich (p03) + Anna (p04)    → Hedwig (p07), Ernst (p09)
//   Karl + Hedwig                   → Thomas (p12), Ursula (p14)
//   Karl + Rosa (p08)               → Peter (p15)
//   Thomas + Sabine (p13)           → Julia (p18), Markus (p19, adoptiert)
//   Peter + (unbekannt)             → Lena (p20)
const tree = loadTestFamily();
const ids = (keys: string[]) => keys.map(id).sort((a, b) => a - b);
const candidateIds = (key: string, relation: Parameters<typeof candidates>[2]) =>
  candidates(tree, id(key), relation)
    .map((p) => p.id)
    .sort((a, b) => a - b);
const allExcept = (keys: string[]) =>
  tree.persons.map((p) => p.id).filter((pid) => !ids(keys).includes(pid));

describe('candidates', () => {
  it('Partner: ohne die Person selbst und ohne bestehende Partner', () => {
    expect(candidateIds('p05', 'partner')).toEqual(allExcept(['p05', 'p07', 'p08']));
  });

  it('Kind: ohne bestehende Kinder (aller Verbindungen) und ohne Vorfahren', () => {
    expect(candidateIds('p05', 'child')).toEqual(
      allExcept(['p05', 'p12', 'p14', 'p15', 'p01', 'p02']),
    );
  });

  it('Kind: Vorfahren über mehrere Generationen und beide Elternseiten', () => {
    const excluded = ids(['p12', 'p18', 'p19', 'p05', 'p07', 'p01', 'p02', 'p03', 'p04']);
    expect(candidateIds('p12', 'child')).toEqual(
      tree.persons.map((p) => p.id).filter((pid) => !excluded.includes(pid)),
    );
  });

  it('Elternteil: ohne bestehende Eltern und ohne Nachkommen (auch adoptierte)', () => {
    expect(candidateIds('p05', 'parent')).toEqual(
      // Nachkommen seit Plan 11 auch Florian, Alex und die Zwillinge Emma und Noah.
      allExcept(['p05', 'p01', 'p02', 'p12', 'p14', 'p15', 'p18', 'p19', 'p20', 'p27', 'p28', 'p29', 'p30']),
    );
  });

  it('Person ohne Verwandte: alle anderen stehen zur Wahl', () => {
    const lonely = { ...tree.persons[0], id: 99, given_names: 'Neu' };
    const withLonely = { ...tree, persons: [...tree.persons, lonely] };
    for (const relation of ['partner', 'child', 'parent'] as const) {
      expect(candidates(withLonely, 99, relation)).toHaveLength(tree.persons.length);
    }
  });
});

/** Baum mit zusätzlicher Familie (nächste freie ID). */
function withFamily(base: Tree, family: Omit<Family, 'id' | 'warnings' | 'kind' | 'marriage_date' | 'marriage_place' | 'end_date'>): Tree {
  const extra: Family = {
    kind: 'unknown',
    marriage_date: null,
    marriage_place: null,
    end_date: null,
    warnings: [],
    ...family,
    id: base.families.length + 1,
  };
  return { ...base, families: [...base.families, extra] };
}

describe('partnerOptions', () => {
  it('ohne Familie mit freier Stelle: nur eine neue Verbindung (Ehe)', () => {
    const options = partnerOptions(tree, id('p05'), id('p16'));
    expect(options).toHaveLength(1);
    expect(options[0].label).toBe(L.connectNewFamily);
    expect(options[0].change).toMatchObject({
      op: 'create',
      input: { partner1_id: id('p05'), partner2_id: id('p16'), kind: 'marriage', children: [] },
    });
  });

  it('Familie mit freier Stelle: eintragen (Kinder bleiben) oder neue Verbindung', () => {
    // Peter (p15) hat eine Familie ohne zweiten Elternteil mit Kind Lena (p20) – Familie 8.
    const options = partnerOptions(tree, id('p15'), id('p16'));
    expect(options.map((o) => o.label)).toEqual([
      L.connectIntoFamily('Lena Berger'),
      L.connectNewFamily,
    ]);
    expect(options[0].change).toMatchObject({
      op: 'update',
      familyId: 8,
      input: {
        partner1_id: id('p15'),
        partner2_id: id('p16'),
        children: [{ child_id: id('p20'), relation: 'birth' }],
      },
    });
  });

  it('freie Stelle vorne und Familie ohne Kinder', () => {
    const t = withFamily(tree, { partner1_id: null, partner2_id: id('p17'), children: [] });
    const options = partnerOptions(t, id('p17'), id('p16'));
    expect(options[0].label).toBe(L.connectIntoChildless);
    expect(options[0].change).toMatchObject({
      op: 'update',
      input: { partner1_id: id('p16'), partner2_id: id('p17') },
    });
  });

  it('mehrere Familien mit freier Stelle: je eine Option, neue Verbindung zuletzt', () => {
    const t = withFamily(tree, { partner1_id: id('p15'), partner2_id: null, children: [] });
    expect(partnerOptions(t, id('p15'), id('p16')).map((o) => o.label)).toEqual([
      L.connectIntoFamily('Lena Berger'),
      L.connectIntoChildless,
      L.connectNewFamily,
    ]);
  });
});

describe('applyChange', () => {
  function recordingApi() {
    const calls: unknown[][] = [];
    const api = {
      createFamily: async (input: unknown) => (calls.push(['create', input]), {}),
      updateFamily: async (familyId: number, input: unknown) =>
        (calls.push(['update', familyId, input]), {}),
    } as unknown as Api;
    return { api, calls };
  }

  it('legt an bzw. ändert – genau ein Aufruf', async () => {
    const { api, calls } = recordingApi();
    const input = partnerOptions(tree, id('p05'), id('p16'))[0].change.input;
    await applyChange(api, { op: 'create', input });
    await applyChange(api, { op: 'update', familyId: 3, input } satisfies FamilyChange);
    expect(calls).toEqual([
      ['create', input],
      ['update', 3, input],
    ]);
  });
});

describe('suggestedRelation', () => {
  it('ohne Eltern: leiblich', () => {
    expect(suggestedRelation(tree, id('p01'))).toEqual({ relation: 'birth', birthParents: null });
  });

  it('mit leiblichen Eltern: adoptiert, Eltern werden genannt', () => {
    expect(suggestedRelation(tree, id('p12'))).toEqual({
      relation: 'adopted',
      birthParents: `Karl Berger ${L.and} Hedwig Berger`,
    });
  });

  it('nur ein leiblicher Elternteil bekannt', () => {
    expect(suggestedRelation(tree, id('p20'))).toEqual({
      relation: 'adopted',
      birthParents: 'Peter Berger',
    });
  });

  it('nur adoptiert woanders: leiblich bleibt der Vorschlag', () => {
    // Markus (p19) ist bei Thomas und Sabine adoptiert, leibliche Eltern sind unbekannt.
    expect(suggestedRelation(tree, id('p19'))).toEqual({ relation: 'birth', birthParents: null });
  });
});

describe('childChange', () => {
  it('in eine bestehende Verbindung: Kind mit gewählter Art angehängt', () => {
    // Familie 3: Karl (p05) + Hedwig (p07) mit Thomas und Ursula
    expect(childChange(tree, id('p05'), id('p16'), 3, 'adopted')).toEqual({
      op: 'update',
      familyId: 3,
      input: expect.objectContaining({
        partner1_id: id('p05'),
        partner2_id: id('p07'),
        children: [
          { child_id: id('p12'), relation: 'birth' },
          { child_id: id('p14'), relation: 'birth' },
          { child_id: id('p16'), relation: 'adopted' },
        ],
      }),
    });
  });

  it('ohne Verbindung: neue Familie mit der Person als einzigem Elternteil', () => {
    expect(childChange(tree, id('p17'), id('p16'), null, 'birth')).toEqual({
      op: 'create',
      input: expect.objectContaining({
        partner1_id: id('p17'),
        partner2_id: null,
        children: [{ child_id: id('p16'), relation: 'birth' }],
      }),
    });
  });
});

describe('parentOptions', () => {
  it('Elternfamilie mit freier Stelle: diese wird gefüllt (einzige Option)', () => {
    // Lena (p20) hat in Familie 8 nur Peter (p15) als Elternteil.
    const options = parentOptions(tree, id('p20'), id('p16'));
    expect(options).toHaveLength(1);
    expect(options[0].label).toBe(L.connectAsParentNext('Peter Berger'));
    expect(options[0].change).toMatchObject({
      op: 'update',
      familyId: 8,
      input: { partner1_id: id('p15'), partner2_id: id('p16') },
    });
  });

  it('beide Elternstellen besetzt: bekannte Meldung', () => {
    expect(() => parentOptions(tree, id('p12'), id('p16'))).toThrow(L.bothParentsSet);
  });

  it('keine Eltern, Elternteil ohne eigene Familie: neue Familie', () => {
    // Tobias hat keine eigene Familie (Klaus hat seit Plan 11 zwei Ehen).
    const options = parentOptions(tree, id('p01'), id('p22'));
    expect(options).toEqual([
      {
        label: L.connectOnlyParent('Tobias Lindner'),
        change: {
          op: 'create',
          input: expect.objectContaining({
            partner1_id: id('p22'),
            partner2_id: null,
            children: [{ child_id: id('p01'), relation: 'birth' }],
          }),
        },
      },
    ]);
  });

  it('keine Eltern, Elternteil mit Familie: dort als Kind eintragen oder nur dieser Elternteil', () => {
    // Familie 6: Ernst (p09) + Helga (p10) mit Klaus (p17)
    const options = parentOptions(tree, id('p01'), id('p09'));
    expect(options.map((o) => o.label)).toEqual([
      L.connectAsChildOf(`Dr. Ernst Lindner ${L.and} Helga Lindner`),
      L.connectOnlyParent('Dr. Ernst Lindner'),
    ]);
    expect(options[0].change).toMatchObject({
      op: 'update',
      familyId: 6,
      input: {
        children: [
          { child_id: id('p17'), relation: 'birth' },
          { child_id: id('p01'), relation: 'birth' },
        ],
      },
    });
    expect(options[1].change.op).toBe('create');
  });
});
