<script lang="ts">
  import { birthNameSuffix, fullName, lifeSpan, truncate } from '../lib/format';
  import { CARD_H, CARD_W } from '../lib/tree/layout';
  import type { Person } from '../lib/types';

  interface Props {
    person: Person;
    x: number;
    y: number;
    selected: boolean;
    onselect: () => void;
  }
  let { person, x, y, selected, onselect }: Props = $props();

  // Zeilen der Karte – leere Zeilen entfallen, der Rest rückt nach oben.
  const lines = $derived(
    [birthNameSuffix(person), lifeSpan(person), person.occupation ?? ''].filter(Boolean),
  );
</script>

<g
  class="card"
  class:selected
  class:male={person.sex === 'M'}
  class:female={person.sex === 'F'}
  transform="translate({x} {y})"
  role="button"
  tabindex="0"
  aria-label={fullName(person)}
  onclick={onselect}
  onkeydown={(e) => e.key === 'Enter' && onselect()}
>
  <rect width={CARD_W} height={CARD_H} rx="8" />
  <text x="10" y="22" class="name">{truncate(fullName(person), 22)}</text>
  {#each lines as line, i}
    <text x="10" y={40 + i * 16} class="line">{truncate(line, 28)}</text>
  {/each}
  {#if person.warnings.length}
    <text x={CARD_W - 22} y="22" class="warn">
      ⚠<title>{person.warnings.map((w) => w.message).join('\n')}</title>
    </text>
  {/if}
</g>

<style>
  .card { cursor: pointer; outline: none; }
  rect { fill: var(--card-fill); stroke: var(--card-stroke); stroke-width: 1.2; }
  .male rect { fill: var(--card-male); }
  .female rect { fill: var(--card-female); }
  .selected rect, .card:focus-visible rect { stroke: var(--selected); stroke-width: 3; }
  .name { font-size: 14px; font-weight: 600; fill: var(--text); }
  .line { font-size: 12px; fill: var(--muted); }
  .warn { font-size: 15px; fill: var(--warning); }
</style>
