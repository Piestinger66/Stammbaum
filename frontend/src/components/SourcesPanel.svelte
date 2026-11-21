<script lang="ts">
  // Übersicht „Quellen“ (Plan 18, Tranche D): alle Quellen suchen, bearbeiten, sehen wo sie
  // verwendet werden (mit Sprung zur Person/Familie) und unbenutzte löschen.
  import { onMount } from 'svelte';
  import {
    createSource,
    deleteSource,
    listSources,
    sourceUses,
    updateSource,
  } from '../lib/api/sources';
  import { FACT_LABELS, FAMILY_FACT_LABELS, L } from '../lib/labels.de';
  import { filterSources, safeLink } from '../lib/sources';
  import type { Source, SourceInput, SourceUse } from '../lib/types';

  interface Props {
    onpickperson: (id: number) => void;
    onpickfamily: (id: number) => void;
    onclose: () => void;
  }
  let { onpickperson, onpickfamily, onclose }: Props = $props();

  let sources = $state<Source[]>([]);
  let query = $state('');
  /** Gewählte Quelle (id null = neu) mit Bearbeitungsstand und Verwendungen. */
  let current = $state<{ id: number | null; form: SourceInput; uses: SourceUse[] } | null>(null);
  let error = $state('');
  let busy = $state(false);
  const hits = $derived(filterSources(sources, query, Infinity));

  async function run(task: () => Promise<void>) {
    busy = true;
    error = '';
    try {
      await task();
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    } finally {
      busy = false;
    }
  }

  const load = async () => {
    sources = await listSources();
  };
  onMount(() => run(load));

  const inputOf = (s: Source): SourceInput => ({
    title: s.title,
    author: s.author,
    repository: s.repository,
    call_number: s.call_number,
    url: s.url,
    note: s.note,
  });

  function open(source: Source) {
    run(async () => {
      current = { id: source.id, form: inputOf(source), uses: await sourceUses(source.id) };
    });
  }

  function startNew() {
    const form: SourceInput = {
      title: query.trim(),
      author: null,
      repository: null,
      call_number: null,
      url: null,
      note: null,
    };
    current = { id: null, form, uses: [] };
  }

  function save() {
    const c = current;
    if (!c) return;
    run(async () => {
      const saved = c.id === null ? await createSource(c.form) : await updateSource(c.id, c.form);
      await load();
      current = { id: saved.id, form: inputOf(saved), uses: c.uses };
    });
  }

  function remove() {
    const c = current;
    if (!c || c.id === null || !confirm(L.confirmDeleteSource(c.form.title))) return;
    const id = c.id;
    run(async () => {
      await deleteSource(id);
      current = null;
      await load();
    });
  }

  const factLabel = (use: SourceUse) =>
    use.person_id !== null
      ? FACT_LABELS[use.fact as keyof typeof FACT_LABELS]
      : FAMILY_FACT_LABELS[use.fact as keyof typeof FAMILY_FACT_LABELS];

  function jump(use: SourceUse) {
    if (use.person_id !== null) onpickperson(use.person_id);
    else if (use.family_id !== null) onpickfamily(use.family_id);
  }
</script>

<div class="panel">
  <header>
    <h2>{L.sources}</h2>
    <button type="button" class="icon" onclick={onclose} aria-label={L.close}>×</button>
  </header>

  {#if current}
    {@const link = safeLink(current.form.url)}
    <button type="button" class="back" onclick={() => (current = null)}>← {L.allSources}</button>
    <form
      onsubmit={(e) => {
        e.preventDefault();
        save();
      }}
    >
      <label>{L.sourceTitle}<input bind:value={current.form.title} required /></label>
      <label>{L.sourceAuthor}<input bind:value={current.form.author} /></label>
      <label>{L.sourceRepository}<input bind:value={current.form.repository} /></label>
      <label>{L.sourceCallNumber}<input bind:value={current.form.call_number} /></label>
      <label>{L.sourceUrl}<input type="url" bind:value={current.form.url} /></label>
      {#if link}
        <a href={link} target="_blank" rel="noopener noreferrer">{L.openLink} ↗</a>
      {/if}
      <label>{L.sourceNote}<textarea rows="3" bind:value={current.form.note}></textarea></label>
      <div class="buttons">
        <button type="submit" disabled={busy || !current.form.title.trim()}>{L.save}</button>
        {#if current.id !== null}
          <button
            type="button"
            class="danger"
            disabled={busy || current.uses.length > 0}
            title={current.uses.length > 0 ? L.sourceInUse : undefined}
            onclick={remove}
          >
            {L.delete}
          </button>
        {/if}
      </div>
    </form>

    {#if current.id !== null}
      <h3>{L.sourceUsedAt(current.uses.length)}</h3>
      <ul class="uses">
        {#each current.uses as use (use.citation_id)}
          <li>
            <button type="button" class="link" onclick={() => jump(use)}>
              <span><strong>{use.owner_name}</strong> · {factLabel(use)}</span>
              {#if use.page}<small>{use.page}</small>{/if}
            </button>
          </li>
        {/each}
      </ul>
      {#if current.uses.length > 0}<p class="muted">{L.sourceInUse}</p>{/if}
    {/if}
  {:else}
    <input type="search" placeholder={L.sourceSearch} bind:value={query} />
    {#if sources.length === 0 && !busy}<p class="muted">{L.noSources}</p>{/if}
    <ul class="list">
      {#each hits as source (source.id)}
        <li>
          <button type="button" class="link" onclick={() => open(source)}>
            <strong>{source.title}</strong>
            <small>
              {[source.repository, source.call_number].filter(Boolean).join(', ')}
              {source.repository || source.call_number ? ' · ' : ''}{L.sourceUses(source.uses)}
            </small>
          </button>
        </li>
      {/each}
    </ul>
    <button type="button" onclick={startNew}>{L.newSource(query.trim())}</button>
  {/if}

  {#if error}<p class="error" role="alert">{error}</p>{/if}
</div>

<style>
  form { display: flex; flex-direction: column; }
  .back { align-self: flex-start; margin-bottom: 0.6rem; }
  ul { list-style: none; padding: 0; margin: 0.5rem 0; }
  .link {
    width: 100%;
    text-align: left;
    display: flex;
    flex-direction: column;
    background: none;
    border: none;
    border-bottom: 1px solid var(--card-stroke);
    border-radius: 0;
    padding: 0.4rem 0.2rem;
  }
  .link:hover, .link:focus-visible { background: var(--bg); }
  .link small { color: var(--muted); }
  h3 { margin: 1rem 0 0.2rem; font-size: 1rem; }
</style>
