<script lang="ts">
  import { onMount, tick } from 'svelte';
  import FamilyForm from './components/FamilyForm.svelte';
  import PersonForm from './components/PersonForm.svelte';
  import Toolbar from './components/Toolbar.svelte';
  import TreeView from './components/TreeView.svelte';
  import { api } from './lib/api/client';
  import { browserStorage, loadCollapse, saveCollapse } from './lib/collapseStore';
  import { L } from './lib/labels.de';
  import {
    collapsible,
    EMPTY_COLLAPSE,
    isCollapsed,
    isEmpty,
    prune,
    reveal,
    toggle,
    toggleKey,
    visibleTree,
    type CollapseState,
    type Direction,
  } from './lib/tree/collapse';
  import { elkLayout } from './lib/tree/elkLayout';
  import { EMPTY_LAYOUT, type Layout } from './lib/tree/layout';
  import type { Tree } from './lib/types';

  type Selection =
    | { kind: 'person'; id: number }
    | { kind: 'family'; id: number }
    | { kind: 'new' }
    | null;

  let tree = $state<Tree>({ persons: [], families: [] });
  let selection = $state<Selection>(null);
  let error = $state('');
  let loading = $state(true);
  let treeView = $state<ReturnType<typeof TreeView>>();

  // Eingeklappte Zweige – im Browser gemerkt (siehe collapseStore.ts).
  const storage = browserStorage();
  let collapse = $state<CollapseState>(loadCollapse(storage));
  const visibility = $derived(visibleTree(tree, collapse));
  const canCollapse = $derived(collapsible(tree));
  $effect(() => saveCollapse(storage, collapse));

  function toggleState(personId: number, direction: Direction) {
    if (!canCollapse[direction].has(personId)) return null;
    return {
      collapsed: isCollapsed(collapse, personId, direction),
      hidden: visibility.hiddenCount.get(toggleKey(personId, direction)) ?? 0,
    };
  }

  // Nach einem Suchtreffer: erst wenn das neue Layout steht, die Karte zentrieren.
  let pendingFocus: number | null = null;
  let flashPersonId = $state<number | null>(null);
  let flashTimer: ReturnType<typeof setTimeout> | undefined;

  async function focusPerson(personId: number) {
    await tick(); // erst die Seitenleiste einblenden – sie verkleinert die Zeichenfläche
    if (!treeView?.centerOnPerson(personId)) return;
    flashPersonId = null; // zurücksetzen, damit die Animation erneut startet
    tick().then(() => (flashPersonId = personId));
    clearTimeout(flashTimer);
    flashTimer = setTimeout(() => (flashPersonId = null), 1500);
  }

  function onsearchpick(personId: number) {
    const opened = reveal(tree, collapse, personId);
    selection = { kind: 'person', id: personId };
    if (opened === collapse) {
      focusPerson(personId); // Layout ändert sich nicht
    } else {
      pendingFocus = personId;
      collapse = opened;
    }
  }

  // ELK rechnet asynchron. Jede Berechnung bekommt eine Nummer – trifft eine ältere
  // Antwort nach einer neueren ein, wird sie verworfen.
  let layout = $state<Layout>(EMPTY_LAYOUT);
  let layoutRun = 0;
  let fitted = false;
  $effect(() => {
    const run = ++layoutRun;
    elkLayout(visibility.tree).then(async (result) => {
      if (run !== layoutRun) return;
      layout = result;
      // Beim ersten fertigen Layout den ganzen Baum einpassen.
      if (!fitted && result.persons.length > 0) {
        fitted = true;
        await tick();
        treeView?.fit();
      }
      if (pendingFocus !== null) {
        const id = pendingFocus;
        pendingFocus = null;
        await tick();
        focusPerson(id);
      }
    });
  });
  // Lokale Kopie: TypeScript verliert die Eingrenzung von `selection` in Callbacks.
  const selectedPerson = $derived.by(() => {
    const sel = selection;
    return sel?.kind === 'person' ? tree.persons.find((p) => p.id === sel.id) : undefined;
  });
  const selectedFamily = $derived.by(() => {
    const sel = selection;
    return sel?.kind === 'family' ? tree.families.find((f) => f.id === sel.id) : undefined;
  });

  /** Baum neu laden. select: Person auswählen; null = Auswahl aufheben; weglassen = beibehalten. */
  async function reload(select?: number | null) {
    try {
      tree = await api.getTree();
      // Gelöschte Personen o. Ä. aus dem Klapp-Zustand entfernen.
      const pruned = prune(collapse, tree);
      if (JSON.stringify(pruned) !== JSON.stringify(collapse)) collapse = pruned;
      if (select !== undefined) selection = select === null ? null : { kind: 'person', id: select };
      error = '';
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    } finally {
      loading = false;
    }
  }

  onMount(() => {
    reload();
  });
</script>

<div class="app">
  <Toolbar
    persons={tree.persons}
    canExpandAll={!isEmpty(collapse)}
    onnewperson={() => (selection = { kind: 'new' })}
    onfit={() => treeView?.fit()}
    onexpandall={() => (collapse = EMPTY_COLLAPSE)}
    {onsearchpick}
    onerror={(message) => (error = message)}
  />

  {#if error}
    <div class="banner" role="alert">
      {error}
      <button class="icon" onclick={() => (error = '')} aria-label={L.close}>×</button>
    </div>
  {/if}

  <main>
    <section class="canvas">
      <TreeView
        bind:this={treeView}
        tree={visibility.tree}
        {layout}
        selectedPersonId={selection?.kind === 'person' ? selection.id : null}
        selectedFamilyId={selection?.kind === 'family' ? selection.id : null}
        {flashPersonId}
        {toggleState}
        onselectperson={(id) => (selection = { kind: 'person', id })}
        onselectfamily={(id) => (selection = { kind: 'family', id })}
        ontoggle={(id, direction) => (collapse = toggle(collapse, id, direction))}
      />
      {#if loading}
        <p class="hint">{L.loading}</p>
      {:else if tree.persons.length === 0 && selection === null}
        <p class="hint">{L.emptyTree}</p>
      {/if}
    </section>

    {#if selection?.kind === 'new'}
      <aside>
        <PersonForm person={null} {tree} onchanged={reload} onclose={() => (selection = null)} />
      </aside>
    {:else if selectedPerson}
      <!-- {#key} außen: neuer Datensatz → neues Formular und Seitenleiste wieder oben -->
      {#key selectedPerson}
        <aside>
          <PersonForm
            person={selectedPerson}
            {tree}
            onchanged={reload}
            onclose={() => (selection = null)}
          />
        </aside>
      {/key}
    {:else if selectedFamily}
      {#key selectedFamily}
        <aside>
          <FamilyForm
            family={selectedFamily}
            {tree}
            onsaved={() => reload()}
            ondeleted={() => reload(null)}
            onclose={() => (selection = null)}
          />
        </aside>
      {/key}
    {/if}
  </main>
</div>

<style>
  .app { display: flex; flex-direction: column; height: 100%; }
  main { flex: 1; display: flex; min-height: 0; }
  .canvas { flex: 1; position: relative; min-width: 0; }
  aside {
    width: 24rem;
    overflow-y: auto;
    background: var(--panel);
    border-left: 1px solid var(--card-stroke);
  }
  .hint {
    position: absolute;
    top: 1rem;
    left: 50%;
    transform: translateX(-50%);
    color: var(--muted);
  }
  .banner {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.4rem 1rem;
    background: #fbe9e7;
    color: var(--danger);
  }
</style>
