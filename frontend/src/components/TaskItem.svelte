<script lang="ts">
  // Eine Rechercheaufgabe in einer Liste (Plan 20): Häkchen, Priorität, Titel, „wo suchen“;
  // Klick auf den Titel klappt Notiz, Bearbeiten und Löschen auf.
  import { L } from '../lib/labels.de';
  import { formatDay } from '../lib/research';
  import type { ResearchTask } from '../lib/types';

  interface Props {
    task: ResearchTask;
    expanded: boolean;
    busy: boolean;
    ontoggleexpand: () => void;
    ontoggledone: () => void;
    onedit: () => void;
    ondelete: () => void;
  }
  let { task, expanded, busy, ontoggleexpand, ontoggledone, onedit, ondelete }: Props = $props();
</script>

<div class="item" class:done={task.done}>
  <div class="line">
    <input
      type="checkbox"
      checked={task.done}
      disabled={busy}
      title={task.done ? L.taskReopen : L.taskDone}
      aria-label={task.done ? L.taskReopen : L.taskDone}
      onchange={ontoggledone}
    />
    <button type="button" class="title" aria-expanded={expanded} onclick={ontoggleexpand}>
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
  {#if expanded}
    {#if task.note}<div class="note">{task.note}</div>{/if}
    <div class="row">
      <button type="button" disabled={busy} onclick={onedit}>{L.edit}</button>
      <button type="button" class="danger" disabled={busy} onclick={ondelete}>{L.delete}</button>
    </div>
  {/if}
</div>

<style>
  .item { border-bottom: 1px solid var(--card-stroke); padding-bottom: 0.3rem; }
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
  .row { display: flex; gap: 0.4rem; flex-wrap: wrap; margin-left: 1.5rem; }
</style>
