<script lang="ts">
  import { createBackup } from '../lib/api/files';
  import { L } from '../lib/labels.de';
  import type { ImageFormat } from '../lib/export/image';
  import type { Person, View } from '../lib/types';
  import SearchBox from './SearchBox.svelte';
  import TreeMenu from './TreeMenu.svelte';
  import type { TreeAction, TreeInfo } from '../lib/trees';

  interface Props {
    persons: Person[];
    /** Alle Stammbäume (Plan 10); der geöffnete steht oben links. */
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
    /** Panel „GEDCOM exportieren“ mit Datenschutz-Filter öffnen (Plan 9). */
    ongedcom: () => void;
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
    ongedcom,
    onrestore,
    onfit,
    onexpandall,
    onsearchpick,
    onexportimage,
    onerror,
    onnotice,
  }: Props = $props();

  async function run(task: () => Promise<string | null>) {
    try {
      const message = await task();
      if (message) onnotice(message);
    } catch (e) {
      onerror(e instanceof Error ? e.message : String(e));
    }
  }
</script>

<header class="toolbar">
  <TreeMenu {trees} onopen={onopentree} onaction={ontreeaction} {ontestfamily} />
  <SearchBox {persons} onpick={onsearchpick} shortcut />
  <div class="actions">
    <select
      aria-label={L.view}
      value={viewId}
      onchange={(e) => onselectview(Number(e.currentTarget.value))}
    >
      {#each views as view (view.id)}
        <option value={view.id}>{view.name}</option>
      {/each}
    </select>
    <button onclick={onviews}>{L.views}</button>
    <button onclick={onrearrange} title={L.rearrangeHint}>{L.rearrange}</button>
    <button onclick={onnewperson}>{L.newPerson}</button>
    <button onclick={onaddtext}>{L.addText}</button>
    <button onclick={onfit} title={L.fitViewHint}>{L.fitView}</button>
    <button onclick={onexpandall} disabled={!canExpandAll}>{L.expandAll}</button>
    <button onclick={onappearance}>{L.appearance}</button>
    <button onclick={ongedcom}>{L.exportGedcom}</button>
    <select
      aria-label={L.exportImage}
      title={L.exportImageHint}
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
    <button onclick={() => run(createBackup)}>{L.backup}</button>
    <button onclick={onrestore}>{L.restore}</button>
  </div>
</header>

<style>
  .toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    padding: 0.5rem 1rem;
    background: var(--panel);
    border-bottom: 1px solid var(--card-stroke);
  }
  .actions { display: flex; gap: 0.5rem; flex-wrap: wrap; }
  select { width: auto; max-width: 14rem; }
</style>
