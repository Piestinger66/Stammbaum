<script lang="ts">
  // Ortsfeld mit Vorschlägen aus dem Ortsverzeichnis (Plan 19). Gespeichert wird weiter der
  // Name – das Backend findet den Ort (Schreibung egal) oder legt ihn neu an.
  import { L } from '../lib/labels.de';
  import { filterPlaces, isNewPlace, matchingPlace } from '../lib/places';
  import type { Place } from '../lib/types';

  interface Props {
    label: string;
    value: string | null;
    /** Ortsverzeichnis – einmal vom Formular geladen, für alle Ortsfelder gemeinsam. */
    places: Place[];
  }
  let { label, value = $bindable(), places }: Props = $props();

  const listId = $props.id();
  let focused = $state(false);
  let dismissed = $state(false); // Esc oder Auswahl: Liste zu, bis wieder getippt wird
  let active = $state(-1); // markierter Vorschlag (Pfeiltasten), -1 = keiner

  const hits = $derived(filterPlaces(places, value ?? ''));
  // Steht genau ein vorhandener Ort schon so im Feld, braucht es keine Liste mehr.
  const exact = $derived(hits.length === 1 && hits[0].name === value);
  const open = $derived(focused && !dismissed && hits.length > 0 && !exact);
  const match = $derived(matchingPlace(places, value));
  const hint = $derived(
    isNewPlace(places, value)
      ? L.placeNew
      : match && match.name !== value?.trim()
        ? L.placeExisting(match.name)
        : '',
  );

  function pick(place: Place) {
    value = place.name;
    dismissed = true;
    active = -1;
  }

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      dismissed = false;
      active = Math.min(active + 1, hits.length - 1);
    } else if (e.key === 'ArrowUp' && open) {
      e.preventDefault();
      active = Math.max(active - 1, -1);
    } else if (e.key === 'Enter' && open && active >= 0) {
      e.preventDefault(); // sonst würde das Formular gespeichert
      pick(hits[active]);
    } else if (e.key === 'Escape' && open) {
      e.preventDefault();
      e.stopPropagation(); // nur die Liste schließen, nicht das Formular
      dismissed = true;
      active = -1;
    }
  }
</script>

<div class="place">
  <label>
    {label}
    <input
      bind:value
      role="combobox"
      autocomplete="off"
      aria-autocomplete="list"
      aria-expanded={open}
      aria-controls={listId}
      aria-activedescendant={open && active >= 0 ? `${listId}-${active}` : undefined}
      onfocus={() => (focused = true)}
      onblur={() => {
        focused = false;
        active = -1;
      }}
      oninput={() => {
        dismissed = false;
        active = -1;
      }}
      {onkeydown}
    />
  </label>
  {#if open}
    <ul id={listId} role="listbox" aria-label={L.placeSuggestions}>
      {#each hits as place, i (place.id)}
        <!-- mousedown statt click: sonst verliert das Feld vorher den Fokus und die Liste
             verschwindet; per Tastatur wählt man mit den Pfeiltasten + Enter -->
        <!-- svelte-ignore a11y_click_events_have_key_events -->
        <li
          id="{listId}-{i}"
          role="option"
          aria-selected={i === active}
          class:active={i === active}
          onmousedown={(e) => {
            e.preventDefault();
            pick(place);
          }}
        >
          {place.name}
          {#if place.parish}<small>{place.parish}</small>{/if}
        </li>
      {/each}
    </ul>
  {/if}
  {#if hint}<p class="hint">{hint}</p>{/if}
</div>

<style>
  .place { position: relative; margin-bottom: 0.6rem; }
  .place label { margin-bottom: 0; }
  ul {
    position: absolute;
    left: 0;
    right: 0;
    z-index: 5;
    list-style: none;
    margin: 0.1rem 0 0;
    padding: 0;
    max-height: 14rem;
    overflow-y: auto;
    background: var(--panel);
    border: 1px solid var(--card-stroke);
    border-radius: 4px;
    box-shadow: 0 4px 12px rgb(0 0 0 / 15%);
  }
  li {
    display: flex;
    justify-content: space-between;
    gap: 0.5rem;
    padding: 0.3rem 0.5rem;
    cursor: pointer;
    color: var(--text);
  }
  li:hover, li.active { background: var(--bg); }
  li small { color: var(--muted); }
  .hint { margin: 0.15rem 0 0; font-size: 0.8rem; color: var(--muted); }
</style>
