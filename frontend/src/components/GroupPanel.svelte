<script lang="ts">
  // Seitenleiste für markierte Karten (Plan 6, Schritt 3): ausrichten und verteilen.
  import { L } from '../lib/labels.de';
  import type { AlignMode } from '../lib/tree/group';

  interface Props {
    count: number;
    onalign: (mode: AlignMode) => void;
    ondistribute: (axis: 'x' | 'y') => void;
    /** Kartenfarbe setzen; null entfernt sie. */
    oncolor: (color: string | null) => void;
    /** Markierte Personen löschen (fragt selbst nach). */
    ondelete: () => void;
    /** Markierung aufheben. */
    onclose: () => void;
  }
  let { count, onalign, ondistribute, oncolor, ondelete, onclose }: Props = $props();

  // Gut unterscheidbar auf hellen und farbigen Karten, auch im Ausdruck.
  const PALETTE = ['#d62728', '#ff7f0e', '#d4a600', '#2ca02c', '#17becf', '#1f77b4', '#9467bd', '#8c564b'];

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
  <h3>{L.groupColor}</h3>
  <div class="swatches">
    {#each PALETTE as color (color)}
      <button class="swatch" style:background={color} aria-label={color} title={color} onclick={() => oncolor(color)}
      ></button>
    {/each}
  </div>
  <div class="row">
    <label class="custom">
      {L.groupColorCustom}
      <input type="color" value="#1f77b4" onchange={(e) => oncolor(e.currentTarget.value)} />
    </label>
    <button onclick={() => oncolor(null)}>{L.groupColorRemove}</button>
  </div>

  <p class="hint">{L.groupHint}</p>

  <div class="buttons">
    <button class="danger" onclick={ondelete}>{L.groupDelete}</button>
  </div>
</div>

<style>
  .row { display: grid; grid-template-columns: repeat(auto-fit, minmax(0, 1fr)); gap: 0.4rem; margin-bottom: 0.4rem; }
  .swatches { display: grid; grid-template-columns: repeat(8, 1fr); gap: 0.3rem; margin-bottom: 0.5rem; }
  .swatch { height: 1.8rem; padding: 0; border: 1px solid var(--card-stroke); border-radius: 4px; }
  .custom { display: flex; align-items: center; gap: 0.4rem; margin: 0; }
  .custom input { width: 2.5rem; height: 1.8rem; padding: 0; }
  .hint { font-size: 0.85rem; color: var(--muted); }
</style>
