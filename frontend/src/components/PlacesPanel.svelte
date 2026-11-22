<script lang="ts">
  // Übersicht „Orte“ (Plan 19, Tranche D): Ortsverzeichnis durchsuchen, Orte bearbeiten
  // (Kirchengemeinde, Koordinaten, Notiz), sehen wo sie verwendet werden (mit Sprung zur
  // Person/Familie), doppelte zusammenführen und unbenutzte löschen.
  import { onMount } from 'svelte';
  import {
    createPlace,
    deletePlace,
    listPlaces,
    mergePlace,
    placeUses,
    updatePlace,
  } from '../lib/api/places';
  import { FACT_LABELS, FAMILY_FACT_LABELS, L } from '../lib/labels.de';
  import { coordinateError, mapLink, parseCoordinate, searchPlaces } from '../lib/places';
  import type { Place, PlaceInput, PlaceUse } from '../lib/types';

  interface Props {
    onpickperson: (id: number) => void;
    onpickfamily: (id: number) => void;
    /** Nach Umbenennen/Zusammenführen: Baum neu laden (Karten zeigen den Ortsnamen). */
    onchanged: () => void;
    onclose: () => void;
  }
  let { onpickperson, onpickfamily, onchanged, onclose }: Props = $props();

  /** Bearbeitungsstand: Koordinaten als Text, damit „48,2“ beim Tippen stehen bleibt. */
  interface PlaceForm {
    name: string;
    parish: string | null;
    latitude: string;
    longitude: string;
    note: string | null;
  }

  let places = $state<Place[]>([]);
  let query = $state('');
  /** Gewählter Ort (id null = neu) mit Bearbeitungsstand und Verwendungen. */
  let current = $state<{ id: number | null; form: PlaceForm; uses: PlaceUse[] } | null>(null);
  let mergeInto = $state<number | null>(null);
  let error = $state('');
  let busy = $state(false);
  const hits = $derived(searchPlaces(places, query));

  const latitude = $derived(current ? parseCoordinate(current.form.latitude) : null);
  const longitude = $derived(current ? parseCoordinate(current.form.longitude) : null);
  const coordError = $derived(coordinateError(latitude, longitude));
  const link = $derived(mapLink(latitude, longitude));
  const others = $derived(current ? places.filter((p) => p.id !== current?.id) : []);

  async function run(task: () => Promise<void>) {
    busy = true;
    error = '';
    try {
      await task();
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    } finally {
      busy = false;
    }
  }

  const load = async () => {
    places = await listPlaces();
  };
  onMount(() => run(load));

  const coordText = (value: number | null) => (value === null ? '' : String(value).replace('.', ','));
  const formOf = (p: Place): PlaceForm => ({
    name: p.name,
    parish: p.parish,
    latitude: coordText(p.latitude),
    longitude: coordText(p.longitude),
    note: p.note,
  });

  function open(place: Place) {
    run(async () => {
      current = { id: place.id, form: formOf(place), uses: await placeUses(place.id) };
      mergeInto = null;
    });
  }

  function startNew() {
    const form = { name: query.trim(), parish: null, latitude: '', longitude: '', note: null };
    current = { id: null, form, uses: [] };
    mergeInto = null;
  }

  function save() {
    const c = current;
    if (!c || coordError) return;
    const input: PlaceInput = {
      name: c.form.name,
      parish: c.form.parish,
      latitude,
      longitude,
      note: c.form.note,
    };
    run(async () => {
      const saved = c.id === null ? await createPlace(input) : await updatePlace(c.id, input);
      await load();
      current = { id: saved.id, form: formOf(saved), uses: c.uses };
      if (c.uses.length > 0) onchanged(); // neuer Name auf den Karten
    });
  }

  function remove() {
    const c = current;
    if (!c || c.id === null || !confirm(L.confirmDeletePlace(c.form.name))) return;
    const id = c.id;
    run(async () => {
      await deletePlace(id);
      current = null;
      await load();
    });
  }

  function merge() {
    const c = current;
    const target = places.find((p) => p.id === mergeInto);
    if (!c || c.id === null || !target) return;
    if (!confirm(L.confirmMerge(c.form.name, target.name, c.uses.length))) return;
    const id = c.id;
    run(async () => {
      const merged = await mergePlace(id, target.id);
      await load();
      current = { id: merged.id, form: formOf(merged), uses: await placeUses(merged.id) };
      mergeInto = null;
      onchanged();
    });
  }

  const factLabel = (use: PlaceUse) =>
    use.fact === 'marriage' ? FAMILY_FACT_LABELS.marriage : FACT_LABELS[use.fact];

  function jump(use: PlaceUse) {
    if (use.person_id !== null) onpickperson(use.person_id);
    else if (use.family_id !== null) onpickfamily(use.family_id);
  }
