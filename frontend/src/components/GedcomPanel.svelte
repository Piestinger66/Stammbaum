<script lang="ts">
  // GEDCOM exportieren mit Datenschutz-Filter (Plan 9). Wer als lebend gilt, entscheidet allein
  // das Backend (domain/living.py) – hier wird nur die Zählung angezeigt.
  import { onMount } from 'svelte';
  import { exportGedcom, gedcomSummary, type GedcomVersion } from '../lib/api/files';
  import { L } from '../lib/labels.de';

  interface Props {
    onclose: () => void;
    /** Hinweis ohne Fehler, z. B. „Gespeichert als …“ im Programmfenster. */
    onnotice: (message: string) => void;
  }
  let { onclose, onnotice }: Props = $props();

  // Bei jedem Öffnen an – damit nie aus Versehen eine vollständige Datei hinausgeht.
  let anonymize = $state(true);
  // Plan 16: Standard bleibt die reine 5.5.1-Datei wie bisher; Fotos nur auf Wunsch.
  let version = $state<GedcomVersion>('5.5.1');
  let photos = $state(false);
  let summary = $state<{ living: number; total: number } | null>(null);
  let busy = $state(false);
  let error = $state('');

  onMount(async () => {
    try {
      summary = await gedcomSummary();
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    }
  });

  async function run() {
    busy = true;
    error = '';
    try {
      const message = await exportGedcom({ anonymizeLiving: anonymize, version, photos });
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
    <h2>{L.gedcomTitle}</h2>
    <button class="icon" onclick={onclose} aria-label={L.close}>×</button>
  </header>
  <p class="muted hint">{L.gedcomHint}</p>

  <fieldset>
    <legend>{L.gedcomFormat}</legend>
    <label class="choice">
      <input type="radio" name="gedcom-version" value="5.5.1" bind:group={version} disabled={busy} />
      {L.gedcomVersion551}
    </label>
    <label class="choice">
      <input type="radio" name="gedcom-version" value="7.0" bind:group={version} disabled={busy} />
      {L.gedcomVersion70}
    </label>
  </fieldset>
  <p class="muted small">{L.gedcomFormatHint}</p>

  <label class="choice">
    <input type="checkbox" bind:checked={photos} disabled={busy} />
    {L.gedcomPhotos}
  </label>
  {#if photos}<p class="muted small">{L.gedcomPhotosHint(version)}</p>{/if}

  <label class="choice">
    <input type="checkbox" bind:checked={anonymize} disabled={busy} />
    {L.gedcomAnonymize}
  </label>
  {#if summary}
    <p class="muted">{L.gedcomLivingCount(summary.living, summary.total)}</p>
  {/if}
  <p class="muted small">{anonymize ? L.gedcomAnonymizeHint : L.gedcomCompleteHint}</p>

  {#if error}<p class="error" role="alert">{error}</p>{/if}

  <button class="primary" disabled={busy} onclick={run}>{L.gedcomExportButton}</button>
</div>

<style>
  .panel label.choice { display: flex; align-items: center; gap: 0.5rem; color: var(--text); font-size: 1rem; }
  .choice input { width: auto; }
  fieldset { border: none; margin: 0; padding: 0; display: grid; gap: 0.25rem; }
  legend { padding: 0; margin-bottom: 0.25rem; font-weight: 600; }
  .small { font-size: 0.85rem; }
  .primary { width: 100%; margin-top: 0.5rem; }
</style>
