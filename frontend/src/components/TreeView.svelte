<script lang="ts">
  import { onMount } from 'svelte';
  import { L } from '../lib/labels.de';
  import type { StyleId } from '../lib/theme/styles';
  import { branchPaths, familyPaths } from '../lib/tree/edges';
  import type { Direction, ToggleState } from '../lib/tree/collapse';
  import { CARD_H, CARD_W, type Layout } from '../lib/tree/layout';
  import { centerOn, fitToView, panBy, zoomAt, type View } from '../lib/tree/panzoom';
  import type { Tree } from '../lib/types';
  import PersonCard from './PersonCard.svelte';

  interface Props {
    /** Sichtbarer (ggf. gefilterter) Baum – passend zum Layout. */
    tree: Tree;
    layout: Layout;
    selectedPersonId: number | null;
    selectedFamilyId: number | null;
    flashPersonId?: number | null;
    /** Darstellung: Klassisch = rechtwinklige Linien, Äste = geschwungene Astlinien. */
    variant?: StyleId;
    toggleState: (personId: number, direction: Direction) => ToggleState | null;
    onselectperson: (id: number) => void;
    onselectfamily: (id: number) => void;
    ontoggle: (personId: number, direction: Direction) => void;
  }
  let {
    tree,
    layout,
    selectedPersonId,
    selectedFamilyId,
    flashPersonId = null,
    variant = 'classic',
    toggleState,
    onselectperson,
    onselectfamily,
    ontoggle,
  }: Props = $props();

  let svg: SVGSVGElement;
  let view = $state<View>({ x: 40, y: 40, scale: 1 });
  let drag: { x: number; y: number; moved: boolean } | null = null;
  let suppressClick = false;

  const personsById = $derived(new Map(tree.persons.map((p) => [p.id, p])));
  const paths = $derived(
    variant === 'branches' ? branchPaths(tree, layout) : familyPaths(tree, layout),
  );

  /** Ganzen Baum einpassen – wird von außen über bind:this aufgerufen. */
  export function fit() {
    const box = svg.getBoundingClientRect();
    view = fitToView(layout, box);
  }

  /** Karte einer Person in die Mitte rücken (z. B. nach einem Suchtreffer). */
  export function centerOnPerson(personId: number): boolean {
    const node = layout.persons.find((n) => n.id === personId);
    if (!node) return false;
    const box = svg.getBoundingClientRect();
    view = centerOn(view, { x: node.x + CARD_W / 2, y: node.y + CARD_H / 2 }, box);
    return true;
  }

  onMount(() => {
    // Wheel-Listener explizit nicht-passiv, damit preventDefault das Seiten-Scrollen verhindert.
    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      const box = svg.getBoundingClientRect();
      view = zoomAt(view, e.deltaY < 0 ? 1.1 : 1 / 1.1, e.clientX - box.left, e.clientY - box.top);
    };
    svg.addEventListener('wheel', onWheel, { passive: false });
    return () => svg.removeEventListener('wheel', onWheel);
  });

  function onpointerdown(e: PointerEvent) {
    drag = { x: e.clientX, y: e.clientY, moved: false };
  }

  function onpointermove(e: PointerEvent) {
    if (!drag) return;
    const dx = e.clientX - drag.x;
    const dy = e.clientY - drag.y;
    // Kleine Bewegungen zählen noch als Klick.
    if (!drag.moved && Math.hypot(dx, dy) < 4) return;
    drag = { x: e.clientX, y: e.clientY, moved: true };
    view = panBy(view, dx, dy);
  }

  function endDrag() {
    suppressClick = drag?.moved ?? false;
    drag = null;
  }

  /** Klick nur auslösen, wenn vorher nicht gezogen wurde. */
  const clickUnlessDragged = (action: () => void) => () => {
    if (suppressClick) {
      suppressClick = false;
      return;
    }
    action();
  };
</script>

<svg
  bind:this={svg}
  class="tree"
  class:branches={variant === 'branches'}
  role="application"
  aria-label={L.treeLabel}
  {onpointerdown}
  {onpointermove}
  onpointerup={endDrag}
  onpointerleave={endDrag}
>
  <g transform="translate({view.x} {view.y}) scale({view.scale})">
    {#each paths as path (path.key)}
      <path d={path.d} class="edge" style:stroke-width={path.width === undefined ? undefined : `${path.width}px`} />
    {/each}
    {#each layout.families as junction (junction.id)}
      <circle
        class="junction"
        class:selected={junction.id === selectedFamilyId}
        cx={junction.x}
        cy={junction.y}
        r="7"
        role="button"
        tabindex="0"
        aria-label={L.familyLabel}
        onclick={clickUnlessDragged(() => onselectfamily(junction.id))}
        onkeydown={(e) => e.key === 'Enter' && onselectfamily(junction.id)}
      />
    {/each}
    {#each layout.persons as node (node.id)}
      {@const person = personsById.get(node.id)}
      {#if person}
        <PersonCard
          {person}
          x={node.x}
          y={node.y}
          selected={node.id === selectedPersonId}
          flash={node.id === flashPersonId}
          {variant}
          up={toggleState(node.id, 'up')}
          down={toggleState(node.id, 'down')}
          onselect={clickUnlessDragged(() => onselectperson(node.id))}
          ontoggle={(direction) => clickUnlessDragged(() => ontoggle(node.id, direction))()}
        />
      {/if}
    {/each}
  </g>
</svg>

<style>
  .tree { width: 100%; height: 100%; display: block; cursor: grab; touch-action: none; }
  .tree:active { cursor: grabbing; }
  .edge { fill: none; stroke: var(--edge); stroke-width: 1.5; }
  .junction { fill: var(--panel); stroke: var(--edge); stroke-width: 1.5; cursor: pointer; }
  .junction:hover, .junction.selected { fill: var(--selected); stroke: var(--selected); }
  /* Äste: runde Enden, Knotenpunkt als Astgabel in Linienfarbe */
  .branches .edge { stroke-linecap: round; }
  .branches .junction { fill: var(--edge); }
</style>
