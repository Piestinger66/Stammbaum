<script lang="ts">
  import { untrack } from 'svelte';
  import { clampCrop, defaultCrop, MIN_CROP, moveCrop, previewStyle, resizeCrop } from '../lib/crop';
  import { L } from '../lib/labels.de';
  import type { Crop } from '../lib/types';

  interface Props {
    src: string; // Originalfoto
    crop: Crop | null; // gespeicherter Ausschnitt (null = Startausschnitt verwenden)
    busy: boolean;
    onsave: (crop: Crop) => void;
    oncancel: () => void;
  }
  let { src, crop: initial, busy, onsave, oncancel }: Props = $props();

  const BOX = 340; // größte Kantenlänge der Anzeige im Formular
  let natural = $state<{ width: number; height: number } | null>(null);
  let crop = $state<Crop | null>(null);
  let drag: { x: number; y: number } | null = null;

  // Bildschirm-Pixel pro Original-Pixel
  const scale = $derived(natural ? Math.min(BOX / natural.width, BOX / natural.height) : 1);

  function onload(e: Event) {
    const img = e.currentTarget as HTMLImageElement;
    natural = { width: img.naturalWidth, height: img.naturalHeight };
    const start = untrack(() => initial) ?? defaultCrop(natural.width, natural.height);
    crop = clampCrop(start, natural.width, natural.height);
  }

  function move(dx: number, dy: number) {
    if (crop && natural) crop = moveCrop(crop, dx, dy, natural.width, natural.height);
  }

  function resize(size: number) {
    if (crop && natural) crop = resizeCrop(crop, size, natural.width, natural.height);
  }

  function onpointerdown(e: PointerEvent) {
    (e.currentTarget as Element).setPointerCapture(e.pointerId);
    drag = { x: e.clientX, y: e.clientY };
  }

  function onpointermove(e: PointerEvent) {
    if (!drag) return;
    // Bildschirmbewegung in Original-Pixel umrechnen
    move((e.clientX - drag.x) / scale, (e.clientY - drag.y) / scale);
    drag = { x: e.clientX, y: e.clientY };
  }

  function onwheel(e: WheelEvent) {
    e.preventDefault();
    if (crop) resize(crop.size * (e.deltaY < 0 ? 0.92 : 1 / 0.92));
  }

  function onkeydown(e: KeyboardEvent) {
    if (!crop) return;
    const step = Math.max(1, Math.round(crop.size / 20)) * (e.shiftKey ? 5 : 1);
    const moves: Record<string, [number, number]> = {
      ArrowLeft: [-step, 0],
      ArrowRight: [step, 0],
      ArrowUp: [0, -step],
      ArrowDown: [0, step],
    };
    if (moves[e.key]) {
      e.preventDefault();
      move(...moves[e.key]);
    } else if (e.key === '+' || e.key === '-') {
      e.preventDefault();
      resize(crop.size * (e.key === '+' ? 0.92 : 1 / 0.92));
    }
  }
</script>

<div class="editor">
  <p class="muted hint">{L.cropHint}</p>
  <div
    class="stage"
    style:width={natural ? `${natural.width * scale}px` : `${BOX}px`}
    style:height={natural ? `${natural.height * scale}px` : `${BOX}px`}
  >
    <img {src} alt="" {onload} draggable="false" />
    {#if crop}
      <!-- Abgedunkelte Umgebung über einen großen Schatten; Kreis = Ausschnitt auf der Karte -->
      <div
        class="frame"
        role="slider"
        tabindex="0"
        aria-label={L.cropFrame}
        aria-valuenow={crop.size}
        aria-valuemin={MIN_CROP}
        aria-valuemax={natural ? Math.min(natural.width, natural.height) : 0}
        style:left="{crop.left * scale}px"
        style:top="{crop.top * scale}px"
        style:width="{crop.size * scale}px"
        style:height="{crop.size * scale}px"
        {onpointerdown}
        {onpointermove}
        onpointerup={() => (drag = null)}
        onpointercancel={() => (drag = null)}
        {onwheel}
        {onkeydown}
      ></div>
    {/if}
  </div>

  {#if crop && natural}
    <label class="size">
      {L.cropSize}
      <input
        type="range"
        min={MIN_CROP}
        max={Math.min(natural.width, natural.height)}
        value={crop.size}
        oninput={(e) => resize(Number(e.currentTarget.value))}
      />
    </label>
    <div class="previews">
      <span class="muted">{L.cropPreview}</span>
      <div
        class="preview round"
        style="background-image: url('{src}'); {previewStyle(crop, natural.width, natural.height, 56)}"
      ></div>
      <div
        class="preview"
        style="background-image: url('{src}'); {previewStyle(crop, natural.width, natural.height, 120)}"
      ></div>
    </div>
  {/if}

  <div class="buttons">
    <button type="button" disabled={!crop || busy} onclick={() => crop && onsave(crop)}>
      {L.cropSave}
    </button>
    <button type="button" disabled={busy} onclick={oncancel}>{L.cancel}</button>
  </div>
</div>

<style>
  .editor { display: flex; flex-direction: column; gap: 0.6rem; margin-bottom: 0.8rem; }
  .hint { margin: 0; font-size: 0.85rem; }
  .stage { position: relative; overflow: hidden; border-radius: 6px; background: var(--bg); }
  .stage img { width: 100%; height: 100%; display: block; user-select: none; }
  .frame {
    position: absolute;
    cursor: move;
    touch-action: none;
    outline: 2px solid #fff;
    box-shadow: 0 0 0 9999px rgb(0 0 0 / 0.55);
    border-radius: 2px;
  }
  .frame::after {
    content: '';
    position: absolute;
    inset: 0;
    border-radius: 50%;
    border: 1px dashed rgb(255 255 255 / 0.8);
  }
  .frame:focus-visible { outline: 3px solid var(--selected); }
  .size { display: flex; align-items: center; gap: 0.6rem; }
  .size input { flex: 1; }
  .previews { display: flex; align-items: center; gap: 0.8rem; }
  .preview {
    width: 120px;
    height: 120px;
    border-radius: 8px;
    border: 1px solid var(--card-stroke);
    background-repeat: no-repeat;
  }
  .preview.round { width: 56px; height: 56px; border-radius: 50%; }
  .buttons { display: flex; gap: 0.5rem; }
</style>
