<script lang="ts">
  import { untrack } from 'svelte';
  import { formatPartialDate, parsePartialDate } from '../lib/format';
  import { L, QUALIFIER_LABELS } from '../lib/labels.de';
  import type { FuzzyDate, Qualifier } from '../lib/types';

  interface Props {
    label: string;
    value: FuzzyDate | null;
    /** null = kein Datum, undefined = Eingabe ungültig (Speichern sperren). */
    onchange: (value: FuzzyDate | null | undefined) => void;
  }
  let { label, value, onchange }: Props = $props();

  // Startwerte aus dem Datensatz; danach führt das Feld seinen eigenen Zustand.
  // Die Formulare werden bei jedem Datensatzwechsel neu erzeugt ({#key} in App.svelte).
  const initial = untrack(() => value);
  let qualifier = $state<Qualifier>(initial?.qualifier ?? 'exact');
  let first = $state(initial ? formatPartialDate(initial.date1) : '');
  let second = $state(initial?.date2 ? formatPartialDate(initial.date2) : '');
  let error = $state('');

  function emit() {
    try {
      const date1 = parsePartialDate(first);
      if (!date1) {
        error = '';
        onchange(null);
        return;
      }
      const date2 = qualifier === 'between' ? parsePartialDate(second) : null;
      if (qualifier === 'between' && !date2) {
        error = L.secondDateMissing;
        onchange(undefined);
        return;
      }
      error = '';
      onchange({ qualifier, date1, date2 });
    } catch (e) {
      error = (e as Error).message;
      onchange(undefined);
    }
  }
</script>

<fieldset>
  <legend>{label}</legend>
  <div class="row">
    <select bind:value={qualifier} onchange={emit} aria-label="{label}: Genauigkeit">
      {#each Object.entries(QUALIFIER_LABELS) as [key, text]}
        <option value={key}>{text}</option>
      {/each}
    </select>
    <input bind:value={first} oninput={emit} placeholder={L.datePlaceholder} aria-label={label} />
    {#if qualifier === 'between'}
      <span>{L.and}</span>
      <input
        bind:value={second}
        oninput={emit}
        placeholder={L.datePlaceholder}
        aria-label="{label} bis"
      />
    {/if}
  </div>
  {#if error}<p class="error">{error}</p>{/if}
</fieldset>

<style>
  fieldset { border: none; padding: 0; margin: 0 0 0.6rem; }
  legend { font-size: 0.85rem; color: var(--muted); padding: 0; }
  .row { display: flex; gap: 0.4rem; align-items: center; }
  select { width: 7rem; flex: none; }
  .error { margin: 0.2rem 0 0; font-size: 0.85rem; }
</style>
