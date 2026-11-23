<script lang="ts">
  // Quelle wählen (Suche) oder neu anlegen (Plan 18).
  import { onMount } from 'svelte';
  import { createSource, listSources } from '../lib/api/sources';
  import { L } from '../lib/labels.de';
  import { filterSources } from '../lib/sources';
  import type { Source, SourceInput } from '../lib/types';

  interface Props {
    onpick: (source: Source) => void;
    oncancel: () => void;
  }
  let { onpick, oncancel }: Props = $props();

  let sources = $state<Source[]>([]);
  let query = $state('');
  let creating = $state<SourceInput | null>(null);
  let error = $state('');
  let busy = $state(false);
  const hits = $derived(filterSources(sources, query));

  onMount(async () => {
    try {
      sources = await listSources();
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    }
  });

  function startNew() {
    creating = {
      title: query.trim(),
      author: null,
      repository: null,
      call_number: null,
      url: null,
      note: null,
    };
  }

  async function saveNew() {
    if (!creating) return;
    busy = true;
    error = '';
    try {
      onpick(await createSource(creating));
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    } finally {
      busy = false;
    }
  }
</script>

<!-- Enter darf nicht das umgebende Personenformular abschicken -->
<!-- svelte-ignore a11y_no_static_element_interactions -->
<div
  class="picker"
  onkeydown={(e) => {
    if (e.key === 'Enter' && e.target instanceof HTMLInputElement) e.preventDefault();
  }}
>
  {#if creating}
    <label>{L.sourceTitle}<input bind:value={creating.title} required /></label>
    <label>{L.sourceAuthor}<input bind:value={creating.author} /></label>
    <label>{L.sourceRepository}<input bind:value={creating.repository} /></label>
    <label>{L.sourceCallNumber}<input bind:value={creating.call_number} /></label>
    <label>{L.sourceUrl}<input type="url" bind:value={creating.url} /></label>
    <label>{L.sourceNote}<textarea rows="2" bind:value={creating.note}></textarea></label>
    <div class="row">
      <button type="button" disabled={busy || !creating.title.trim()} onclick={saveNew}>
        {L.save}
      </button>
      <button type="button" onclick={() => (creating = null)}>{L.cancel}</button>
    </div>
  {:else}
    <!-- svelte-ignore a11y_autofocus -->
    <input placeholder={L.sourceSearch} bind:value={query} autofocus />
    {#if hits.length}
      <div class="hint">{L.existingSources}</div>
      <ul>
        {#each hits as source (source.id)}
          <li>
            <button type="button" class="hit" onclick={() => onpick(source)}>
              <span class="text">
                <span>{source.title}</span>
                {#if source.repository || source.call_number}
                  <small>{[source.repository, source.call_number].filter(Boolean).join(', ')}</small>
                {/if}
              </span>
              <span class="arrow" aria-hidden="true">›</span>
            </button>
          </li>
        {/each}
      </ul>
    {:else if query.trim() && sources.length}
      <div class="hint">{L.noSourceHits}</div>
    {/if}
    <div class="row">
      <button type="button" onclick={startNew}>{L.newSource(query.trim())}</button>
      <button type="button" onclick={oncancel}>{L.cancel}</button>
    </div>
  {/if}
  {#if error}<p class="error" role="alert">{error}</p>{/if}
</div>

<style>
  .picker { display: flex; flex-direction: column; gap: 0.3rem; }
  .hint { font-size: 0.8rem; color: var(--muted); margin-top: 0.2rem; }
  /* Auswahlliste – bewusst anders als die fett gesetzten Titel vorhandener Belege */
  ul {
    list-style: none;
    padding: 0;
    margin: 0;
    max-height: 14rem;
    overflow-y: auto;
    border: 1px solid var(--card-stroke);
    border-radius: 6px;
    background: var(--panel);
  }
  li + li { border-top: 1px solid var(--card-stroke); }
  .hit {
    width: 100%;
    text-align: left;
    display: flex;
    align-items: center;
    gap: 0.4rem;
    background: none;
    border: none;
    border-radius: 0;
    padding: 0.35rem 0.5rem;
  }
  .hit .text { flex: 1; display: flex; flex-direction: column; min-width: 0; }
  .hit:hover, .hit:focus-visible { background: var(--bg); }
  .hit small { color: var(--muted); }
  .arrow { color: var(--muted); font-size: 1.1rem; }
  .row { display: flex; gap: 0.4rem; flex-wrap: wrap; }
</style>
