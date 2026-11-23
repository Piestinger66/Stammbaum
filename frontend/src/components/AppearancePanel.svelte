<script lang="ts">
  import { aspectRatio } from '../lib/format';
  import { COLOR_LABELS, L, STYLE_LABELS } from '../lib/labels.de';
  import {
    isCustom,
    resetStyle,
    resolveColors,
    showsResearch,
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
    /** Hintergrundbild der aktuellen Ansicht (Plan 6, Schritt 5). */
    background: { url: string | null; opacity: number };
    /** Fläche, die das Bild abdecken muss (Inhalt der Ansicht in Pixeln) – null bei leerem Baum. */
    area: { width: number; height: number } | null;
    onbackgroundfile: (file: File) => void;
    onbackgroundremove: () => void;
    /** Hintergrundbild vorübergehend aus-/einblenden (nicht gespeichert). */
    backgroundShown: boolean;
    onbackgroundshown: (shown: boolean) => void;
    /** Deckkraft: während des Ziehens nur anzeigen (save = false), beim Loslassen speichern. */
    onopacity: (opacity: number, save: boolean) => void;
    onclose: () => void;
  }
  let {
    appearance,
    style,
    onstyle,
    onpreview,
    onsave,
    background,
    area,
    onbackgroundfile,
    onbackgroundremove,
    backgroundShown,
    onbackgroundshown,
    onopacity,
    onclose,
  }: Props = $props();

  let fileInput: HTMLInputElement;
  function pickFile(e: Event) {
    const input = e.currentTarget as HTMLInputElement;
    const file = input.files?.[0];
    input.value = ''; // dieselbe Datei später erneut wählbar
    if (file) onbackgroundfile(file);
  }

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

  <h3>{L.research}</h3>
  <label class="choice">
    <input
      type="checkbox"
      checked={showsResearch(appearance)}
      onchange={(e) => onsave({ ...appearance, show_research: e.currentTarget.checked })}
    />
    {L.researchOnCards}
  </label>
  <p class="muted hint">{L.researchOnCardsHint}</p>

  <h3>{L.background}</h3>
  <p class="muted hint">{L.backgroundHint}</p>
  {#if area}
    <p class="area">{L.backgroundArea(area.width, area.height, aspectRatio(area.width, area.height))}</p>
  {/if}
  <input bind:this={fileInput} type="file" accept="image/jpeg,image/png,image/webp" hidden onchange={pickFile} />
  <div class="buttons">
    <button onclick={() => fileInput.click()}>
      {background.url ? L.backgroundReplace : L.backgroundChoose}
    </button>
    {#if background.url}
      <button class="danger" onclick={onbackgroundremove}>{L.backgroundRemove}</button>
    {/if}
  </div>
  {#if background.url}
    <label class="choice" title={L.backgroundShowHint}>
      <input
        type="checkbox"
        checked={backgroundShown}
        onchange={(e) => onbackgroundshown(e.currentTarget.checked)}
      />
      {L.backgroundShow}
    </label>
    <label class="opacity">
      {L.backgroundOpacity}: {Math.round(background.opacity * 100)} %
      <input
        type="range"
        min="0.05"
        max="1"
        step="0.05"
        value={background.opacity}
        oninput={(e) => onopacity(Number(e.currentTarget.value), false)}
        onchange={(e) => onopacity(Number(e.currentTarget.value), true)}
      />
    </label>
  {/if}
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
  .area { font-size: 0.85rem; margin: 0 0 0.6rem; padding: 0.4rem 0.6rem; background: var(--bg); border-radius: 4px; }
  .opacity { margin-top: 0.8rem; }
  .opacity input { width: 100%; }
</style>
