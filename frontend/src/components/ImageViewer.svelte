<script lang="ts">
  // Großansicht eines Bildes (Foto, Scan) im Programmfenster. Ein neues Fenster ginge nicht:
  // pywebview öffnet target="_blank" im System-Browser – der hat kein Sitzungs-Cookie (Plan 15).
  // Klick aufs Bild wechselt zwischen „ins Fenster einpassen“ und Originalgröße (Schrift lesen).
  import { L } from '../lib/labels.de';

  let { src, alt, onclose }: { src: string; alt: string; onclose: () => void } = $props();

  let dialog: HTMLDialogElement;
  let full = $state(false);

  $effect(() => {
    dialog.showModal();
  });
</script>

<!-- Escape schließt den Dialog von selbst (Ereignis „close“) -->
<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
<dialog
  bind:this={dialog}
  aria-label={alt}
  onclose={onclose}
  onclick={(e) => e.target === dialog && dialog.close()}
>
  <button type="button" class="icon close" aria-label={L.close} title={L.close} onclick={() => dialog.close()}>
    ×
  </button>
  <div class="frame" class:full>
    <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
    <img {src} {alt} title={full ? L.viewFit : L.viewFull} onclick={() => (full = !full)} />
  </div>
</dialog>

<style>
  dialog {
    width: 95vw;
    height: 95vh;
    max-width: none;
    max-height: none;
    padding: 0;
    border: 1px solid var(--card-stroke);
    border-radius: 8px;
    background: var(--panel);
    overflow: hidden;
  }
  dialog::backdrop { background: rgb(0 0 0 / 0.6); }
  .close {
    position: absolute;
    top: 0.3rem;
    right: 0.4rem;
    z-index: 1;
    background: var(--panel);
    border-radius: 6px;
  }
  .frame {
    width: 100%;
    height: 100%;
    overflow: auto;
    display: flex;
  }
  .frame img {
    margin: auto;
    max-width: 100%;
    max-height: 100%;
    cursor: zoom-in;
  }
  .frame.full img {
    max-width: none;
    max-height: none;
    cursor: zoom-out;
  }
</style>
