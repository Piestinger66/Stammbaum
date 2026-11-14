<script lang="ts">
  // Sicherungen wiederherstellen und löschen (Plan 8). Nach dem Wiederherstellen wird die
  // ganze Seite neu geladen: Rückgängig-Verlauf, Ansichten und Farben gehören zum alten Stand.
  import { onMount } from 'svelte';
  import {
    deleteBackup,
    listBackups,
    restoreBackup,
    restoreFromFile,
  } from '../lib/api/backups';
  import {
    backupDate,
    formatSize,
    personsLabel,
    reasonLabel,
    type BackupInfo,
  } from '../lib/backups';
  import { nativeOpenDialog, pickZip } from '../lib/api/files';
  import { L } from '../lib/labels.de';

  interface Props {
    onclose: () => void;
  }
  let { onclose }: Props = $props();

  let backups = $state<BackupInfo[] | null>(null);
  let busy = $state(false);
  let restoring = $state(false);
  let error = $state('');
  let fileInput = $state<HTMLInputElement>();

  async function load() {
    try {
      backups = await listBackups();
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    }
  }
  onMount(load);

  async function restore(task: () => Promise<{ safety_backup: string }>) {
    busy = restoring = true;
    error = '';
    try {
      const { safety_backup } = await task();
      alert(L.restoreDone(safety_backup));
      location.reload();
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
      busy = restoring = false;
    }
  }

  function restoreEntry(backup: BackupInfo) {
    if (confirm(L.confirmRestore(backupDate(backup.created)))) {
      restore(() => restoreBackup(backup.name));
    }
  }

  function restoreChosen(file: File | null | undefined) {
    if (file && confirm(L.confirmRestoreFile(file.name))) restore(() => restoreFromFile(file));
  }

  function onFileChosen(e: Event) {
    const input = e.currentTarget as HTMLInputElement;
    const file = input.files?.[0];
    input.value = ''; // dieselbe Datei erneut wählbar machen
    restoreChosen(file);
  }

  // Im Programmfenster startet der native Öffnen-Dialog gleich bei den Sicherungen des
  // geöffneten Baums (Wunschliste 7); im Browser bleibt die normale Dateiauswahl.
  async function chooseOtherFile() {
    error = '';
    try {
      if (await nativeOpenDialog()) restoreChosen(await pickZip('backups'));
      else fileInput?.click();
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    }
  }

  async function remove(backup: BackupInfo) {
    if (!confirm(L.confirmDeleteBackup(backupDate(backup.created), reasonLabel(backup.reason)))) {
      return;
    }
    busy = true;
    error = '';
    try {
      await deleteBackup(backup.name);
      await load();
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    } finally {
      busy = false;
    }
  }
</script>

<div class="panel">
  <header>
    <h2>{L.restoreTitle}</h2>
    <button class="icon" onclick={onclose} aria-label={L.close} disabled={restoring}>×</button>
  </header>
  <p class="muted hint">{L.restoreHint}</p>

  {#if error}<p class="error">{error}</p>{/if}
  {#if restoring}<p class="running">{L.restoreRunning}</p>{/if}

  {#if backups === null}
    <p class="muted">{L.loading}</p>
  {:else if backups.length === 0}
    <p class="muted">{L.restoreEmpty}</p>
  {:else}
    <ul>
      {#each backups as backup (backup.name)}
        <li>
          <div class="info">
            <strong>{backupDate(backup.created)}</strong>
            <span class="muted">{reasonLabel(backup.reason)}</span>
            <span class="muted" class:damaged={backup.persons === null}>
              {personsLabel(backup.persons)} · {formatSize(backup.size)}
            </span>
          </div>
          <div class="row">
            <button
              disabled={busy || backup.persons === null}
              onclick={() => restoreEntry(backup)}
            >
              {L.restoreButton}
            </button>
            <button class="danger" disabled={busy} onclick={() => remove(backup)}>
              {L.delete}
            </button>
          </div>
        </li>
      {/each}
    </ul>
  {/if}

  <input bind:this={fileInput} type="file" accept=".zip,application/zip" hidden onchange={onFileChosen} />
  <button class="other" disabled={busy} onclick={chooseOtherFile}>{L.restoreOtherFile}</button>
  <p class="muted small">{L.restoreOtherFileHint}</p>
</div>

<style>
  ul { list-style: none; padding: 0; margin: 0 0 1rem; }
  li {
    padding: 0.5rem 0;
    border-bottom: 1px solid var(--card-stroke);
  }
  .info { display: flex; flex-direction: column; gap: 0.1rem; margin-bottom: 0.3rem; }
  .row { display: flex; gap: 0.4rem; }
  .damaged { color: var(--warning); }
  .running { font-weight: 600; }
  .other { width: 100%; }
  .small { font-size: 0.85rem; margin-top: 0.3rem; }
</style>
