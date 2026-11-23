<script lang="ts">
  // Eingabekasten einer Rechercheaufgabe (Plan 20) – neu oder bearbeiten; genutzt im
  // Personenformular (ResearchList) und in der Übersicht „Recherche“ (ResearchPanel).
  import { L } from '../lib/labels.de';
  import { PRIORITIES } from '../lib/research';
  import type { ResearchTaskInput } from '../lib/types';

  interface Props {
    input: ResearchTaskInput;
    isNew: boolean;
    busy: boolean;
    onsave: () => void;
    oncancel: () => void;
  }
  let { input = $bindable(), isNew, busy, onsave, oncancel }: Props = $props();
</script>

<!-- Enter darf kein umgebendes Formular abschicken -->
<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<div
  class="editor"
  role="group"
  aria-label={isNew ? L.newTask : L.editTask}
  onkeydown={(e) => {
    if (e.key === 'Enter' && e.target instanceof HTMLInputElement) e.preventDefault();
  }}
>
  <!-- svelte-ignore a11y_autofocus -->
  <label>{L.taskTitle}<input bind:value={input.title} maxlength="300" autofocus /></label>
  <label>
    {L.taskLocation}
    <input bind:value={input.location} maxlength="300" placeholder={L.taskLocationHint} />
  </label>
  <label>
    {L.taskPriority}
    <select bind:value={input.priority}>
      {#each PRIORITIES as p}<option value={p}>{L.priority[p]}</option>{/each}
    </select>
  </label>
  <label>{L.taskNote}<textarea rows="3" bind:value={input.note}></textarea></label>
  <div class="row">
    <button type="button" disabled={busy || !input.title.trim()} onclick={onsave}>
      {L.save}
    </button>
    <button type="button" onclick={oncancel}>{L.cancel}</button>
  </div>
</div>

<style>
  .editor {
    display: flex;
    flex-direction: column;
    gap: 0.2rem;
    padding: 0.5rem 0.6rem 0.6rem;
    border: 1px solid var(--card-stroke);
    border-radius: 6px;
    background: var(--bg);
  }
  .row { display: flex; gap: 0.4rem; flex-wrap: wrap; }
</style>
