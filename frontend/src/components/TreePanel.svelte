<script lang="ts">
  // Panel für Neu / Aus Sicherung / Umbenennen / Löschen eines Stammbaums (Plan 10).
  // Neu und Aus Sicherung öffnen den neuen Baum und laden die Seite neu.
  import { untrack } from 'svelte';
  import {
    createTree,
    createTreeFromFile,
    deleteTree,
    openTree,
    renameTree,
  } from '../lib/api/trees';
  import { nativeOpenDialog, pickZip } from '../lib/api/files';
  import { L } from '../lib/labels.de';
  import { checkTreeName, currentTree, type TreeAction, type TreeInfo } from '../lib/trees';

  interface Props {
    mode: TreeAction;
    trees: TreeInfo[];
    onclose: () => void;
    /** Nach Umbenennen/Löschen: Liste neu laden (ohne Seitenwechsel). */
    onchanged: () => Promise<void>;
    onnotice: (message: string) => void;
  }
  let { mode, trees, onclose, onchanged, onnotice }: Props = $props();

  const current = $derived(currentTree(trees));
  const others = $derived(trees.filter((t) => !t.current));

  // Startwerte, bewusst nur einmal gelesen (untrack): danach gehören die Felder dem Nutzer.
  // Das Panel wird beim Moduswechsel neu aufgebaut ({#key} in App).
  let name = $state(
    untrack(() => (mode === 'rename' ? (currentTree(trees)?.name ?? '') : '')),
  );
  let file = $state<File | null>(null);
  // Im Programmfenster: nativer Öffnen-Dialog, startet im Datenordner (Wunschliste 7).
  let nativeOpen = $state(false);
  nativeOpenDialog().then((v) => (nativeOpen = v), () => {});

  async function chooseFile() {
    error = '';
    try {
      file = (await pickZip('deleted')) ?? file; // Abbruch lässt die bisherige Wahl stehen
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    }
  }
  // Beim Löschen bewusst NICHTS vorwählen – der Baum muss aktiv ausgesucht werden.
  let deleteId = $state('');
  let confirmName = $state('');
  let busy = $state(false);
  let error = $state('');
  let touched = $state(false);

  const nameError = $derived(
    mode === 'delete' ? null : checkTreeName(name, trees, mode === 'rename' ? current?.id : undefined),
  );
  const toDelete = $derived(others.find((t) => t.id === deleteId));
  const canDelete = $derived(!!toDelete && confirmName.trim() === toDelete.name);

  const titles: Record<TreeAction, string> = {
    new: L.treeNewTitle,
    backup: L.treeBackupTitle,
    rename: L.treeRenameTitle,
    delete: L.treeDeleteTitle,
  };

  async function run(task: () => Promise<void>) {
    busy = true;
    error = '';
    try {
      await task();
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
      busy = false;
    }
  }

  function submit(e: SubmitEvent) {
    e.preventDefault();
    touched = true;
    if (mode !== 'delete' && nameError) return;
    if (mode === 'new') {
      run(async () => {
        const tree = await createTree(name);
        await openTree(tree.id);
        location.reload();
      });
    } else if (mode === 'backup') {
      if (!file) {
        error = L.treeBackupNoFile;
        return;
      }
      const chosen = file;
      run(async () => {
        const tree = await createTreeFromFile(name, chosen);
        await openTree(tree.id);
        location.reload();
      });
    } else if (mode === 'rename' && current) {
      const id = current.id;
      run(async () => {
        await renameTree(id, name);
        await onchanged();
        onclose();
      });
    } else if (mode === 'delete' && toDelete && canDelete) {
      const target = toDelete;
      run(async () => {
        await deleteTree(target.id, confirmName);
        await onchanged();
        onnotice(L.treeDeleted(target.name));
        onclose();
      });
    }
  }
</script>

<div class="panel">
  <header>
    <h2>{titles[mode]}</h2>
    <button class="icon" onclick={onclose} aria-label={L.close} disabled={busy}>×</button>
  </header>

  <form onsubmit={submit}>
    {#if mode === 'new'}
      <p class="muted hint">{L.treeNewHint}</p>
    {:else if mode === 'backup'}
      <p class="muted hint">{L.treeBackupHint}</p>
    {:else if mode === 'delete'}
      <p class="muted hint">{L.treeDeleteHint}</p>
    {/if}

    {#if mode === 'delete'}
      {#if others.length === 0}
        <p class="muted">{L.treeDeleteNone}</p>
      {:else}
        <label>
          {L.treeDeleteWhich}
          <select bind:value={deleteId} onchange={() => (confirmName = '')}>
            <option value="" disabled>{L.treeDeleteChoose}</option>
            {#each others as tree (tree.id)}
              <option value={tree.id}>{tree.name}</option>
            {/each}
          </select>
        </label>
        {#if toDelete}
          <label>
            {L.treeDeleteConfirm(toDelete.name)}
            <input bind:value={confirmName} autocomplete="off" spellcheck="false" />
          </label>
        {/if}
        <button type="submit" class="danger" disabled={busy || !canDelete}>
          {L.treeDeleteButton}
        </button>
      {/if}
    {:else}
      {#if mode === 'backup'}
        {#if nativeOpen}
          <div class="pick">
            {L.treeBackupFile}
            <div class="pick-row">
              <button type="button" onclick={chooseFile} disabled={busy}>{L.chooseFile}</button>
              <span class="muted">{file?.name ?? L.noFileChosen}</span>
            </div>
          </div>
        {:else}
          <label>
            {L.treeBackupFile}
            <input
              type="file"
              accept=".zip,application/zip"
              onchange={(e) => (file = e.currentTarget.files?.[0] ?? null)}
            />
          </label>
        {/if}
      {/if}
      <label>
        {L.treeNameLabel}
        <!-- svelte-ignore a11y_autofocus -->
        <input bind:value={name} maxlength="200" autofocus oninput={() => (touched = true)} />
      </label>
      {#if touched && nameError}<p class="error">{nameError}</p>{/if}
      <button type="submit" disabled={busy || (touched && !!nameError)}>
        {mode === 'new'
          ? L.treeNewButton
          : mode === 'backup'
            ? L.treeBackupButton
            : L.treeRenameButton}
      </button>
    {/if}
  </form>

  {#if busy}<p class="muted">{L.treeWorking}</p>{/if}
  {#if error}<p class="error">{error}</p>{/if}
</div>

<style>
  form { display: flex; flex-direction: column; gap: 0.6rem; }
  label, .pick { display: flex; flex-direction: column; gap: 0.2rem; }
  .pick-row { display: flex; align-items: center; gap: 0.5rem; min-width: 0; }
  .pick-row span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
</style>
