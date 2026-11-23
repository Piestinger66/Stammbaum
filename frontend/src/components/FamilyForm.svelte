<script lang="ts">
  import { untrack } from 'svelte';
  import { familyToInput } from '../lib/actions';
  import { api } from '../lib/api/client';
  import { fullName } from '../lib/format';
  import { FAMILY_FACT_LABELS, KIND_LABELS, L, RELATION_LABELS } from '../lib/labels.de';
  import { listPlaces } from '../lib/api/places';
  import type { Family, FamilyFact, FamilyInput, FuzzyDate, Place, Tree } from '../lib/types';
  import DateInput from './DateInput.svelte';
  import FactCitations from './FactCitations.svelte';
  import { trackUnsaved } from '../lib/unsaved';
  import PlaceInput from './PlaceInput.svelte';

  interface Props {
    family: Family;
    tree: Tree;
    onsaved: () => void;
    ondeleted: () => void;
    onclose: () => void;
    /** Anzahl Belege einer Angabe hat sich geändert (Belege speichern sofort). */
    oncitationcount?: (fact: FamilyFact, count: number) => void;
  }
  let { family, tree, onsaved, ondeleted, onclose, oncitationcount }: Props = $props();

  // Startwert bewusst einmalig (untrack): Das Formular wird pro Datensatz neu erzeugt.
  let form = $state<FamilyInput>(untrack(() => familyToInput(family)));
  const savedForm = untrack(() => JSON.stringify(form));
  $effect(() => trackUnsaved(() => JSON.stringify(form) !== savedForm));
  let invalid = $state({ marriage_date: false, end_date: false });
  let error = $state('');
  let busy = $state(false);

  // Ortsverzeichnis für die Vorschläge (Plan 19) – ohne Liste geht das Feld trotzdem.
  let places = $state<Place[]>([]);
  listPlaces()
    .then((list) => (places = list))
    .catch(() => {});

  function nameOf(id: number | null): string {
    const person = id === null ? undefined : tree.persons.find((p) => p.id === id);
    return person ? fullName(person) : L.unknownPerson;
  }

  function setDate(field: 'marriage_date' | 'end_date', value: FuzzyDate | null | undefined) {
    invalid[field] = value === undefined;
    if (value !== undefined) form[field] = value;
  }

  async function run(task: () => Promise<unknown>, done: () => void) {
    busy = true;
    error = '';
    try {
      await task();
      done();
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    } finally {
      busy = false;
    }
  }

  const save = () =>
    run(
      () =>
        api.updateFamily(family.id, {
          ...form,
          marriage_place: form.marriage_place?.trim() || null,
        }),
      onsaved,
    );

  function remove() {
    if (confirm(L.confirmDeleteFamily)) run(() => api.deleteFamily(family.id), ondeleted);
  }
</script>

<form
  class="panel"
  onsubmit={(e) => {
    e.preventDefault();
    save();
  }}
>
  <header>
    <h2>{L.family}</h2>
    <button type="button" class="icon" onclick={onclose} aria-label={L.close}>×</button>
  </header>

  <p><strong>{nameOf(form.partner1_id)}</strong> &amp; <strong>{nameOf(form.partner2_id)}</strong></p>

  {#if family.warnings.length}
    <ul class="warnings">
      {#each family.warnings as warning}<li>⚠ {warning.message}</li>{/each}
    </ul>
  {/if}

  {#snippet cite(fact: FamilyFact)}
    <FactCitations
      owner={{ family_id: family.id }}
      {fact}
      label={FAMILY_FACT_LABELS[fact]}
      count={family.citation_counts?.[fact] ?? 0}
      oncount={(n) => oncitationcount?.(fact, n)}
    />
  {/snippet}

  <label>
    {L.kind}
    <select bind:value={form.kind}>
      {#each Object.entries(KIND_LABELS) as [key, text]}<option value={key}>{text}</option>{/each}
    </select>
  </label>
  {#if form.kind === 'marriage'}
    <DateInput
      label={L.marriage}
      value={form.marriage_date}
      onchange={(v) => setDate('marriage_date', v)}
    />
    <PlaceInput label={L.marriagePlace} bind:value={form.marriage_place} {places} />
    {@render cite('marriage')}
  {/if}
  <DateInput label={L.end} value={form.end_date} onchange={(v) => setDate('end_date', v)} />
  {@render cite('end')}

  <h3>{L.children}</h3>
  {#if form.children.length === 0}<p class="muted">{L.noChildren}</p>{/if}
  <ul class="children">
    {#each form.children as child (child.child_id)}
      <li>
        <span>{nameOf(child.child_id)}</span>
        <select bind:value={child.relation}>
          {#each Object.entries(RELATION_LABELS) as [key, text]}
            <option value={key}>{text}</option>
          {/each}
        </select>
        <button
          type="button"
          class="icon"
          aria-label={L.removeChild}
          onclick={() =>
            (form.children = form.children.filter((c) => c.child_id !== child.child_id))}
        >×</button>
      </li>
    {/each}
  </ul>

  <div class="general">{L.citations} – {FAMILY_FACT_LABELS.general}</div>
  {@render cite('general')}

  {#if error}<p class="error" role="alert">{error}</p>{/if}

  <div class="buttons">
    <button type="submit" disabled={busy || invalid.marriage_date || invalid.end_date}>
      {L.save}
    </button>
    <button type="button" class="danger" onclick={remove} disabled={busy}>{L.deleteFamily}</button>
  </div>
</form>

<style>
  .children { list-style: none; padding: 0; }
  .general { font-size: 0.85rem; color: var(--muted); }
  .children li { display: flex; gap: 0.4rem; align-items: center; margin-bottom: 0.3rem; }
  .children span { flex: 1; }
  .children select { width: 8rem; }
</style>
