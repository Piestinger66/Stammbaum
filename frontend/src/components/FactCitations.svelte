<script lang="ts">
  // Belege zu einer Angabe (Plan 18): Symbol „📎 n“, Klick klappt die Liste auf.
  // Alles wird sofort gespeichert – das Formular drumherum bleibt unberührt.
  import {
    citationsOf,
    createCitation,
    deleteCitation,
    deleteScan,
    updateCitation,
    uploadScan,
    type CitationOwner,
  } from '../lib/api/sources';
  import { L } from '../lib/labels.de';
  import { citationBadge } from '../lib/sources';
  import type { Citation, Fact, Source } from '../lib/types';
  import ImageViewer from './ImageViewer.svelte';
  import SourcePicker from './SourcePicker.svelte';

  interface Props {
    owner: CitationOwner;
    fact: Fact;
    label: string;
    /** Anzahl aus dem Baum – gilt, bis die Liste einmal geladen ist. */
    count: number;
  }
  let { owner, fact, label, count }: Props = $props();

  let open = $state(false);
  let citations = $state<Citation[] | null>(null);
  let adding = $state<{ source: Source | null; page: string; note: string } | null>(null);
  let editing = $state<{ id: number; page: string; note: string } | null>(null);
  let error = $state('');
  let busy = $state(false);
  let viewing = $state<{ src: string; alt: string } | null>(null);
  const shown = $derived(citations ? citations.length : count);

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

  const reload = async () => {
    citations = (await citationsOf(owner)).filter((c) => c.fact === fact);
  };

  function toggle() {
    open = !open;
    if (open && citations === null) run(reload);
  }

  const replace = (updated: Citation) => {
    citations = (citations ?? []).map((c) => (c.id === updated.id ? updated : c));
  };

  const text = (value: string) => value.trim() || null;

  function saveNew() {
    const draft = adding;
    if (!draft?.source) return;
    const source = draft.source;
    run(async () => {
      const created = await createCitation({
        ...owner,
        source_id: source.id,
        fact,
        page: text(draft.page),
        note: text(draft.note),
      });
      citations = [...(citations ?? []), created];
      adding = null;
    });
  }

  function saveEdit(citation: Citation) {
    const draft = editing;
    if (!draft) return;
    run(async () => {
      replace(
        await updateCitation(citation.id, {
          ...owner,
          source_id: citation.source_id,
          fact,
          page: text(draft.page),
          note: text(draft.note),
        }),
      );
      editing = null;
    });
  }

  function remove(citation: Citation) {
    if (!confirm(L.confirmDeleteCitation)) return;
    run(async () => {
      await deleteCitation(citation.id);
      citations = (citations ?? []).filter((c) => c.id !== citation.id);
    });
  }

  function onScanChosen(e: Event, citation: Citation) {
    const input = e.currentTarget as HTMLInputElement;
    const files = [...(input.files ?? [])];
    input.value = '';
    run(async () => {
      for (const file of files) replace(await uploadScan(citation.id, file));
    });
  }

  function removeScan(citation: Citation, scanId: number) {
    if (confirm(L.confirmRemoveScan)) run(async () => replace(await deleteScan(citation.id, scanId)));
  }
</script>

<div class="fact">
  <button
    type="button"
    class="badge"
    class:has={shown > 0}
    aria-expanded={open}
    title={L.citationsFor(label)}
    onclick={toggle}
  >
    {citationBadge(shown)}
  </button>
</div>

