<script lang="ts">
  import { createBackup, exportGedcom } from '../lib/api/files';
  import { L } from '../lib/labels.de';
  import type { Person } from '../lib/types';
  import SearchBox from './SearchBox.svelte';

  interface Props {
    persons: Person[];
    canExpandAll: boolean;
    onnewperson: () => void;
    onappearance: () => void;
    onfit: () => void;
    onexpandall: () => void;
    onsearchpick: (personId: number) => void;
    onerror: (message: string) => void;
    /** Hinweis ohne Fehler, z. B. „Gespeichert als …“ im Programmfenster. */
    onnotice: (message: string) => void;
  }
  let {
    persons,
    canExpandAll,
    onnewperson,
    onappearance,
    onfit,
    onexpandall,
    onsearchpick,
    onerror,
    onnotice,
  }: Props = $props();

  async function run(task: () => Promise<string | null>) {
    try {
      const message = await task();
      if (message) onnotice(message);
    } catch (e) {
      onerror(e instanceof Error ? e.message : String(e));
    }
  }
</script>

<header class="toolbar">
  <h1>{L.appTitle}</h1>
  <SearchBox {persons} onpick={onsearchpick} />
  <div class="actions">
    <button onclick={onnewperson}>{L.newPerson}</button>
    <button onclick={onfit}>{L.fitView}</button>
    <button onclick={onexpandall} disabled={!canExpandAll}>{L.expandAll}</button>
    <button onclick={onappearance}>{L.appearance}</button>
    <button onclick={() => run(exportGedcom)}>{L.exportGedcom}</button>
    <button onclick={() => run(createBackup)}>{L.backup}</button>
  </div>
</header>

<style>
  .toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    padding: 0.5rem 1rem;
    background: var(--panel);
    border-bottom: 1px solid var(--card-stroke);
  }
  h1 { font-size: 1.2rem; margin: 0; color: var(--accent); }
  .actions { display: flex; gap: 0.5rem; flex-wrap: wrap; }
</style>
