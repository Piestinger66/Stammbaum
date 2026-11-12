<script lang="ts">
  // Seitenleiste für markierte Karten (Plan 6, Schritt 3): ausrichten und verteilen.
  import { L } from '../lib/labels.de';
  import type { AlignMode } from '../lib/tree/group';

  interface Props {
    count: number;
    onalign: (mode: AlignMode) => void;
    ondistribute: (axis: 'x' | 'y') => void;
    /** Markierung aufheben. */
    onclose: () => void;
  }
  let { count, onalign, ondistribute, onclose }: Props = $props();

  const ROWS: AlignMode[][] = [
    ['left', 'hcenter', 'right'],
    ['top', 'vcenter', 'bottom'],
  ];
</script>

<div class="panel">
  <header>
    <h2>{L.groupTitle(count)}</h2>
    <button class="icon" onclick={onclose} aria-label={L.groupClear} title={L.groupClear}>×</button>
  </header>

  <h3>{L.groupAlign}</h3>
  {#each ROWS as row, i (i)}
    <div class="row">
      {#each row as mode (mode)}
        <button onclick={() => onalign(mode)}>{L.alignModes[mode]}</button>
      {/each}
    </div>
  {/each}

  <h3>{L.groupDistribute}</h3>
  <div class="row">
    <button disabled={count < 3} onclick={() => ondistribute('x')}>{L.distributeX}</button>
    <button disabled={count < 3} onclick={() => ondistribute('y')}>{L.distributeY}</button>
  </div>
  <p class="hint">{L.groupHint}</p>
</div>

<style>
  .row { display: grid; grid-template-columns: repeat(auto-fit, minmax(0, 1fr)); gap: 0.4rem; margin-bottom: 0.4rem; }
  .hint { font-size: 0.85rem; color: var(--muted); }
</style>
