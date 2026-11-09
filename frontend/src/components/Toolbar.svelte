<script lang="ts">
  import { createBackup, exportGedcom } from '../lib/api/files';
  import { L } from '../lib/labels.de';

  interface Props {
    onnewperson: () => void;
    onfit: () => void;
    onerror: (message: string) => void;
  }
  let { onnewperson, onfit, onerror }: Props = $props();

  async function run(task: () => Promise<void>) {
    try {
      await task();
    } catch (e) {
      onerror(e instanceof Error ? e.message : String(e));
    }
  }
</script>

<header class="toolbar">
  <h1>{L.appTitle}</h1>
  <div class="actions">
    <button onclick={onnewperson}>{L.newPerson}</button>
    <button onclick={onfit}>{L.fitView}</button>
    <button onclick={() => run(exportGedcom)}>{L.exportGedcom}</button>
    <button onclick={() => run(createBackup)}>{L.backup}</button>
  </div>
</header>

<style>
  .toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.5rem 1rem;
    background: var(--panel);
    border-bottom: 1px solid var(--card-stroke);
  }
  h1 { font-size: 1.2rem; margin: 0; color: var(--accent); }
  .actions { display: flex; gap: 0.5rem; flex-wrap: wrap; }
</style>
