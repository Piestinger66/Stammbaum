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
  import {
    cleanInput,
    draftDirty,
    editDraft,
    newDraft,
    openCount,
    sortTasks,
    taskInput,
    type TaskDraft,
  } from '../lib/research';
  import type { ResearchTask } from '../lib/types';
  import { trackUnsaved } from '../lib/unsaved';
  import TaskEditor from './TaskEditor.svelte';
  import TaskItem from './TaskItem.svelte';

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
  let draft = $state<TaskDraft | null>(null);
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
  $effect(() => trackUnsaved(() => draftDirty(draft)));

  const put = (saved: ResearchTask) => {
    const rest = (tasks ?? []).filter((t) => t.id !== saved.id);
    tasks = sortTasks([...rest, saved]);
  };

  function startNew() {
    draft = newDraft(personId);
  }

  function startEdit(task: ResearchTask) {
    draft = editDraft(task);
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

<section class="research" aria-label={L.research}>
  {#if tasks === null}
    {#if !error}<p class="muted">{L.researchLoading}</p>{/if}
  {:else}
    {#if tasks.length === 0 && !draft}<p class="muted">{L.noTasks}</p>{/if}
    <ul>
      {#each tasks as task (task.id)}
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
              onedit={() => startEdit(task)}
              ondelete={() => remove(task)}
            />
          {/if}
        </li>
      {/each}
    </ul>
    {#if draft?.id === null}
      <TaskEditor
        bind:input={draft.input}
        isNew={true}
        {busy}
        onsave={save}
        oncancel={() => (draft = null)}
      />
    {:else if !draft}
      <button type="button" onclick={startNew}>{L.addTask}</button>
    {/if}
  {/if}
  {#if error}<p class="error" role="alert">{error}</p>{/if}
</section>

<style>
  .research { display: flex; flex-direction: column; gap: 0.4rem; margin-bottom: 0.8rem; }
  ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.3rem; }
</style>
