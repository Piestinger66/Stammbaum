<script lang="ts">
  import { thumbUrl } from '../lib/api/client';
  import { fullName, initials } from '../lib/format';
  import { L } from '../lib/labels.de';
  import type { StyleId } from '../lib/theme/styles';
  import type { ToggleState } from '../lib/tree/collapse';
  import {
    cardHeight,
    infoLines,
    infoTop,
    LINE_STEP,
    NAME_STEP,
    NAME_Y,
    nameLines,
  } from '../lib/tree/cardContent';
  import { CARD_H, CARD_W } from '../lib/tree/layout';
  import type { Person } from '../lib/types';

  interface Props {
    person: Person;
    x: number;
    y: number;
    selected: boolean;
    flash?: boolean;
    /** Blass zeichnen – gehört nicht zum Fokus der ausgewählten Person. */
    dimmed?: boolean;
    /** Für das gemeinsame Verschieben markiert (Strg+Klick oder Rahmen). */
    marked?: boolean;
    /** Gruppenfarbe dieser Ansicht – als kräftiger Rand. */
    color?: string;
    /** Darstellung: bestimmt Kartenform und Lage der Klapp-Schalter. */
    variant?: StyleId;
    /** Klapp-Schalter oben/unten; null = dort gibt es nichts zum Einklappen. */
    up?: ToggleState | null;
    down?: ToggleState | null;
    /** Offene Rechercheaufgaben (Plan 20) – 0 = kein Zeichen (auch wenn abgeschaltet). */
    openTasks?: number;
    onselect: () => void;
    ontoggle?: (direction: 'up' | 'down') => void;
  }
  let {
    person,
    x,
    y,
    selected,
    flash = false,
    dimmed = false,
    marked = false,
    color,
    variant = 'classic',
    up = null,
    down = null,
    openTasks = 0,
    onselect,
    ontoggle,
  }: Props = $props();

  const PHOTO_R = 28;
  const PHOTO_CX = 38;
  // Foto oben an fester Stelle (Plan 17) – bei höheren Karten bleibt es auf Höhe des Namens.
  const PHOTO_CY = CARD_H / 2;
  const TEXT_X = 76;
  const TOGGLE_X = CARD_W - 26; // rechts, nicht mittig – dort setzen die Linien an

  // Blattform für „Baum mit Ästen“: links oben und rechts unten stark gerundet.
  const BIG = 30;
  const SMALL = 6;
  const leaf = (h: number) =>
    [
      `M ${BIG} 0 H ${CARD_W - SMALL} A ${SMALL} ${SMALL} 0 0 1 ${CARD_W} ${SMALL}`,
      `V ${h - BIG} A ${BIG} ${BIG} 0 0 1 ${CARD_W - BIG} ${h}`,
      `H ${SMALL} A ${SMALL} ${SMALL} 0 0 1 0 ${h - SMALL}`,
      `V ${BIG} A ${BIG} ${BIG} 0 0 1 ${BIG} 0 Z`,
    ].join(' ');

  // Bei „Äste“ wächst der Baum nach oben: Vorfahren liegen unter der Karte, Nachkommen darüber.
  const flipped = $derived(variant === 'branches');

  // Inhalt und Höhe (Plan 17): Name bis zu zwei Zeilen, darunter die Angaben – leere entfallen.
  const names = $derived(nameLines(person));
  const lines = $derived(infoLines(person));
  const linesTop = $derived(infoTop(names.length));
  const h = $derived(cardHeight(person));
  const clipId = $derived(`photo-clip-${person.id}`);

  const toggles = $derived(
    (
      [
        ['up', up, flipped ? h : 0],
        ['down', down, flipped ? 0 : h],
      ] as const
    ).flatMap(([direction, state, ty]) => {
      if (!state) return [];
      const label = state.collapsed ? `+${state.hidden}` : '−';
      const title =
        direction === 'up'
          ? state.collapsed
            ? L.expandAncestors(state.hidden)
            : L.collapseAncestors
          : state.collapsed
            ? L.expandDescendants(state.hidden)
            : L.collapseDescendants;
      const w = Math.max(22, 10 + 8 * label.length);
      return [{ direction, ty, label, title, collapsed: state.collapsed, w }];
    }),
  );

  // Recherche-Zeichen (Plan 20): Kapsel auf der Oberkante wie die Klapp-Schalter – ändert die
  // Kartenhöhe nicht; rechts endet sie vor dem Platz des oberen Schalters.
  const research = $derived.by(() => {
    if (openTasks <= 0) return null;
    const label = `🔍 ${openTasks}`;
    const w = 26 + 7 * String(openTasks).length;
    return { label, w, x: TOGGLE_X - 26 - w, title: L.openTasksTitle(openTasks) };
  });

  function toggle(e: Event, direction: 'up' | 'down') {
    e.stopPropagation(); // nicht zusätzlich die Karte auswählen
    ontoggle?.(direction);
  }
</script>

