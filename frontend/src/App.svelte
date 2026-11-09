<script lang="ts">
  import { onMount, tick } from 'svelte';
  import FamilyForm from './components/FamilyForm.svelte';
  import PersonForm from './components/PersonForm.svelte';
  import Toolbar from './components/Toolbar.svelte';
  import TreeView from './components/TreeView.svelte';
  import { api } from './lib/api/client';
  import { L } from './lib/labels.de';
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

  // ELK rechnet asynchron. Jede Berechnung bekommt eine Nummer – trifft eine ältere
  // Antwort nach einer neueren ein, wird sie verworfen.
  let layout = $state<Layout>(EMPTY_LAYOUT);
  let layoutRun = 0;
  let fitted = false;
  $effect(() => {
    const run = ++layoutRun;
    elkLayout(tree).then(async (result) => {
      if (run !== layoutRun) return;
      layout = result;
      // Beim ersten fertigen Layout den ganzen Baum einpassen.
      if (!fitted && result.persons.length > 0) {
        fitted = true;
        await tick();
        treeView?.fit();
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
    onnewperson={() => (selection = { kind: 'new' })}
    onfit={() => treeView?.fit()}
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
        {tree}
        {layout}
        selectedPersonId={selection?.kind === 'person' ? selection.id : null}
        selectedFamilyId={selection?.kind === 'family' ? selection.id : null}
        onselectperson={(id) => (selection = { kind: 'person', id })}
        onselectfamily={(id) => (selection = { kind: 'family', id })}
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