</script>

<div class="panel">
  <header>
    <h2>{L.places}</h2>
    <button type="button" class="icon" onclick={onclose} aria-label={L.close}>×</button>
  </header>

  {#if current}
    <button type="button" class="back" onclick={() => (current = null)}>← {L.allPlaces}</button>
    <form
      onsubmit={(e) => {
        e.preventDefault();
        save();
      }}
    >
      <label>{L.placeName}<input bind:value={current.form.name} required maxlength="200" /></label>
      <label>{L.placeParish}<input bind:value={current.form.parish} maxlength="300" /></label>
      <div class="coords">
        <label>
          {L.placeLatitude}
          <input bind:value={current.form.latitude} inputmode="decimal" />
        </label>
        <label>
          {L.placeLongitude}
          <input bind:value={current.form.longitude} inputmode="decimal" />
        </label>
      </div>
      {#if coordError}
        <p class="error" role="alert">
          {L.coordinateErrors[coordError as keyof typeof L.coordinateErrors]}
        </p>
      {:else if link}
        <a href={link} target="_blank" rel="noopener noreferrer">{L.showOnMap} ↗</a>
      {/if}
      <label>{L.placeNote}<textarea rows="3" bind:value={current.form.note}></textarea></label>
      <div class="buttons">
        <button type="submit" disabled={busy || !current.form.name.trim() || !!coordError}>
          {L.save}
        </button>
        {#if current.id !== null}
          <button
            type="button"
            class="danger"
            disabled={busy || current.uses.length > 0}
            title={current.uses.length > 0 ? L.placeInUse : undefined}
            onclick={remove}
          >
            {L.delete}
          </button>
        {/if}
      </div>
    </form>

    {#if current.id !== null}
      <h3>{L.placeUsedAt(current.uses.length)}</h3>
      <ul class="uses">
        {#each current.uses as use, i (i)}
          <li>
            <button type="button" class="link" onclick={() => jump(use)}>
              <span><strong>{use.owner_name}</strong> · {factLabel(use)}</span>
            </button>
          </li>
        {/each}
      </ul>
      {#if current.uses.length > 0}<p class="muted">{L.placeInUse}</p>{/if}

      {#if others.length > 0}
        <h3>{L.mergeTitle}</h3>
        <p class="muted">{L.mergeHint}</p>
        <label>
          {L.mergeTarget}
          <select bind:value={mergeInto}>
            <option value={null}>{L.mergeChoose}</option>
            {#each others as other (other.id)}
              <option value={other.id}>{other.name}</option>
            {/each}
          </select>
        </label>
        <button type="button" disabled={busy || mergeInto === null} onclick={merge}>
          {L.mergeButton}
        </button>
      {/if}
    {/if}
  {:else}
    <input type="search" placeholder={L.placeSearch} bind:value={query} />
    {#if places.length === 0 && !busy}<p class="muted">{L.noPlaces}</p>{/if}
    <ul class="list">
      {#each hits as place (place.id)}
        <li>
          <button type="button" class="link" onclick={() => open(place)}>
            <strong>{place.name}</strong>
            <small>
              {place.parish ? `${place.parish} · ` : ''}{L.placeUses(place.uses)}
            </small>
          </button>
        </li>
      {/each}
    </ul>
    <button type="button" onclick={startNew}>{L.newPlace(query.trim())}</button>
  {/if}

  {#if error}<p class="error" role="alert">{error}</p>{/if}
</div>

<style>
  form { display: flex; flex-direction: column; }
  .back { align-self: flex-start; margin-bottom: 0.6rem; }
  .coords { display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; }
  .coords input { width: 100%; box-sizing: border-box; }
  a { margin-bottom: 0.6rem; }
  ul { list-style: none; padding: 0; margin: 0.5rem 0; }
  .link {
    width: 100%;
    text-align: left;
    display: flex;
    flex-direction: column;
    background: none;
    border: none;
    border-bottom: 1px solid var(--card-stroke);
    border-radius: 0;
    padding: 0.4rem 0.2rem;
  }
  .link:hover, .link:focus-visible { background: var(--bg); }
  .link small { color: var(--muted); }
  h3 { margin: 1rem 0 0.2rem; font-size: 1rem; }
  select { width: 100%; }
</style>
