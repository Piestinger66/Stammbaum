<script lang="ts">
  // Name des geöffneten Stammbaums oben links; Klick öffnet die Auswahl (Plan 10).
  import { L } from '../lib/labels.de';
  import { currentTree, type TreeAction, type TreeInfo } from '../lib/trees';

  interface Props {
    trees: TreeInfo[];
    onopen: (tree: TreeInfo) => void;
    onaction: (action: TreeAction) => void;
    /** „Testfamilie laden …“ (Plan 11) */
    ontestfamily: () => void;
  }
  let { trees, onopen, onaction, ontestfamily }: Props = $props();

  let open = $state(false);
  let root = $state<HTMLElement>();
  const current = $derived(currentTree(trees));

  function choose(run: () => void) {
    open = false;
    run();
  }

  // Schließen bei Klick daneben oder Escape.
  function onwindowclick(e: MouseEvent) {
    if (open && root && !root.contains(e.target as Node)) open = false;
  }
  function onwindowkey(e: KeyboardEvent) {
    if (open && e.key === 'Escape') open = false;
  }
</script>

<svelte:window onclick={onwindowclick} onkeydown={onwindowkey} />

<div class="tree-menu" bind:this={root}>
  <button
    class="title"
    aria-haspopup="menu"
    aria-expanded={open}
    title={L.treeMenu}
    onclick={() => (open = !open)}
  >
    <h1>{current?.name ?? L.appTitle}</h1>
    <span aria-hidden="true">▾</span>
  </button>

  {#if open}
    <div class="menu" role="menu">
      {#each trees as tree (tree.id)}
        <button
          role="menuitemradio"
          aria-checked={tree.current}
          class:current={tree.current}
          onclick={() => choose(() => !tree.current && onopen(tree))}
        >
          <span class="check" aria-hidden="true">{tree.current ? '✓' : ''}</span>{tree.name}
        </button>
      {/each}
      <hr />
      <button role="menuitem" onclick={() => choose(() => onaction('new'))}>{L.treeNew}</button>
      <button role="menuitem" onclick={() => choose(() => onaction('backup'))}>
        {L.treeFromBackup}
      </button>
      <button role="menuitem" onclick={() => choose(() => onaction('gedcom'))}>
        {L.treeFromGedcom}
      </button>
      <button role="menuitem" onclick={() => choose(ontestfamily)}>{L.testfamilyLoad}</button>
      <button role="menuitem" onclick={() => choose(() => onaction('rename'))}>
        {L.treeRename}
      </button>
      <button role="menuitem" onclick={() => choose(() => onaction('delete'))}>
        {L.treeDelete}
      </button>
    </div>
  {/if}
</div>

<style>
  .tree-menu { position: relative; }
  .title {
    display: flex;
    align-items: center;
    gap: 0.35rem;
    background: none;
    border: 1px solid transparent;
    padding: 0.2rem 0.4rem;
    color: var(--accent);
    max-width: 20rem;
  }
  .title:hover { border-color: var(--card-stroke); }
  h1 {
    font-size: 1.2rem;
    margin: 0;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .menu {
    position: absolute;
    top: calc(100% + 0.25rem);
    left: 0;
    z-index: 20;
    min-width: 16rem;
    display: flex;
    flex-direction: column;
    padding: 0.3rem;
    background: var(--panel);
    border: 1px solid var(--card-stroke);
    border-radius: 6px;
    box-shadow: 0 4px 16px rgb(0 0 0 / 0.15);
  }
  .menu button {
    text-align: left;
    background: none;
    border: none;
    padding: 0.35rem 0.5rem;
  }
  .menu button:hover { background: var(--card-stroke); }
  .menu .current { font-weight: 600; }
  .check { display: inline-block; width: 1.2rem; }
  hr { width: 100%; border: none; border-top: 1px solid var(--card-stroke); margin: 0.3rem 0; }
</style>
