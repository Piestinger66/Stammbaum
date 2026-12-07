<script lang="ts">
  import { createBackup } from '../lib/api/files';
  import { L } from '../lib/labels.de';
  import type { ImageFormat } from '../lib/export/image';
  import type { IconName } from '../lib/icons';
  import { loadCollapsed, saveCollapsed } from '../lib/sidebar';
  import type { Person, View } from '../lib/types';
  import Icon from './Icon.svelte';
  import SearchBox from './SearchBox.svelte';
  import TreeMenu from './TreeMenu.svelte';
  import type { TreeAction, TreeInfo } from '../lib/trees';

  // Seitenleiste links (Wunschliste 5): ersetzt die Werkzeugleiste oben. Vier Bereiche –
  // Baum (Name + Suche), Bearbeiten, Ansicht, Export und Sicherung –, wegklappbar auf eine
  // schmale Symbolleiste; der Zustand bleibt gemerkt. Die Panels bleiben rechts.
  interface Props {
    persons: Person[];
    /** Alle Stammbäume (Plan 10); der geöffnete steht oben. */
    trees: TreeInfo[];
    onopentree: (tree: TreeInfo) => void;
    ontreeaction: (action: TreeAction) => void;
    ontestfamily: () => void;
    views: View[];
    viewId: number | null;
    onselectview: (id: number) => void;
    onviews: () => void;
    onrearrange: () => void;
    onaddtext: () => void;
    canExpandAll: boolean;
    onnewperson: () => void;
    onappearance: () => void;
    /** Übersicht „Quellen“ öffnen (Plan 18). */
    onsources: () => void;
    /** Übersicht „Orte“ öffnen (Plan 19). */
    onplaces: () => void;
    /** Übersicht „Recherche“ öffnen (Plan 20). */
    onresearch: () => void;
    /** Panel „GEDCOM exportieren“ mit Datenschutz-Filter öffnen (Plan 9). */
    ongedcom: () => void;
    /** Panel „Bericht als PDF“ öffnen (Plan 22). */
    onreports: () => void;
    /** Panel „Sicherung wiederherstellen“ öffnen (Plan 8). */
    onrestore: () => void;
    onfit: () => void;
    onexpandall: () => void;
    onsearchpick: (personId: number) => void;
    onexportimage: (format: ImageFormat) => void;
    onerror: (message: string) => void;
    /** Hinweis ohne Fehler, z. B. „Gespeichert als …“ im Programmfenster. */
    onnotice: (message: string) => void;
  }
  let {
    persons,
    trees,
    onopentree,
    ontreeaction,
    ontestfamily,
    views,
    viewId,
    onselectview,
    onviews,
    onrearrange,
    onaddtext,
    canExpandAll,
    onnewperson,
    onappearance,
    onsources,
    onplaces,
    onresearch,
    ongedcom,
    onreports,
    onrestore,
    onfit,
    onexpandall,
    onsearchpick,
    onexportimage,
    onerror,
    onnotice,
  }: Props = $props();

  let collapsed = $state(loadCollapsed());
  /** Nach dem Ausklappen per Suchsymbol oder Strg+F gleich ins Suchfeld. */
  let focusSearch = $state(false);

  function setCollapsed(value: boolean) {
    collapsed = value;
    saveCollapsed(value);
    if (value) focusSearch = false;
  }

  function expandToSearch() {
    focusSearch = true;
    setCollapsed(false);
  }

  // Eingeklappt gibt es kein Suchfeld – Strg+F klappt dann die Leiste aus.
  function onwindowkey(e: KeyboardEvent) {
    if (collapsed && (e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'f') {
      e.preventDefault();
      expandToSearch();
    }
  }

  async function run(task: () => Promise<string | null>) {
    try {
      const message = await task();
      if (message) onnotice(message);
    } catch (e) {
      onerror(e instanceof Error ? e.message : String(e));
    }
  }

  interface Action {
    icon: IconName;
    label: string;
    hint?: string;
    onclick: () => void;
    disabled?: boolean;
  }
  const editActions: Action[] = $derived([
    { icon: 'newPerson', label: L.newPerson, onclick: onnewperson },
    { icon: 'text', label: L.addText, onclick: onaddtext },
    { icon: 'rearrange', label: L.rearrange, hint: L.rearrangeHint, onclick: onrearrange },
    { icon: 'sources', label: L.sources, onclick: onsources },
    { icon: 'places', label: L.places, onclick: onplaces },
    { icon: 'research', label: L.research, onclick: onresearch },
  ]);
  const viewActions: Action[] = $derived([
    { icon: 'views', label: L.views, onclick: onviews },
    { icon: 'fit', label: L.fitView, hint: L.fitViewHint, onclick: onfit },
    { icon: 'expandAll', label: L.expandAll, onclick: onexpandall, disabled: !canExpandAll },
    { icon: 'appearance', label: L.appearance, onclick: onappearance },
  ]);
  const exportActions: Action[] = $derived([
    { icon: 'gedcom', label: L.exportGedcom, onclick: ongedcom },
    { icon: 'report', label: L.reports, onclick: onreports },
    { icon: 'backup', label: L.backup, onclick: () => run(createBackup) },
    { icon: 'restore', label: L.restore, onclick: onrestore },
  ]);
</script>

<svelte:window onkeydown={onwindowkey} />

{#snippet action(a: Action)}
  <button
    class="item"
    onclick={a.onclick}
    disabled={a.disabled}
    title={collapsed ? (a.hint ? `${a.label} – ${a.hint}` : a.label) : a.hint}
    aria-label={collapsed ? a.label : undefined}
  >
    <Icon name={a.icon} />
    {#if !collapsed}<span>{a.label}</span>{/if}
  </button>
{/snippet}

{#snippet expander(icon: IconName, label: string, onclick = () => setCollapsed(false))}
  <button class="item" {onclick} title={label} aria-label={label}>
    <Icon name={icon} />
  </button>
{/snippet}

<nav class="sidebar" class:collapsed aria-label={L.sidebar}>
  <div class="top">
    {#if collapsed}
      {@render expander('expand', L.sidebarExpand)}
    {:else}
      <TreeMenu {trees} onopen={onopentree} onaction={ontreeaction} {ontestfamily} />
      <button
        class="toggle"
        onclick={() => setCollapsed(true)}
        title={L.sidebarCollapse}
        aria-label={L.sidebarCollapse}
      >
        <Icon name="collapse" />
      </button>
    {/if}
  </div>

  {#if collapsed}
    {@render expander('tree', L.treeMenu)}
    {@render expander('search', L.search, expandToSearch)}
  {:else}
    <div class="search">
      <SearchBox {persons} onpick={onsearchpick} shortcut wide autofocus={focusSearch} />
    </div>
  {/if}

  <section>
    {#if !collapsed}<h2>{L.groupEdit}</h2>{:else}<hr />{/if}
    {#each editActions as a (a.label)}{@render action(a)}{/each}
  </section>

  <section>
    {#if !collapsed}<h2>{L.groupView}</h2>{:else}<hr />{/if}
    {#if collapsed}
      {@render expander('view', L.view)}
    {:else}
      <label class="field">
        <Icon name="view" />
        <select
          aria-label={L.view}
          value={viewId}
          onchange={(e) => onselectview(Number(e.currentTarget.value))}
        >
          {#each views as view (view.id)}
            <option value={view.id}>{view.name}</option>
          {/each}
        </select>
      </label>
    {/if}
    {#each viewActions as a (a.label)}{@render action(a)}{/each}
  </section>

  <section>
    {#if !collapsed}<h2>{L.groupExport}</h2>{:else}<hr />{/if}
    {#if collapsed}
      {@render expander('image', L.exportImage)}
    {:else}
      <label class="field" title={L.exportImageHint}>
        <Icon name="image" />
        <select
          aria-label={L.exportImage}
          value=""
          onchange={(e) => {
            const format = e.currentTarget.value as ImageFormat;
            e.currentTarget.value = ''; // wieder „Bild exportieren …“ anzeigen
            if (format) onexportimage(format);
          }}
        >
          <option value="" disabled>{L.exportImage}</option>
          <option value="png">PNG (Bild)</option>
          <option value="svg">SVG (Vektor)</option>
          <option value="pdf">PDF</option>
        </select>
      </label>
    {/if}
    {#each exportActions as a (a.label)}{@render action(a)}{/each}
  </section>
</nav>

<style>
  .sidebar {
    width: 15rem;
    flex: none;
    display: flex;
    flex-direction: column;
    gap: 0.6rem;
    padding: 0.6rem 0.5rem;
    background: var(--panel);
    border-right: 1px solid var(--card-stroke);
    /* Kein overflow: Baummenü und Suchergebnisse dürfen über die Zeichenfläche ragen. */
    position: relative;
    z-index: 2;
  }
  .sidebar.collapsed { width: 3rem; align-items: center; padding: 0.6rem 0.25rem; }
  .top { display: flex; align-items: center; gap: 0.25rem; min-width: 0; }
  .top :global(.tree-menu) { flex: 1; min-width: 0; }
  .top :global(.tree-menu .title) { max-width: 100%; }
  .toggle, .item {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    border: 1px solid transparent;
    background: none;
    color: var(--text);
    text-align: left;
  }
  .toggle { padding: 0.3rem; color: var(--muted); }
  .item { width: 100%; padding: 0.3rem 0.5rem; }
  .collapsed .item { width: auto; padding: 0.4rem; }
  .toggle:hover, .item:hover:not(:disabled) { border-color: var(--card-stroke); background: var(--bg); }
  section { display: flex; flex-direction: column; gap: 0.1rem; }
  .collapsed section { align-items: center; }
  h2 {
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--muted);
    margin: 0.3rem 0.5rem 0.2rem;
  }
  hr { width: 1.6rem; border: none; border-top: 1px solid var(--card-stroke); margin: 0.2rem 0; }
  .field { display: flex; align-items: center; gap: 0.6rem; padding: 0.15rem 0 0.15rem 0.5rem; }
  .field select { flex: 1; min-width: 0; }
</style>
