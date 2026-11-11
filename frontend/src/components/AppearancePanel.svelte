<script lang="ts">
  import { COLOR_LABELS, L, STYLE_LABELS } from '../lib/labels.de';
  import {
    isCustom,
    resetStyle,
    resolveColors,
    SLOT_IDS,
    STYLES,
    withColor,
    type Appearance,
    type ColorSlot,
    type StyleId,
  } from '../lib/theme/styles';

  interface Props {
    appearance: Appearance;
    /** Darstellung der aktuellen Ansicht. */
    style: StyleId;
    /** Darstellung der aktuellen Ansicht wechseln. */
    onstyle: (style: StyleId) => void;
    /** Nur anzeigen (z. B. während der Farbwähler offen ist), nicht speichern. */
    onpreview: (appearance: Appearance) => void;
    /** Anzeigen und speichern. */
    onsave: (appearance: Appearance) => void;
    onclose: () => void;
  }
  let { appearance, style, onstyle, onpreview, onsave, onclose }: Props = $props();

  const colors = $derived(resolveColors(appearance, style));
  const hasCustom = $derived(appearance.colors[style] !== undefined);

  const pick = (slot: ColorSlot, e: Event) =>
    withColor(appearance, style, slot, (e.currentTarget as HTMLInputElement).value);
</script>

<div class="panel">
  <header>
    <h2>{L.appearance}</h2>
    <button class="icon" onclick={onclose} aria-label={L.close}>×</button>
  </header>

  <fieldset>
    <legend>{L.appearance}</legend>
    {#each STYLES as option (option)}
      <label class="choice">
        <input
          type="radio"
          name="style"
          checked={style === option}
          onchange={() => onstyle(option)}
        />
        {STYLE_LABELS[option]}
      </label>
    {/each}
  </fieldset>
  <p class="muted hint">{L.appearanceViewHint}</p>

  <h3>{L.colors} ({STYLE_LABELS[style]})</h3>
  <p class="muted hint">{L.appearanceHint}</p>
  {#each SLOT_IDS as slot (slot)}
    <label class="color">
      <span>
        {COLOR_LABELS[slot]}
        {#if isCustom(appearance, style, slot)}
          <small class="custom">{L.colorCustom}</small>
        {/if}
      </span>
      <!-- input: live anzeigen; change (Wähler geschlossen): speichern -->
      <input
        type="color"
        value={colors[slot]}
        oninput={(e) => onpreview(pick(slot, e))}
        onchange={(e) => onsave(pick(slot, e))}
      />
    </label>
  {/each}

  <div class="buttons">
    <button disabled={!hasCustom} onclick={() => onsave(resetStyle(appearance, style))}>
      {L.resetColors}
    </button>
  </div>
</div>

<style>
  fieldset { border: none; padding: 0; margin: 1rem 0 0; }
  legend { font-size: 0.85rem; color: var(--muted); margin-bottom: 0.3rem; }
  .panel label.choice { display: flex; align-items: center; gap: 0.5rem; color: var(--text); font-size: 1rem; }
  .choice input { width: auto; }
  .hint { font-size: 0.85rem; margin: 0 0 0.6rem; }
  .panel label.color {
    display: flex;
    justify-content: space-between;
    align-items: center;
    color: var(--text);
    font-size: 0.95rem;
  }
  .color input { width: 3.2rem; height: 1.8rem; padding: 0.1rem; cursor: pointer; }
  .custom { color: var(--accent); margin-left: 0.4rem; }
</style>
