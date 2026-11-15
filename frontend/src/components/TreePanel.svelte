<script lang="ts">
  // Panel für Neu / Aus Sicherung / Aus GEDCOM / Umbenennen / Löschen eines Stammbaums
  // (Plan 10, Plan 12). Neu und Aus Sicherung öffnen den neuen Baum und laden die Seite neu;
  // Aus GEDCOM zeigt erst den Importbericht, geöffnet wird per Knopf.
  import { untrack } from 'svelte';
  import {
    createTree,
    createTreeFromFile,
    createTreeFromGedcom,
    deleteTree,
    openTree,
    renameTree,
  } from '../lib/api/trees';
  import { nativeOpenDialog, pickGedcom, pickZip, type PickedGedcom } from '../lib/api/files';
  import { L } from '../lib/labels.de';
  import {
    checkTreeName,
    currentTree,
    nameFromFile,
    reportSummary,
    type GedcomReport,
    type TreeAction,
    type TreeInfo,
  } from '../lib/trees';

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
  // Datei aus dem Browser – oder bei GEDCOM im Programmfenster nur die Kennung aus dem Dialog
  // (Plan 14: der Server liest die Datei an ihrem Ort und findet Fotos daneben).
  let file = $state<File | PickedGedcom | null>(null);
  // Im Programmfenster: nativer Öffnen-Dialog, startet im Datenordner (Wunschliste 7).
  let nativeOpen = $state(false);
  nativeOpenDialog().then((v) => (nativeOpen = v), () => {});

  async function chooseFile() {
    error = '';
    try {
      // Abbruch lässt die bisherige Wahl stehen
      setFile((mode === 'gedcom' ? await pickGedcom() : await pickZip('deleted')) ?? file);
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    }
  }

  /** GEDCOM: Name aus dem Dateinamen vorschlagen, solange der Nutzer keinen eingetippt hat. */
  function setFile(chosen: File | PickedGedcom | null) {
    file = chosen;
    if (mode === 'gedcom' && chosen && !nameTyped) name = nameFromFile(chosen.name);
  }
  let nameTyped = false;
  // Nach dem GEDCOM-Import: neuer Baum + Bericht (statt des Formulars)
  let imported = $state<{ tree: TreeInfo; report: GedcomReport } | null>(null);
  const summary = $derived(imported ? reportSummary(imported.report) : null);

  function openImported() {
    if (!imported) return;
    const id = imported.tree.id;
    run(async () => {
      await openTree(id);
      location.reload();
    });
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
    gedcom: L.treeGedcomTitle,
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
      if (!(file instanceof File)) {
        error = L.treeBackupNoFile;
        return;
      }
      const chosen = file;
      run(async () => {
        const tree = await createTreeFromFile(name, chosen);
        await openTree(tree.id);
        location.reload();
      });
    } else if (mode === 'gedcom') {
      if (!file) {
        error = L.treeGedcomNoFile;
        return;
      }
      const chosen = file;
      run(async () => {
        imported = await createTreeFromGedcom(name, chosen);
        busy = false;
        await onchanged(); // neuer Baum steht gleich im Menü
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

  {#if imported && summary}
    <div class="report">
      <p><strong>{summary.headline}</strong></p>
      <p class="muted">{summary.origin}</p>
      {#each summary.sections as section (section.title)}
        <details open={section.items.length <= 8}>
          <summary>{section.title} ({section.items.length})</summary>
          <ul>
            {#each section.items as item, i (i)}<li>{item}</li>{/each}
          </ul>
        </details>
      {:else}
        <p class="muted">{L.gedcomNothingSpecial}</p>
      {/each}
      <button onclick={openImported} disabled={busy}>{L.treeGedcomOpen}</button>
    </div>
  {:else}
  <form onsubmit={submit}>
    {#if mode === 'new'}
      <p class="muted hint">{L.treeNewHint}</p>
    {:else if mode === 'backup'}
      <p class="muted hint">{L.treeBackupHint}</p>
    {:else if mode === 'gedcom'}
      <p class="muted hint">{L.treeGedcomHint}</p>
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
      {#if mode === 'backup' || mode === 'gedcom'}
        {#if nativeOpen}
          <div class="pick">
            {mode === 'gedcom' ? L.treeGedcomFile : L.treeBackupFile}
            <div class="pick-row">
              <button type="button" onclick={chooseFile} disabled={busy}>{L.chooseFile}</button>
              <span class="muted">{file?.name ?? L.noFileChosen}</span>
            </div>
          </div>
        {:else}
          <label>
            {mode === 'gedcom' ? L.treeGedcomFile : L.treeBackupFile}
            <input
              type="file"
              accept={mode === 'gedcom' ? '.ged,.gedcom,.gdz,.zip' : '.zip,application/zip'}
              onchange={(e) => setFile(e.currentTarget.files?.[0] ?? null)}
            />
          </label>
        {/if}
      {/if}
      <label>
        {L.treeNameLabel}
        <!-- svelte-ignore a11y_autofocus -->
        <input
          bind:value={name}
          maxlength="200"
          autofocus
          oninput={() => (touched = nameTyped = true)}
        />
      </label>
      {#if touched && nameError}<p class="error">{nameError}</p>{/if}
      <button type="submit" disabled={busy || (touched && !!nameError)}>
        {mode === 'new'
          ? L.treeNewButton
          : mode === 'backup'
            ? L.treeBackupButton
            : mode === 'gedcom'
              ? L.treeGedcomButton
              : L.treeRenameButton}
      </button>
    {/if}
  </form>
  {/if}

  {#if busy}<p class="muted">{L.treeWorking}</p>{/if}
  {#if error}<p class="error">{error}</p>{/if}
</div>

<style>
  form { display: flex; flex-direction: column; gap: 0.6rem; }
  label, .pick { display: flex; flex-direction: column; gap: 0.2rem; }
  .pick-row { display: flex; align-items: center; gap: 0.5rem; min-width: 0; }
  .pick-row span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .report { display: flex; flex-direction: column; gap: 0.5rem; }
  .report p { margin: 0; }
  .report ul { margin: 0.3rem 0 0; padding-left: 1.2rem; max-height: 14rem; overflow-y: auto; }
  .report li { overflow-wrap: anywhere; }
  summary { cursor: pointer; }
</style>
