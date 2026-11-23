<script lang="ts">
  import { onMount } from 'svelte';
  import { L } from '../lib/labels.de';
  import type { StyleId } from '../lib/theme/styles';
  import { branchPaths, familyPaths } from '../lib/tree/edges';
  import type { Direction, ToggleState } from '../lib/tree/collapse';
  import { CARD_W, nodeH, type Layout } from '../lib/tree/layout';
  import { centerOn, fitToView, panBy, zoomAt, type View } from '../lib/tree/panzoom';
  import type { Positions } from '../lib/tree/positions';
  import { cardsInRect, moveGroup, type Rect } from '../lib/tree/group';
  import { alignLines, LINE_HEIGHT, textBox } from '../lib/tree/texts';
  import { snap } from '../lib/tree/positions';
  import {
    familyMark,
    labelRooms,
    MARRIAGE_FONT,
    marriageLabel,
    marriageTooltip,
    RING_OFFSET,
    RING_R,
  } from '../lib/tree/marriage';
  import type { ViewText } from '../lib/types';
  import type { Focus } from '../lib/tree/focus';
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
    /** Kartenzeichen für offene Rechercheaufgaben zeigen (Plan 20, Schalter in „Darstellung“). */
    showResearch?: boolean;
    /** Hintergrundbild der Ansicht – wird über alle Karten gelegt (Plan 6, Schritt 5). */
    background?: { url: string; opacity: number } | null;
    toggleState: (personId: number, direction: Direction) => ToggleState | null;
    onselectperson: (id: number) => void;
    onselectfamily: (id: number) => void;
    ontoggle: (personId: number, direction: Direction) => void;
    /** Karte(n) werden gezogen – laufend mit den neuen Positionen (Linien folgen sofort). */
    ondragmove?: (changes: Positions) => void;
    /** Losgelassen: Positionen vorher und nachher (für Rückgängig und Speichern). */
    ondragend?: (from: Positions, to: Positions) => void;
    /** Für das gemeinsame Verschieben markierte Karten. */
    marked?: Set<number>;
    /** Kartenfarben dieser Ansicht (Plan 6, Schritt 3b). */
    colors?: Map<number, string>;
    /** Strg+Klick auf eine Karte: markieren bzw. Markierung entfernen. */
    onmarktoggle?: (personId: number) => void;
    /** Rahmen mit Umschalt aufgezogen: diese Karten markieren (add = zur Markierung hinzu). */
    onmark?: (personIds: number[], add: boolean) => void;
    /** Freie Texte der Ansicht (Plan 6, Schritt 3). */
    texts?: ViewText[];
    selectedTextId?: number | null;
    onselecttext?: (id: number) => void;
    /** Text wird gezogen (laufend) bzw. losgelassen (für Rückgängig und Speichern). */
    ontextmove?: (id: number, x: number, y: number) => void;
    ontextmoved?: (id: number, from: Point, to: Point) => void;
    /** Fokus der ausgewählten Person: alles außerhalb wird blass (null = kein Fokus). */
    focus?: Focus | null;
    /** Klick auf eine freie Stelle (nicht auf Karte oder Knotenpunkt). */
    onbackground?: () => void;
  }
  let {
    tree,
    layout,
    selectedPersonId,
    selectedFamilyId,
    flashPersonId = null,
    variant = 'classic',
    showResearch = true,
    background = null,
    toggleState,
    onselectperson,
    onselectfamily,
    ontoggle,
    ondragmove,
    ondragend,
    focus = null,
    onbackground,
    marked = new Set<number>(),
    colors = new Map<number, string>(),
    onmarktoggle,
    onmark,
    texts = [],
    selectedTextId = null,
    onselecttext,
    ontextmove,
    ontextmoved,
  }: Props = $props();
  type Point = { x: number; y: number };

  let svg: SVGSVGElement;
  let view = $state<View>({ x: 40, y: 40, scale: 1 });
  // Ziehen: auf einer Karte verschiebt es die Karte (bzw. alle markierten), mit Umschalt auf
  // freier Fläche zieht es einen Markierungsrahmen auf, sonst verschiebt es die ganze Ansicht.
  // x/y = Zeigerposition beim letzten Schritt (Ansicht) bzw. beim Start (Karten, Rahmen).
  type Mode =
    | { kind: 'pan' }
    | { kind: 'cards'; anchor: number; from: Positions; to: Positions }
    | { kind: 'band'; start: { x: number; y: number }; add: boolean }
    | { kind: 'text'; id: number; from: Point; to: Point };
  let drag: { x: number; y: number; moved: boolean; mode: Mode } | null = null;
  let suppressClick = false;
  /** Strg beim letzten Drücken auf eine Karte → Klick markiert statt auszuwählen. */
  let ctrlClick = false;
  /** Markierungsrahmen in Baum-Koordinaten, solange er aufgezogen wird. */
  let band = $state<Rect | null>(null);

  /** Bildschirmpunkt → Baum-Koordinaten. */
  function toWorld(clientX: number, clientY: number) {
    const box = svg.getBoundingClientRect();
    return { x: (clientX - box.left - view.x) / view.scale, y: (clientY - box.top - view.y) / view.scale };
  }

  const personsById = $derived(new Map(tree.persons.map((p) => [p.id, p])));
  const marks = $derived(new Map(tree.families.map((f) => [f.id, familyMark(f)])));
  const familiesById = $derived(new Map(tree.families.map((f) => [f.id, f])));
  const labelRoom = $derived(labelRooms(layout.families));
  const paths = $derived(
    variant === 'branches' ? branchPaths(tree, layout) : familyPaths(tree, layout),
  );
  // Hervorgehobene Linien zuletzt zeichnen, damit sie über den blassen liegen.
  const rank = (key: string) => (focus?.edge(key) ? 1 : 0);
  const orderedPaths = $derived(
    focus === null ? paths : [...paths].sort((a, b) => rank(a.key) - rank(b.key)),
  );

  /** Mitte des sichtbaren Ausschnitts in Baum-Koordinaten (z. B. für einen neuen Text). */
  export function viewCenter(): Point {
    const box = svg.getBoundingClientRect();
    return toWorld(box.left + box.width / 2, box.top + box.height / 2);
  }

  /** Das SVG-Element – für den Bildexport (lib/export/image.ts). */
  export function element(): SVGSVGElement {
    return svg;
  }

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
    view = centerOn(view, { x: node.x + CARD_W / 2, y: node.y + nodeH(node) / 2 }, box);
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
    if (e.button !== 0) return;
    const target = (e.target as Element).closest('[data-person-id]');
    const id = Number(target?.getAttribute('data-person-id'));
    ctrlClick = target !== null && (e.ctrlKey || e.metaKey);
    const textTarget = (e.target as Element).closest('[data-text-id]');
    const freeText = textTarget
      ? texts.find((t) => t.id === Number(textTarget.getAttribute('data-text-id')))
      : undefined;
    let mode: Mode = { kind: 'pan' };
    if (freeText && ontextmove) {
      const from = { x: freeText.x, y: freeText.y };
      mode = { kind: 'text', id: freeText.id, from, to: from };
    } else if (target && ondragmove) {
      // Markierte Karte gezogen → alle markierten (sichtbaren) wandern mit.
      const ids = marked.has(id) ? marked : new Set([id]);
      const from: Positions = new Map(
        layout.persons
          .filter((n) => ids.has(n.id))
          .map((n) => [n.id, { x: n.x, y: n.y, generation: n.generation }]),
      );
      if (from.has(id)) mode = { kind: 'cards', anchor: id, from, to: from };
    } else if (!target && e.shiftKey && onmark) {
      mode = { kind: 'band', start: toWorld(e.clientX, e.clientY), add: e.ctrlKey || e.metaKey };
    }
    drag = { x: e.clientX, y: e.clientY, moved: false, mode };
  }

  function onpointermove(e: PointerEvent) {
    if (!drag) return;
    const dx = e.clientX - drag.x;
    const dy = e.clientY - drag.y;
    // Kleine Bewegungen zählen noch als Klick.
    if (!drag.moved && Math.hypot(dx, dy) < 4) return;
    if (!drag.moved) {
      drag.moved = true;
      // Erst jetzt festhalten: Mit Capture landet der Klick sonst nicht mehr auf der Karte.
      try {
        svg.setPointerCapture(e.pointerId);
      } catch {
        // Zeiger schon weg (z. B. Fenster verlassen) – Ziehen klappt auch ohne Capture.
      }
    }
    const mode = drag.mode;
    if (mode.kind === 'cards') {
      // Weg auf dem Bildschirm → Weg im Baum. Raster, außer bei gedrückter Alt-Taste.
      const to = moveGroup(mode.from, mode.anchor, dx / view.scale, dy / view.scale, e.altKey);
      const a = to.get(mode.anchor)!;
      const b = mode.to.get(mode.anchor)!;
      if (a.x !== b.x || a.y !== b.y) {
        mode.to = to;
        ondragmove?.(to);
      }
      return;
    }
    if (mode.kind === 'text') {
      const place = (v: number) => (e.altKey ? Math.round(v) : snap(v));
      const to = { x: place(mode.from.x + dx / view.scale), y: place(mode.from.y + dy / view.scale) };
      if (to.x !== mode.to.x || to.y !== mode.to.y) {
        mode.to = to;
        ontextmove?.(mode.id, to.x, to.y);
      }
      return;
    }
    if (mode.kind === 'band') {
      const end = toWorld(e.clientX, e.clientY);
      band = { x1: mode.start.x, y1: mode.start.y, x2: end.x, y2: end.y };
      return;
    }
    drag.x = e.clientX;
    drag.y = e.clientY;
    view = panBy(view, dx, dy);
  }

  function endDrag() {
    suppressClick = drag?.moved ?? false;
    const mode = drag?.moved ? drag.mode : null;
    drag = null;
    if (mode?.kind === 'cards' && mode.to !== mode.from) ondragend?.(mode.from, mode.to);
    if (mode?.kind === 'text' && mode.to !== mode.from) ontextmoved?.(mode.id, mode.from, mode.to);
    if (mode?.kind === 'band' && band) onmark?.(cardsInRect(layout, band), mode.add);
    band = null;
  }

  /** Klick ins Leere (auch auf Linien) – nicht nach dem Ziehen der Ansicht. */
  function onclick(e: MouseEvent) {
    if ((e.target as Element).closest('[data-person-id], [data-text-id], .junction')) return;
    if (suppressClick) {
      suppressClick = false;
      return;
    }
    onbackground?.();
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

<!-- Klick ins Leere hebt die Hervorhebung auf; per Tastatur übernimmt das Esc (App.svelte). -->
<!-- svelte-ignore a11y_no_noninteractive_element_interactions, a11y_click_events_have_key_events -->
<svg
  bind:this={svg}
  class="tree"
  class:branches={variant === 'branches'}
  class:focused={focus !== null}
  role="application"
  aria-label={L.treeLabel}
  {onpointerdown}
  {onpointermove}
  {onclick}
  onpointerup={endDrag}
  onpointercancel={endDrag}
  onpointerleave={endDrag}
>
  <g transform="translate({view.x} {view.y}) scale({view.scale})">
    {#if background && layout.persons.length > 0}
      <!-- slice: deckt den ganzen Inhalt ab, Seitenverhältnis bleibt, Überstand wird abgeschnitten -->
      <image
        class="background"
        href={background.url}
        x={layout.x}
        y={layout.y}
        width={layout.width}
        height={layout.height}
        preserveAspectRatio="xMidYMid slice"
        opacity={background.opacity}
      />
    {/if}
    {#each orderedPaths as path (path.key)}
      {@const level = focus?.edge(path.key) ?? null}
      <path
        d={path.d}
        class="edge"
        class:hl-down={level === 'down'}
        class:hl-up={level === 'up'}
        style:stroke-width={path.width === undefined ? undefined : `${path.width}px`} />
    {/each}
    {#each layout.families as junction (junction.id)}
      {@const mark = marks.get(junction.id) ?? 'plain'}
      {@const family = familiesById.get(junction.id)}
      {@const label = family ? marriageLabel(family, labelRoom.get(junction.id)) : null}
      <g
        class="junction"
        class:selected={junction.id === selectedFamilyId}
        class:dimmed={focus !== null && !focus.families.has(junction.id)}
        class:ended={mark === 'ended'}
        role="button"
        tabindex="0"
        aria-label={L.familyLabel}
        onclick={clickUnlessDragged(() => onselectfamily(junction.id))}
        onkeydown={(e) => e.key === 'Enter' && onselectfamily(junction.id)}
      >
        {#if mark === 'plain'}
          <circle class="dot" cx={junction.x} cy={junction.y} r="7" />
        {:else}
          {@const dx = RING_OFFSET[mark]}
          <ellipse class="ring-bg" cx={junction.x} cy={junction.y} rx={dx + RING_R + 2} ry={RING_R + 2} />
          <circle class="ring" cx={junction.x - dx} cy={junction.y} r={RING_R} />
          <circle class="ring" cx={junction.x + dx} cy={junction.y} r={RING_R} />
        {/if}
        {#if label}
          <text
            class="marriage-date"
            x={junction.x}
            y={junction.y - RING_R - 4}
            font-size={MARRIAGE_FONT}
            text-anchor="middle">{label}</text>
        {/if}
        {#if family}<title>{marriageTooltip(family)}</title>{/if}
      </g>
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
          dimmed={focus !== null && !focus.persons.has(node.id)}
          {variant}
          openTasks={showResearch ? (person.open_tasks ?? 0) : 0}
          up={toggleState(node.id, 'up')}
          down={toggleState(node.id, 'down')}
          marked={marked.has(node.id)}
          color={colors.get(node.id)}
          onselect={clickUnlessDragged(() => {
            if (ctrlClick && onmarktoggle) onmarktoggle(node.id);
            else onselectperson(node.id);
            ctrlClick = false;
          })}
          ontoggle={(direction) => clickUnlessDragged(() => ontoggle(node.id, direction))()}
        />
      {/if}
    {/each}
    {#each texts as t (t.id)}
      {@const box = textBox(t)}
      {@const line0 = alignLines(t.align, box)}
      <g
        class="free-text"
        class:selected={t.id === selectedTextId}
        data-text-id={t.id}
        transform="translate({t.x} {t.y})"
        role="button"
        tabindex="0"
        aria-label={t.text}
        onclick={clickUnlessDragged(() => onselecttext?.(t.id))}
        onkeydown={(e) => e.key === 'Enter' && onselecttext?.(t.id)}
      >
        <rect class="text-hit" class:framed={t.framed} width={box.width} height={box.height} rx="6" />
        <text
          font-size={box.fontSize}
          font-weight={t.bold ? 700 : 400}
          font-style={t.italic ? 'italic' : 'normal'}
          text-anchor={line0.anchor}
          style:fill={t.color ?? 'var(--text)'}
        >
          {#each box.lines as line, i (i)}
            <tspan x={line0.x} y={box.padding + box.fontSize * (0.95 + i * LINE_HEIGHT)}>{line || ' '}</tspan>
          {/each}
        </text>
      </g>
    {/each}
    {#if band}
      <rect
        class="band"
        x={Math.min(band.x1, band.x2)}
        y={Math.min(band.y1, band.y2)}
        width={Math.abs(band.x2 - band.x1)}
        height={Math.abs(band.y2 - band.y1)}
        stroke-width={1.5 / view.scale}
      />
    {/if}
  </g>
</svg>

<style>
  .background { pointer-events: none; } /* Klicks gehen an die Fläche (Fokus aufheben, Rahmen) */
  .free-text { cursor: move; outline: none; }
  .text-hit { fill: transparent; stroke: none; }
  .text-hit.framed { fill: var(--card-fill); stroke: var(--card-stroke); stroke-width: 1.2; }
  .free-text.selected .text-hit, .free-text:focus-visible .text-hit {
    stroke: var(--selected); stroke-width: 2; stroke-dasharray: 6 3;
  }
  .band { fill: var(--selected); fill-opacity: 0.08; stroke: var(--selected); stroke-dasharray: 6 4; }
  /* user-select: Ziehen von Karten/Ansicht soll keinen Text markieren */
  .tree {
    width: 100%;
    height: 100%;
    display: block;
    cursor: grab;
    touch-action: none;
    user-select: none;
    -webkit-user-select: none;
  }
  .tree:active { cursor: grabbing; }
  .edge { fill: none; stroke: var(--edge); stroke-width: 1.5; }
  .junction { cursor: pointer; outline: none; }
  .dot { fill: var(--panel); stroke: var(--edge); stroke-width: 1.5; }
  .junction:hover .dot, .junction.selected .dot, .junction:focus-visible .dot {
    fill: var(--selected); stroke: var(--selected);
  }
  /* Ehe-Symbol: verschlungene Ringe (bestehend), getrennte graue Ringe (beendet) */
  .ring-bg { fill: var(--panel); stroke: none; }
  .ring { fill: none; stroke: var(--ring, #b8862b); stroke-width: 2; }
  .junction.ended .ring { stroke: var(--edge); }
  .junction:hover .ring, .junction.selected .ring, .junction:focus-visible .ring {
    stroke: var(--selected); stroke-width: 2.5;
  }
  /* Hochzeitsdatum über den Ringen; heller Rand hält es auf kreuzenden Linien lesbar */
  .marriage-date {
    fill: var(--muted);
    stroke: var(--bg);
    stroke-width: 4;
    stroke-linejoin: round;
    paint-order: stroke;
  }
  .junction:hover .marriage-date, .junction.selected .marriage-date { fill: var(--selected); }
  /* Äste: runde Enden, Knotenpunkt als Astgabel in Linienfarbe */
  .branches .edge { stroke-linecap: round; }
  .branches .dot { fill: var(--edge); }
  /* Fokus: alles blass, außer den Linien der ausgewählten Person (Kinder kräftig, Eltern heller) */
  .edge, .junction { transition: opacity 0.15s; }
  .focused .edge { opacity: 0.3; }
  .focused .edge.hl-down, .focused .edge.hl-up { stroke: var(--selected); opacity: 1; }
  .focused .edge.hl-up { opacity: 0.6; }
  .focused:not(.branches) .edge.hl-down, .focused:not(.branches) .edge.hl-up { stroke-width: 3; }
  .junction.dimmed { opacity: 0.35; }
</style>
