<script lang="ts">
  // PDF-Berichte (Plan 22): Personenblatt, Ahnenliste, Nachkommenliste. Den Inhalt baut das
  // Backend; hier werden Bericht, Person und Optionen gewählt.
  import { untrack } from 'svelte';
  import { createReport, reportSummary } from '../lib/api/reports';
  import { fullName, lifeSpan } from '../lib/format';
  import { L } from '../lib/labels.de';
  import { defaultOptions, isList, validGenerations, type ReportKind } from '../lib/reports';
  import type { Person } from '../lib/types';
  import SearchBox from './SearchBox.svelte';

  interface Props {
    persons: Person[];
    /** Vorausgewählt, wenn das Panel aus dem Personenformular geöffnet wird. */
    personId?: number | null;
    onclose: () => void;
    /** Hinweis ohne Fehler, z. B. „Gespeichert: … (3 Seiten)“. */
    onnotice: (message: string) => void;
  }
  let { persons, personId = null, onclose, onnotice }: Props = $props();

  // Startwerte einmalig – das Panel wird je Aufruf neu erzeugt ({#key} in App.svelte).
  let options = $state(defaultOptions(untrack(() => personId)));
  let choosing = $state(untrack(() => personId === null));
  let livingMain = $state(false);
  let busy = $state(false);
  let error = $state('');

  const KINDS: { kind: ReportKind; label: string }[] = [
    { kind: 'person', label: L.reportKindPerson },
    { kind: 'ancestors', label: L.reportKindAncestors },
    { kind: 'descendants', label: L.reportKindDescendants },
  ];

  const person = $derived(persons.find((p) => p.id === options.personId) ?? null);
  const generationsError = $derived(
    isList(options.kind) ? validGenerations(options.generations) : null,
  );

  // Hinweis „Hauptperson gilt als lebend“ – entscheidet das Backend (domain/living.py).
  $effect(() => {
    const id = options.personId;
    livingMain = false;
    if (id === null) return;
    let current = true;
    reportSummary(id)
      .then((summary) => current && (livingMain = summary.living_main))
      .catch(() => {}); // nur ein Hinweis – Fehler zeigt spätestens „PDF erstellen“
    return () => {
      current = false;
    };
  });

  function pick(id: number) {
    options.personId = id;
    choosing = false;
  }

  async function run() {
    busy = true;
    error = '';
    try {
      const message = await createReport($state.snapshot(options));
      if (message) onnotice(message);
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    } finally {
      busy = false;
    }
  }
</script>

<div class="panel">
  <header>
    <h2>{L.reportTitle}</h2>
    <button class="icon" onclick={onclose} aria-label={L.close}>×</button>
  </header>

  <fieldset>
    <legend>{L.reportKind}</legend>
    {#each KINDS as k (k.kind)}
      <label class="choice">
        <input type="radio" name="report-kind" value={k.kind} bind:group={options.kind} disabled={busy} />
        {k.label}
      </label>
    {/each}
  </fieldset>
  <p class="muted small">{L.reportKindHint[options.kind]}</p>

  <div class="field">
    <span class="label">{L.reportPerson}</span>
    {#if person && !choosing}
      <div class="person">
        <span>
          <strong>{fullName(person)}</strong>
          {#if lifeSpan(person)}<span class="muted">{lifeSpan(person)}</span>{/if}
        </span>
        <button type="button" disabled={busy} onclick={() => (choosing = true)}>
          {L.reportChangePerson}
        </button>
      </div>
    {:else}
      <SearchBox
        {persons}
        onpick={pick}
        placeholder={L.reportSearchPlaceholder}
        wide
        autofocus={person !== null}
        oncancel={person ? () => (choosing = false) : undefined}
      />
    {/if}
  </div>

  {#if isList(options.kind)}
    <label class="field">
      <span class="label">{L.reportGenerations}</span>
      <input
        type="text"
        inputmode="numeric"
        class="generations"
        placeholder={L.reportGenerationsPlaceholder}
        bind:value={options.generations}
        disabled={busy}
        aria-invalid={generationsError !== null}
      />
    </label>
    {#if generationsError}<p class="error small">{generationsError}</p>{/if}
  {/if}

  <label class="choice">
    <input type="checkbox" bind:checked={options.photos} disabled={busy} />
    {L.reportPhotos}
  </label>
  <label class="choice">
    <input type="checkbox" bind:checked={options.sources} disabled={busy} />
    {L.reportSources}
  </label>
  <label class="choice">
    <input type="checkbox" bind:checked={options.notes} disabled={busy} />
    {L.reportNotes}
  </label>
  <label class="choice">
    <input type="checkbox" bind:checked={options.anonymizeLiving} disabled={busy} />
    {L.reportAnonymize}
  </label>
  {#if options.anonymizeLiving}
    <p class="muted small">{L.reportAnonymizeHint}</p>
    {#if livingMain}<p class="hint small">ℹ {L.reportLivingMain}</p>{/if}
  {/if}

  {#if error}<p class="error" role="alert">{error}</p>{/if}

  <button
    class="primary"
    disabled={busy || person === null || generationsError !== null}
    onclick={run}
  >
    {busy ? L.reportBusy : L.reportCreate}
  </button>
  {#if person === null}<p class="muted small">{L.reportChoosePerson}</p>{/if}
</div>

<style>
  .panel label.choice { display: flex; align-items: center; gap: 0.5rem; color: var(--text); font-size: 1rem; }
  .choice input { width: auto; }
  fieldset { border: none; margin: 0; padding: 0; display: grid; gap: 0.25rem; }
  legend { padding: 0; margin-bottom: 0.25rem; font-weight: 600; }
  .field { display: grid; gap: 0.25rem; margin: 0.6rem 0; }
  .label { font-weight: 600; }
  .person { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; }
  .person .muted { margin-left: 0.4rem; }
  .generations { width: 6rem; }
  .small { font-size: 0.85rem; }
  .hint { color: var(--text); }
  .primary { width: 100%; margin-top: 0.5rem; }
</style>
