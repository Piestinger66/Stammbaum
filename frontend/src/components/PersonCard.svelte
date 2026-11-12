<script lang="ts">
  import { thumbUrl } from '../lib/api/client';
  import { birthNameSuffix, fullName, initials, lifeSpan, truncate } from '../lib/format';
  import { L } from '../lib/labels.de';
  import type { StyleId } from '../lib/theme/styles';
  import type { ToggleState } from '../lib/tree/collapse';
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
    onselect,
    ontoggle,
  }: Props = $props();

  const PHOTO_R = 28;
  const PHOTO_CX = 38;
  const TEXT_X = 76;
  const TOGGLE_X = CARD_W - 26; // rechts, nicht mittig – dort setzen die Linien an

  // Blattform für „Baum mit Ästen“: links oben und rechts unten stark gerundet.
  const BIG = 30;
  const SMALL = 6;
  const LEAF = [
    `M ${BIG} 0 H ${CARD_W - SMALL} A ${SMALL} ${SMALL} 0 0 1 ${CARD_W} ${SMALL}`,
    `V ${CARD_H - BIG} A ${BIG} ${BIG} 0 0 1 ${CARD_W - BIG} ${CARD_H}`,
    `H ${SMALL} A ${SMALL} ${SMALL} 0 0 1 0 ${CARD_H - SMALL}`,
    `V ${BIG} A ${BIG} ${BIG} 0 0 1 ${BIG} 0 Z`,
  ].join(' ');

  // Bei „Äste“ wächst der Baum nach oben: Vorfahren liegen unter der Karte, Nachkommen darüber.
  const flipped = $derived(variant === 'branches');

  // Zeilen der Karte – leere Zeilen entfallen, der Rest rückt nach oben.
  const lines = $derived(
    [birthNameSuffix(person), lifeSpan(person), person.occupation ?? ''].filter(Boolean),
  );
  const clipId = $derived(`photo-clip-${person.id}`);

  const toggles = $derived(
    (
      [
        ['up', up, flipped ? CARD_H : 0],
        ['down', down, flipped ? 0 : CARD_H],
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
    <path class="body" d={LEAF} />
  {:else}
    <rect class="body" width={CARD_W} height={CARD_H} rx="8" />
  {/if}

  <clipPath id={clipId}><circle cx={PHOTO_CX} cy={CARD_H / 2} r={PHOTO_R} /></clipPath>
  {#if person.photo_url}
    <image
      href={thumbUrl(person.photo_url)}
      x={PHOTO_CX - PHOTO_R}
      y={CARD_H / 2 - PHOTO_R}
      width={PHOTO_R * 2}
      height={PHOTO_R * 2}
      clip-path="url(#{clipId})"
      preserveAspectRatio="xMidYMid slice"
    />
  {:else}
    <circle class="placeholder" cx={PHOTO_CX} cy={CARD_H / 2} r={PHOTO_R} />
    <text class="initials" x={PHOTO_CX} y={CARD_H / 2 + 6} text-anchor="middle">
      {initials(person)}
    </text>
  {/if}
  <circle class="photo-ring" cx={PHOTO_CX} cy={CARD_H / 2} r={PHOTO_R} />

  <text x={TEXT_X} y="22" class="name">{truncate(fullName(person), 22)}</text>
  {#each lines as line, i}
    <text x={TEXT_X} y={40 + i * 16} class="line">{truncate(line, 28)}</text>
  {/each}
  {#if person.warnings.length}
    <text x={CARD_W - 22} y="22" class="warn">
      ⚠<title>{person.warnings.map((w) => w.message).join('\n')}</title>
    </text>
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
  .toggle { outline: none; }
  .toggle rect { fill: var(--panel); stroke: var(--card-stroke); stroke-width: 1; }
  .toggle text { font-size: 13px; font-weight: 700; fill: var(--muted); }
  /* heller Rand: hebt den Schalter auch vom grünen Auswahlrahmen ab */
  .toggle.collapsed rect { fill: var(--accent); stroke: #fff; stroke-width: 2; }
  .toggle.collapsed text { fill: #fff; }
  .toggle:hover rect, .toggle:focus-visible rect { stroke: var(--selected); stroke-width: 2; }
</style>
