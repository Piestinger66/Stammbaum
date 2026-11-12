<script lang="ts">
  // Rückfrage beim Verbinden einer bestehenden Person (Plan 7): zeigt, was passieren wird,
  // bietet die nötigen Wahlmöglichkeiten und liefert genau eine Familienänderung.
  import { untrack } from 'svelte';
  import { familyLabel } from '../lib/actions';
  import {
    childChange,
    parentOptions,
    partnerOptions,
    suggestedRelation,
    type ConnectOption,
    type FamilyChange,
    type Relation,
  } from '../lib/connect';
  import { fullName } from '../lib/format';
  import { L, RELATION_LABELS } from '../lib/labels.de';
  import type { ChildRelation, Person, Tree } from '../lib/types';

  interface Props {
    tree: Tree;
    person: Person;
    relation: Relation;
    otherId: number;
    /** Gewählte Verbindung aus „Kind aus Verbindung“ (null = keine vorhanden). */
    childFamilyId: number | null;
    busy: boolean;
    onapply: (change: FamilyChange) => void;
    oncancel: () => void;
  }
  let { tree, person, relation, otherId, childFamilyId, busy, onapply, oncancel }: Props =
    $props();

  // Die Rückfrage wird je Auswahl neu erzeugt – Startwerte daher einmalig berechnen.
  const setup = untrack(() => {
    const other = tree.persons.find((p) => p.id === otherId);
    const name = other ? fullName(other) : L.unnamed;
    let options: ConnectOption[] = [];
    let error = '';
    try {
      if (relation === 'partner') options = partnerOptions(tree, person.id, otherId);
      if (relation === 'parent') options = parentOptions(tree, person.id, otherId);
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    }
    const suggestion = relation === 'child' ? suggestedRelation(tree, otherId) : null;
    const family = tree.families.find((f) => f.id === childFamilyId);
    return {
      name,
      options,
      error,
      suggestion,
      familyText: family
        ? `${L.childOf}: ${familyLabel(tree, family, person.id)}`
        : L.connectChildAlone(fullName(person)),
    };
  });

  let choice = $state(0);
  let childRelation = $state<ChildRelation>(untrack(() => setup.suggestion?.relation ?? 'birth'));

  const change = $derived<FamilyChange | undefined>(
    relation === 'child'
      ? childChange(tree, person.id, otherId, childFamilyId, childRelation)
      : setup.options[choice]?.change,
  );
</script>

<div class="connect" role="group" aria-label={L.connectTitle[relation](setup.name)}>
  <strong>{L.connectTitle[relation](setup.name)}</strong>

  {#if setup.error}
    <p class="error">{setup.error}</p>
  {:else if relation === 'child'}
    <p class="muted">{setup.familyText}</p>
    {#if setup.suggestion?.birthParents}
      <p class="hint">ℹ {L.connectHasBirthParents(setup.name, setup.suggestion.birthParents)}</p>
    {/if}
    <label>
      {L.connectChildRelation}
      <select bind:value={childRelation}>
        {#each Object.entries(RELATION_LABELS) as [key, text]}<option value={key}>{text}</option>{/each}
      </select>
    </label>
  {:else if setup.options.length === 1}
    <p class="muted">{setup.options[0].label}</p>
  {:else}
    {#each setup.options as option, i}
      <label class="option">
        <input type="radio" name="connect-option" value={i} bind:group={choice} />
        {option.label}
      </label>
    {/each}
  {/if}

  <div class="buttons">
    <button type="button" disabled={busy || !change} onclick={() => change && onapply(change)}>
      {L.connectApply}
    </button>
    <button type="button" disabled={busy} onclick={oncancel}>{L.cancel}</button>
  </div>
</div>

<style>
  .connect {
    margin: 0.4rem 0 0.8rem;
    padding: 0.6rem;
    border: 1px solid var(--card-stroke);
    border-radius: 6px;
    background: var(--bg);
  }
  .connect p { margin: 0.4rem 0; }
  .hint { font-size: 0.9rem; }
  .option { display: flex; gap: 0.4rem; align-items: flex-start; font-weight: normal; }
  .option input { width: auto; margin-top: 0.2rem; }
  .buttons { display: flex; gap: 0.5rem; margin-top: 0.5rem; }
</style>
