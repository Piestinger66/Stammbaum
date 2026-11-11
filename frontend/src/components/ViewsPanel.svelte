<script lang="ts">
  import { L } from '../lib/labels.de';
  import type { View } from '../lib/types';

  interface Props {
    views: View[];
    viewId: number | null;
    onselect: (id: number) => void;
    oncreate: () => void;
    oncopy: (view: View) => void;
    onrename: (view: View, name: string) => void;
    ondelete: (view: View) => void;
    onclose: () => void;
  }
  let { views, viewId, onselect, oncreate, oncopy, onrename, ondelete, onclose }: Props = $props();

  /** Namen beim Verlassen des Feldes speichern; leer → alten Namen wiederherstellen. */
  function commitName(view: View, input: HTMLInputElement) {
    const name = input.value.trim();
    if (name === '') input.value = view.name;
    else if (name !== view.name) onrename(view, name);
  }
</script>

<div class="panel">
  <header>
    <h2>{L.views}</h2>
    <button class="icon" onclick={onclose} aria-label={L.close}>×</button>
  </header>
  <p class="muted hint">{L.viewsHint}</p>

  <ul>
    {#each views as view (view.id)}
      <li class:current={view.id === viewId}>
        <input
          aria-label={L.viewName}
          value={view.name}
          maxlength="100"
          onfocus={() => onselect(view.id)}
          onblur={(e) => commitName(view, e.currentTarget)}
          onkeydown={(e) => e.key === 'Enter' && e.currentTarget.blur()}
        />
        <div class="row">
          {#if view.id === viewId}<small>{L.current}</small>{/if}
          <button onclick={() => oncopy(view)}>{L.copyView}</button>
          <button
            class="danger"
            disabled={views.length <= 1}
            onclick={() => confirm(L.confirmDeleteView(view.name)) && ondelete(view)}
          >
            {L.deleteView}
          </button>
        </div>
      </li>
    {/each}
  </ul>

  <div class="buttons">
    <button onclick={oncreate}>{L.newView}</button>
  </div>
</div>

<style>
  .hint { font-size: 0.85rem; }
  ul { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 0.6rem; }
  li { padding: 0.5rem; border: 1px solid transparent; border-radius: 6px; }
  li.current { border-color: var(--selected); }
  .row { display: flex; justify-content: flex-end; align-items: center; gap: 0.4rem; margin-top: 0.3rem; }
  .row small { margin-right: auto; color: var(--accent); }
</style>
