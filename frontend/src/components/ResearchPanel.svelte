<script lang="ts">
  // Übersicht „Recherche“ (Plan 20, Tranche C): alle Rechercheaufgaben auf einen Blick –
  // oben die allgemeinen (ganzer Stammbaum), darunter je Person. Filter: nur offene
  // (Vorgabe), Priorität, Suche. Abhaken, bearbeiten, löschen; allgemeine neu anlegen.
  import { onMount } from 'svelte';
  import {
    createResearch,
    deleteResearch,
    listResearch,
    updateResearch,
  } from '../lib/api/research';
  import { L } from '../lib/labels.de';
  import {
    cleanInput,
    draftDirty,
    editDraft,
    filterTasks,
    groupTasks,
    newDraft,
    PRIORITIES,
    taskInput,
    type TaskDraft,
  } from '../lib/research';
  import type { Priority, ResearchTask } from '../lib/types';
  import { trackUnsaved } from '../lib/unsaved';
  import TaskEditor from './TaskEditor.svelte';
  import TaskItem from './TaskItem.svelte';

  interface Props {
    onpickperson: (id: number) => void;
    /** Nach Änderungen: Baum neu laden (Zahl offener Aufgaben je Person). */
    onchanged: () => void;
    onclose: () => void;
  }
  let { onpickperson, onchanged, onclose }: Props = $props();

  let tasks = $state<ResearchTask[] | null>(null);
  let query = $state('');
  let onlyOpen = $state(true);
  let priority = $state<Priority | null>(null);
  let expanded = $state<number | null>(null);
  let draft = $state<TaskDraft | null>(null);
  let busy = $state(false);
  let error = $state('');

  const shown = $derived(tasks ? filterTasks(tasks, { query, onlyOpen, priority }) : []);
  const groups = $derived(groupTasks(shown));
  const filtered = $derived(query.trim() !== '' || onlyOpen || priority !== null);

  $effect(() => trackUnsaved(() => draftDirty(draft)));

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

  onMount(() =>
    run(async () => {
      tasks = await listResearch();
    }),
  );

  /** Änderung übernehmen; betrifft sie eine Person, Baum neu laden (Kartenzeichen). */
  function put(saved: ResearchTask, before?: ResearchTask) {
    tasks = [...(tasks ?? []).filter((t) => t.id !== saved.id), saved];
    if (saved.person_id !== null || before?.person_id != null) onchanged();
  }

  function save() {
    const d = draft;
    if (!d || !d.input.title.trim()) return;
    const before = tasks?.find((t) => t.id === d.id);
    run(async () => {
      const input = cleanInput(d.input);
      put(d.id === null ? await createResearch(input) : await updateResearch(d.id, input), before);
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
      if (task.person_id !== null) onchanged();
    });
  }
</script>

{#snippet list(items: ResearchTask[])}
  <ul>
    {#each items as task (task.id)}
      <li>
        {#if draft?.id === task.id}
          <TaskEditor
            bind:input={draft.input}
            isNew={false}
            {busy}
            onsave={save}
            oncancel={() => (draft = null)}
          />
        {:else}
          <TaskItem
            {task}
            {busy}
            expanded={expanded === task.id}
            ontoggleexpand={() => (expanded = expanded === task.id ? null : task.id)}
            ontoggledone={() => toggle(task)}
            onedit={() => (draft = editDraft(task))}
            ondelete={() => remove(task)}
          />
        {/if}
      </li>
    {/each}
  </ul>
{/snippet}

<div class="panel">
  <header>
    <h2>{L.research}</h2>
    <button type="button" class="icon" onclick={onclose} aria-label={L.close}>×</button>
  </header>

  <div class="filters">
    <input type="search" placeholder={L.taskSearch} aria-label={L.taskSearch} bind:value={query} />
    <div class="selects">
      <select bind:value={onlyOpen} aria-label={L.taskStatusFilter}>
        <option value={true}>{L.onlyOpenTasks}</option>
        <option value={false}>{L.allTasks}</option>
      </select>
      <select bind:value={priority} aria-label={L.taskPriority}>
        <option value={null}>{L.allPriorities}</option>
        {#each PRIORITIES as p}<option value={p}>{L.priority[p]}</option>{/each}
      </select>
    </div>
  </div>

  {#if tasks === null}
    {#if !error}<p class="muted">{L.researchLoading}</p>{/if}
  {:else}
    <h3>{L.generalTasks}</h3>
    {#if groups.general.length}
      {@render list(groups.general)}
    {:else if draft?.id !== null}
      <p class="muted">{filtered && tasks.length ? L.noMatchingTasks : L.noTasks}</p>
    {/if}
    {#if draft?.id === null}
      <TaskEditor
        bind:input={draft.input}
        isNew={true}
        {busy}
        onsave={save}
        oncancel={() => (draft = null)}
      />
    {:else if !draft}
      <button type="button" onclick={() => (draft = newDraft(null))}>{L.addGeneralTask}</button>
    {/if}

    <h3>{L.personTasks}</h3>
    {#if groups.persons.length === 0}
      <p class="muted">{filtered && tasks.length ? L.noMatchingTasks : L.noPersonTasks}</p>
    {/if}
    {#each groups.persons as group (group.personId)}
      <div class="person">
        <button
          type="button"
          class="name"
          title={L.openPerson}
          onclick={() => onpickperson(group.personId)}
        >
          {group.name}
        </button>
        {@render list(group.tasks)}
      </div>
    {/each}
  {/if}

  {#if error}<p class="error" role="alert">{error}</p>{/if}
</div>

<style>
  .filters { display: flex; flex-direction: column; gap: 0.4rem; margin: 0.6rem 0 0.4rem; }
  .selects { display: grid; grid-template-columns: 1fr 1fr; gap: 0.4rem; }
  h3 { margin: 1rem 0 0.4rem; font-size: 1rem; }
  ul { list-style: none; margin: 0 0 0.5rem; padding: 0; display: flex; flex-direction: column; gap: 0.3rem; }
  .person { margin-bottom: 0.6rem; }
  .name {
    background: none;
    border: none;
    padding: 0.2rem 0;
    font-weight: 600;
    color: var(--accent);
    text-align: left;
  }
  .name:hover, .name:focus-visible { text-decoration: underline; }
</style>
