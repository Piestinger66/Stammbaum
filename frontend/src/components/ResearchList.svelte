<script lang="ts">
  // Rechercheaufgaben einer Person (Plan 20). Wie die Belege sofort gespeichert – das Formular
  // drumherum bleibt unberührt. Abhaken geht direkt in der Liste.
  import { untrack } from 'svelte';
  import {
    createResearch,
    deleteResearch,
    researchOf,
    updateResearch,
  } from '../lib/api/research';
  import { L } from '../lib/labels.de';
  import { cleanInput, formatDay, openCount, PRIORITIES, sortTasks, taskInput } from '../lib/research';
  import type { ResearchTask, ResearchTaskInput } from '../lib/types';
  import { trackUnsaved } from '../lib/unsaved';

  interface Props {
    personId: number;
    /** Offene Aufgaben laut Baumdaten – Startwert, bis die Liste geladen ist. */
    count: number;
    /** Neue Zahl offener Aufgaben – damit Baumdaten (Kartenzeichen) aktuell bleiben. */
    oncount?: (count: number) => void;
  }
  let { personId, count, oncount }: Props = $props();

  let tasks = $state<ResearchTask[] | null>(null);
  let expanded = $state<number | null>(null);
  /** id null = neue Aufgabe */
  let draft = $state<{ id: number | null; input: ResearchTaskInput; original: string } | null>(
    null,
  );
  let busy = $state(false);
  let error = $state('');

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

  run(async () => {
    tasks = await researchOf(personId);
  });

  $effect(() => {
    const n = tasks ? openCount(tasks) : undefined;
    if (n !== undefined && n !== untrack(() => count)) untrack(() => oncount?.(n));
  });

  // Ungespeichert: neue Aufgabe mit Titel oder geänderte Aufgabe in Bearbeitung
  $effect(() =>
    trackUnsaved(() => {
      const d = draft;
      if (!d) return false;
      return d.id === null ? d.input.title.trim() !== '' : JSON.stringify(d.input) !== d.original;
    }),
  );

  const put = (saved: ResearchTask) => {
    const rest = (tasks ?? []).filter((t) => t.id !== saved.id);
    tasks = sortTasks([...rest, saved]);
  };

  function startNew() {
    const input: ResearchTaskInput = {
      person_id: personId,
      title: '',
      done: false,
      location: '',
      priority: 'normal',
      note: '',
    };
    draft = { id: null, input, original: JSON.stringify(input) };
  }

  function startEdit(task: ResearchTask) {
    const input = { ...taskInput(task), location: task.location ?? '', note: task.note ?? '' };
    draft = { id: task.id, input, original: JSON.stringify(input) };
  }

  function save() {
    const d = draft;
    if (!d || !d.input.title.trim()) return;
    run(async () => {
      const input = cleanInput(d.input);
      put(d.id === null ? await createResearch(input) : await updateResearch(d.id, input));
      draft = null;
    });
  }

  function toggle(task: ResearchTask) {
    run(async () => put(await updateResearch(task.id, { ...taskInput(task), done: !task.done })));
  }

  function remove(task: ResearchTask) {
    if (!confirm(L.confirmDeleteTask(task.title))) return;
    run(async () => {
      await deleteResearch(task.id);
      tasks = (tasks ?? []).filter((t) => t.id !== task.id);
      if (draft?.id === task.id) draft = null;
    });
  }
</script>