{#if open}
  <!-- Enter darf nicht das umgebende Formular abschicken -->
  <!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
  <section
    class="citations"
    aria-label={L.citationsFor(label)}
    onkeydown={(e) => {
      if (e.key === 'Enter' && e.target instanceof HTMLInputElement) e.preventDefault();
    }}
  >
    <h4>{L.citationsFor(label)}</h4>
    {#if citations?.length === 0 && !adding}<p class="muted">{L.noCitations}</p>{/if}
    {#each citations ?? [] as citation (citation.id)}
      <article>
        <strong>{citation.source_title}</strong>
        {#if editing?.id === citation.id}
          <label>{L.page}<input bind:value={editing.page} placeholder={L.pageHint} /></label>
          <label>{L.citationNote}<textarea rows="2" bind:value={editing.note}></textarea></label>
          <div class="row">
            <button type="button" disabled={busy} onclick={() => saveEdit(citation)}>{L.save}</button>
            <button type="button" onclick={() => (editing = null)}>{L.cancel}</button>
          </div>
        {:else}
          {#if citation.page}<div>{citation.page}</div>{/if}
          {#if citation.note}<div class="muted note">{citation.note}</div>{/if}
        {/if}
        {#if citation.images.length}
          <div class="scans">
            {#each citation.images as image, i (image.id)}
              <span class="scan">
                <button
                  type="button"
                  class="thumb"
                  onclick={() => (viewing = { src: image.url, alt: L.scanAlt(i + 1) })}
                >
                  <img src={image.thumb_url} alt={L.scanAlt(i + 1)} />
                </button>
                <button
                  type="button"
                  class="icon"
                  aria-label={L.removeScan}
                  title={L.removeScan}
                  disabled={busy}
                  onclick={() => removeScan(citation, image.id)}>×</button
                >
              </span>
            {/each}
          </div>
        {/if}
        {#if editing?.id !== citation.id}
          <div class="row">
            <label class="file">
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                multiple
                hidden
                disabled={busy}
                onchange={(e) => onScanChosen(e, citation)}
              />
              <span class="button">{L.addScan}</span>
            </label>
            <button
              type="button"
              disabled={busy}
              onclick={() =>
                (editing = { id: citation.id, page: citation.page ?? '', note: citation.note ?? '' })}
            >
              {L.editCitation}
            </button>
            <button type="button" class="danger" disabled={busy} onclick={() => remove(citation)}>
              {L.deleteCitation}
            </button>
          </div>
        {/if}
      </article>
    {/each}

    {#if adding}
      {#if adding.source === null}
        <SourcePicker
          onpick={(source) => adding && (adding.source = source)}
          oncancel={() => (adding = null)}
        />
      {:else}
        <article>
          <strong>{adding.source.title}</strong>
          <!-- svelte-ignore a11y_autofocus -->
          <label>{L.page}<input bind:value={adding.page} placeholder={L.pageHint} autofocus /></label>
          <label>{L.citationNote}<textarea rows="2" bind:value={adding.note}></textarea></label>
          <div class="row">
            <button type="button" disabled={busy} onclick={saveNew}>{L.save}</button>
            <button type="button" onclick={() => (adding = null)}>{L.cancel}</button>
          </div>
        </article>
      {/if}
    {:else if citations !== null}
      <button type="button" onclick={() => (adding = { source: null, page: '', note: '' })}>
        {L.addCitation}
      </button>
    {/if}
    {#if error}<p class="error" role="alert">{error}</p>{/if}
  </section>
{/if}

{#if viewing}
  <ImageViewer src={viewing.src} alt={viewing.alt} onclose={() => (viewing = null)} />
{/if}

<style>
  .fact { display: flex; justify-content: flex-end; margin: -0.2rem 0 0.3rem; }
  .badge {
    font-size: 0.8rem;
    padding: 0.05rem 0.45rem;
    color: var(--muted);
    background: none;
  }
  .badge.has { color: var(--text); font-weight: 600; }
  .citations {
    border-left: 3px solid var(--accent);
    padding: 0.3rem 0 0.4rem 0.6rem;
    margin: 0 0 0.8rem;
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
  }
  h4 { margin: 0; font-size: 0.9rem; }
  article {
    display: flex;
    flex-direction: column;
    gap: 0.25rem;
    padding-bottom: 0.4rem;
    border-bottom: 1px solid var(--card-stroke);
  }
  .note { white-space: pre-wrap; font-size: 0.85rem; }
  .scans { display: flex; flex-wrap: wrap; gap: 0.4rem; }
  .scan { position: relative; }
  .scan img {
    height: 64px;
    width: auto;
    border: 1px solid var(--card-stroke);
    border-radius: 4px;
    display: block;
  }
  .thumb { padding: 0; border: none; background: none; display: block; cursor: zoom-in; }
  .scan button.icon { position: absolute; top: -6px; right: -6px; padding: 0 0.3rem; line-height: 1.2; }
  .row { display: flex; gap: 0.4rem; flex-wrap: wrap; align-items: center; }
  /* hebt `.panel label` aus app.css auf (kleinere Schrift, Abstand unten) */
  .file { cursor: pointer; display: inline-block; margin: 0; font-size: inherit; color: inherit; }
  /* wie button in app.css – das Dateifeld selbst ist versteckt */
  .file .button {
    display: inline-block;
    padding: 0.35rem 0.8rem;
    border: 1px solid var(--card-stroke);
    border-radius: 6px;
    background: var(--panel);
    color: var(--text);
  }
</style>