<!-- data-person-id: TreeView erkennt daran, dass eine Karte gezogen wird -->
<g
  class="card"
  data-person-id={person.id}
  class:selected
  class:flash
  class:dimmed
  class:marked
  class:colored={color !== undefined}
  style:--group={color}
  class:male={person.sex === 'M'}
  class:female={person.sex === 'F'}
  transform="translate({x} {y})"
  role="button"
  tabindex="0"
  aria-label={fullName(person)}
  onclick={onselect}
  onkeydown={(e) => e.key === 'Enter' && onselect()}
>
  {#if variant === 'branches'}
    <path class="body" d={leaf(h)} />
  {:else}
    <rect class="body" width={CARD_W} height={h} rx="8" />
  {/if}

  <clipPath id={clipId}><circle cx={PHOTO_CX} cy={PHOTO_CY} r={PHOTO_R} /></clipPath>
  {#if person.photo_url}
    <image
      href={thumbUrl(person.photo_url)}
      x={PHOTO_CX - PHOTO_R}
      y={PHOTO_CY - PHOTO_R}
      width={PHOTO_R * 2}
      height={PHOTO_R * 2}
      clip-path="url(#{clipId})"
      preserveAspectRatio="xMidYMid slice"
    />
  {:else}
    <circle class="placeholder" cx={PHOTO_CX} cy={PHOTO_CY} r={PHOTO_R} />
    <text class="initials" x={PHOTO_CX} y={PHOTO_CY + 6} text-anchor="middle">
      {initials(person)}
    </text>
  {/if}
  <circle class="photo-ring" cx={PHOTO_CX} cy={PHOTO_CY} r={PHOTO_R} />

  {#each names as name, i}
    <text x={TEXT_X} y={NAME_Y + i * NAME_STEP} class="name">{name}</text>
  {/each}
  {#each lines as line, i}
    <text x={TEXT_X} y={linesTop + i * LINE_STEP} class="line">{line}</text>
  {/each}
  {#if person.warnings.length}
    <text x={CARD_W - 22} y={NAME_Y} class="warn">
      ⚠<title>{person.warnings.map((w) => w.message).join('\n')}</title>
    </text>
  {/if}

  {#if research}
    <g class="research" transform="translate({research.x} 0)">
      <title>{research.title}</title>
      <rect y="-9" width={research.w} height="18" rx="9" />
      <text x={research.w / 2} y="4" text-anchor="middle">{research.label}</text>
    </g>
  {/if}

  {#each toggles as t (t.direction)}
    <g
      class="toggle"
      class:collapsed={t.collapsed}
      transform="translate({TOGGLE_X} {t.ty})"
      role="button"
      tabindex="0"
      aria-label={t.title}
      onclick={(e) => toggle(e, t.direction)}
      onkeydown={(e) => e.key === 'Enter' && toggle(e, t.direction)}
    >
      <title>{t.title}</title>
      <rect x={-t.w / 2} y="-11" width={t.w} height="22" rx="11" />
      <text y="4.5" text-anchor="middle">{t.label}</text>
    </g>
  {/each}
</g>

<style>
  .card { cursor: move; outline: none; transition: opacity 0.15s; }
  .card.dimmed { opacity: 0.35; }
  /* vor .marked/.selected, damit Markierung und Auswahl sichtbar bleiben */
  .colored .body { stroke: var(--group); stroke-width: 4; }
  .marked .body { stroke: var(--selected); stroke-width: 3; stroke-dasharray: 8 4; }
  .body { fill: var(--card-fill); stroke: var(--card-stroke); stroke-width: 1.2; }
  .male .body { fill: var(--card-male); }
  .female .body { fill: var(--card-female); }
  .selected .body, .card:focus-visible .body { stroke: var(--selected); stroke-width: 3; }
  .flash .body { animation: flash 1.4s ease-out; }
  @keyframes flash {
    0%, 40% { stroke: var(--selected); stroke-width: 8; }
    100% { stroke-width: 3; }
  }
  .placeholder { fill: var(--bg); }
  .photo-ring { fill: none; stroke: var(--card-stroke); stroke-width: 1; }
  .initials { font-size: 17px; font-weight: 600; fill: var(--muted); }
  .name { font-size: 14px; font-weight: 600; fill: var(--text); }
  .line { font-size: 12px; fill: var(--muted); }
  .warn { font-size: 15px; fill: var(--warning); }
  .research rect { fill: var(--panel); stroke: var(--accent); stroke-width: 1.2; }
  .research text { font-size: 11px; font-weight: 600; fill: var(--text); }
  .toggle { outline: none; }
  .toggle rect { fill: var(--panel); stroke: var(--card-stroke); stroke-width: 1; }
  .toggle text { font-size: 13px; font-weight: 700; fill: var(--muted); }
  /* heller Rand: hebt den Schalter auch vom grünen Auswahlrahmen ab */
  .toggle.collapsed rect { fill: var(--accent); stroke: #fff; stroke-width: 2; }
  .toggle.collapsed text { fill: #fff; }
  .toggle:hover rect, .toggle:focus-visible rect { stroke: var(--selected); stroke-width: 2; }
</style>