{#snippet editor()}
  {#if draft}
    <!-- Enter darf nicht das umgebende Personenformular abschicken -->
    <!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
    <div
      class="editor"
      role="group"
      aria-label={draft.id === null ? L.newTask : L.editTask}
      onkeydown={(e) => {
        if (e.key === 'Enter' && e.target instanceof HTMLInputElement) e.preventDefault();
      }}
    >
      <!-- svelte-ignore a11y_autofocus -->
      <label>{L.taskTitle}<input bind:value={draft.input.title} maxlength="300" autofocus /></label>
      <label>
        {L.taskLocation}
        <input bind:value={draft.input.location} maxlength="300" placeholder={L.taskLocationHint} />
      </label>
      <label>
        {L.taskPriority}
        <select bind:value={draft.input.priority}>
          {#each PRIORITIES as p}<option value={p}>{L.priority[p]}</option>{/each}
        </select>
      </label>
      <label>{L.taskNote}<textarea rows="3" bind:value={draft.input.note}></textarea></label>
      <div class="row">
        <button type="button" disabled={busy || !draft.input.title.trim()} onclick={save}>
          {L.save}
        </button>
        <button type="button" onclick={() => (draft = null)}>{L.cancel}</button>
      </div>
    </div>
  {/if}
{/snippet}

<section class="research" aria-label={L.research}>
  {#if tasks === null}
    {#if !error}<p class="muted">{L.researchLoading}</p>{/if}
  {:else}
    {#if tasks.length === 0 && !draft}<p class="muted">{L.noTasks}</p>{/if}
    <ul>
      {#each tasks as task (task.id)}
        <li class:done={task.done}>
          {#if draft?.id === task.id}
            {@render editor()}
          {:else}
            <div class="line">
              <input
                type="checkbox"
                checked={task.done}
                disabled={busy}
                title={task.done ? L.taskReopen : L.taskDone}
                aria-label={task.done ? L.taskReopen : L.taskDone}
                onchange={() => toggle(task)}
              />
              <button
                type="button"
                class="title"
                aria-expanded={expanded === task.id}
                onclick={() => (expanded = expanded === task.id ? null : task.id)}
              >
                {#if task.priority !== 'normal'}
                  <span class="prio {task.priority}" title={L.priority[task.priority]}>
                    {task.priority === 'high' ? '▲' : '▼'}
                  </span>
                {/if}
                <span class="text">{task.title}</span>
              </button>
            </div>
            {#if task.location || task.done_at}
              <div class="meta">
                {#if task.location}{L.taskLocation}: {task.location}{/if}
                {#if task.location && task.done_at} · {/if}
                {#if task.done_at}{L.doneOn(formatDay(task.done_at))}{/if}
              </div>
            {/if}
            {#if expanded === task.id}
              {#if task.note}<div class="note">{task.note}</div>{/if}
              <div class="row">
                <button type="button" disabled={busy} onclick={() => startEdit(task)}>
                  {L.edit}
                </button>
                <button type="button" class="danger" disabled={busy} onclick={() => remove(task)}>
                  {L.delete}
                </button>
              </div>
            {/if}
          {/if}
        </li>
      {/each}
    </ul>
    {#if draft?.id === null}
      {@render editor()}
    {:else if !draft}
      <button type="button" onclick={startNew}>{L.addTask}</button>
    {/if}
  {/if}
  {#if error}<p class="error" role="alert">{error}</p>{/if}
</section>

<style>
  .research { display: flex; flex-direction: column; gap: 0.4rem; margin-bottom: 0.8rem; }
  ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.3rem; }
  li { border-bottom: 1px solid var(--card-stroke); padding-bottom: 0.3rem; }
  .line { display: flex; align-items: flex-start; gap: 0.4rem; }
  .line input { width: auto; margin: 0.25rem 0 0; }
  .title {
    flex: 1;
    text-align: left;
    background: none;
    border: none;
    padding: 0;
    display: flex;
    gap: 0.35rem;
    align-items: baseline;
  }
  .done .text { text-decoration: line-through; color: var(--muted); }
  .prio { font-size: 0.75rem; }
  .prio.high { color: var(--danger); }
  .prio.low { color: var(--muted); }
  .meta { font-size: 0.8rem; color: var(--muted); margin-left: 1.5rem; }
  .note { white-space: pre-wrap; font-size: 0.85rem; margin: 0.2rem 0 0.3rem 1.5rem; }
  li .row { margin-left: 1.5rem; }
  .row { display: flex; gap: 0.4rem; flex-wrap: wrap; }
  .editor {
    display: flex;
    flex-direction: column;
    gap: 0.2rem;
    padding: 0.5rem 0.6rem 0.6rem;
    border: 1px solid var(--card-stroke);
    border-radius: 6px;
    background: var(--bg);
  }
</style>
