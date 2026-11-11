<script lang="ts">
  import { L } from '../lib/labels.de';
  import type { ViewText } from '../lib/types';

  interface Props {
    text: ViewText;
    /** Geänderten Text anzeigen und speichern. */
    onchange: (text: ViewText) => void;
    ondelete: () => void;
    onclose: () => void;
  }
  let { text, onchange, ondelete, onclose }: Props = $props();

  const set = (patch: Partial<ViewText>) => onchange({ ...text, ...patch });

  /** Text beim Verlassen des Feldes übernehmen; leer → alten Text wiederherstellen. */
  function commitText(area: HTMLTextAreaElement) {
    if (area.value.trim() === '') area.value = text.text;
    else if (area.value !== text.text) set({ text: area.value });
  }
</script>

<div class="panel">
  <header>
    <h2>{L.freeText}</h2>
    <button class="icon" onclick={onclose} aria-label={L.close}>×</button>
  </header>

  <label>
    {L.freeTextContent}
    <textarea rows="4" maxlength="2000" value={text.text} onblur={(e) => commitText(e.currentTarget)}
    ></textarea>
  </label>

  <fieldset>
    <legend>{L.textSize}</legend>
    {#each ['small', 'medium', 'large'] as const as size (size)}
      <label class="choice">
        <input
          type="radio"
          name="text-size"
          checked={text.size === size}
          onchange={() => set({ size })}
        />
        {L.textSizes[size]}
      </label>
    {/each}
  </fieldset>

  <fieldset>
    <legend>{L.textAlign}</legend>
    {#each ['left', 'center', 'right'] as const as align (align)}
      <label class="choice">
        <input
          type="radio"
          name="text-align"
          checked={text.align === align}
          onchange={() => set({ align })}
        />
        {L.textAligns[align]}
      </label>
    {/each}
  </fieldset>

  <label class="choice">
    <input type="checkbox" checked={text.bold} onchange={(e) => set({ bold: e.currentTarget.checked })} />
    {L.bold}
  </label>
  <label class="choice">
    <input type="checkbox" checked={text.italic} onchange={(e) => set({ italic: e.currentTarget.checked })} />
    {L.italic}
  </label>
  <label class="choice">
    <input type="checkbox" checked={text.framed} onchange={(e) => set({ framed: e.currentTarget.checked })} />
    {L.framed}
  </label>
  <label class="choice">
    <input
      type="checkbox"
      checked={text.color !== null}
      onchange={(e) => set({ color: e.currentTarget.checked ? '#2b2b2b' : null })}
    />
    {L.ownColor}
    {#if text.color !== null}
      <input type="color" class="color" value={text.color} onchange={(e) => set({ color: e.currentTarget.value })} />
    {/if}
  </label>

  <p class="muted hint">{L.freeTextHint}</p>
  <div class="buttons">
    <button class="danger" onclick={() => confirm(L.confirmDeleteText) && ondelete()}>
      {L.deleteText}
    </button>
  </div>
</div>

<style>
  fieldset { border: none; padding: 0; margin: 0.6rem 0; }
  legend { font-size: 0.85rem; color: var(--muted); margin-bottom: 0.3rem; }
  .panel label.choice { display: flex; align-items: center; gap: 0.5rem; color: var(--text); font-size: 1rem; }
  .choice input { width: auto; }
  .color { width: 3.2rem; height: 1.8rem; padding: 0.1rem; margin-left: auto; }
  textarea { width: 100%; resize: vertical; }
  .hint { font-size: 0.85rem; }
</style>
