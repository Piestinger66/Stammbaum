<script lang="ts">
  import { untrack } from 'svelte';
  import {
    addChild,
    addParent,
    addPartner,
    blankPerson,
    deceasedCheckbox,
    deletePersonWithBackup,
    familiesAsPartner,
    familyLabel,
    normalizePersonInput,
    toPersonInput,
  } from '../lib/actions';
  import { api, deletePhoto, setPhotoCrop, thumbUrl, uploadPhoto } from '../lib/api/client';
  import { fullName, initials } from '../lib/format';
  import { FACT_LABELS, L, SEX_LABELS } from '../lib/labels.de';
  import { applyChange, candidates, type FamilyChange, type Relation } from '../lib/connect';
  import { listPlaces } from '../lib/api/places';
  import type { FuzzyDate, Person, PersonFact, PersonInput, Place, Tree } from '../lib/types';
  import ConnectPanel from './ConnectPanel.svelte';
  import CropEditor from './CropEditor.svelte';
  import DateInput from './DateInput.svelte';
  import FactCitations from './FactCitations.svelte';
  import ImageViewer from './ImageViewer.svelte';
  import ResearchList from './ResearchList.svelte';
  import { trackUnsaved } from '../lib/unsaved';
  import PlaceInput from './PlaceInput.svelte';
  import SearchBox from './SearchBox.svelte';

  interface Props {
    person: Person | null; // null = neue Person
    tree: Tree;
    /** Nach jeder Änderung: Baum neu laden und diese Person auswählen (null = keine). */
    onchanged: (selectPersonId: number | null) => void;
    onclose: () => void;
    /** Kurzer Hinweis oben (z. B. Dateiname der Sicherung nach dem Löschen). */
    onnotice?: (message: string) => void;
    /** Anzahl Belege einer Angabe hat sich geändert (Belege speichern sofort). */
    oncitationcount?: (fact: PersonFact, count: number) => void;
    /** Anzahl offener Rechercheaufgaben hat sich geändert (Plan 20, sofort gespeichert). */
    onopentasks?: (count: number) => void;
    /** Panel „Bericht als PDF“ mit dieser Person öffnen (Plan 22). */
    onreport?: (personId: number) => void;
  }
  let {
    person,
    tree,
    onchanged,
    onclose,
    onnotice,
    oncitationcount,
    onopentasks,
    onreport,
  }: Props = $props();

  // Startwert bewusst einmalig (untrack): Das Formular wird pro Datensatz neu erzeugt.
  let form = $state<PersonInput>(
    untrack(() => (person ? toPersonInput(person) : blankPerson())),
  );
  let invalid = $state({ birth_date: false, death_date: false });
  let error = $state('');
  let busy = $state(false);
  const partnerFamilies = $derived(person ? familiesAsPartner(tree, person.id) : []);
  // Vorauswahl: erste Verbindung – damit die Auswahlliste nie leer erscheint.
  const deceased = $derived(deceasedCheckbox(form));
  let childFamilyId = $state<number | null>(untrack(() => partnerFamilies[0]?.id ?? null));

  // Ortsverzeichnis für die Vorschläge (Plan 19) – ohne Liste geht das Feld trotzdem.
  let places = $state<Place[]>([]);
  listPlaces()
    .then((list) => (places = list))
    .catch(() => {});

  function setDate(field: 'birth_date' | 'death_date', value: FuzzyDate | null | undefined) {
    invalid[field] = value === undefined;
    if (value !== undefined) form[field] = value;
  }

  async function run(task: () => Promise<number | null>) {
    busy = true;
    error = '';
    try {
      onchanged(await task());
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    } finally {
      busy = false;
    }
  }

  const save = () =>
    run(async () => {
      const input = normalizePersonInput(form);
      return (person ? await api.updatePerson(person.id, input) : await api.createPerson(input)).id;
    });

  function remove() {
    if (person && confirm(L.confirmDeletePerson(fullName(person)))) {
      const target = person;
      run(async () => {
        // Mit Sicherung vorher (wie beim Löschen markierter Personen).
        onnotice?.(await deletePersonWithBackup(api, target));
        return null;
      });
    }
  }

  // Foto-Aktionen laden den Baum neu und erzeugen das Formular dabei neu – ungespeicherte
  // Eingaben gingen verloren. Deshalb erst nach dem Speichern erlaubt.
  const savedForm = untrack(() => JSON.stringify(form));
  const dirty = $derived(JSON.stringify(form) !== savedForm);
  $effect(() => trackUnsaved(() => dirty));
  let fileInput = $state<HTMLInputElement>();
  let viewingPhoto = $state(false);
  let cropping = $state(false); // Ausschnitt-Editor offen (nach dem Speichern: neues Formular)

  function onPhotoChosen(e: Event) {
    const input = e.currentTarget as HTMLInputElement;
    const file = input.files?.[0];
    input.value = ''; // dieselbe Datei erneut wählbar machen
    if (file && person) {
      const id = person.id;
      run(async () => (await uploadPhoto(id, file)).id);
    }
  }

  function removePhoto() {
    if (person && confirm(L.confirmRemovePhoto)) {
      const id = person.id;
      run(async () => {
        await deletePhoto(id);
        return id;
      });
    }
  }

  // Bestehende Person verbinden (Plan 7): erst suchen, dann in der Rückfrage bestätigen.
  // Nach dem Speichern lädt der Baum neu und erzeugt das Formular neu – das setzt beides zurück.
  let connecting = $state<Relation | null>(null);
  let chosenId = $state<number | null>(null);

  function startConnect(relation: Relation) {
    connecting = connecting === relation ? null : relation; // zweiter Klick schließt wieder
    chosenId = null;
  }

  function cancelConnect() {
    connecting = null;
    chosenId = null;
  }

  function connect(change: FamilyChange) {
    if (person) {
      const id = person.id;
      run(async () => {
        await applyChange(api, change);
        return id;
      });
    }
  }

  /** Schnellaktion für die gespeicherte Person ausführen (ID vorab festhalten). */
  function quick(action: (personId: number) => Promise<number>) {
    if (person) {
      const id = person.id;
      run(() => action(id));
    }
  }
</script>

<form
  class="panel"
  onsubmit={(e) => {
    e.preventDefault();
    save();
  }}
>
  <header>
    <h2>{person ? fullName(person) : L.newPerson}</h2>
    <button type="button" class="icon" onclick={onclose} aria-label={L.close}>×</button>
  </header>

  {#if person?.warnings.length}
    <ul class="warnings">
      {#each person.warnings as warning}<li>⚠ {warning.message}</li>{/each}
    </ul>
  {/if}

  {#if cropping && person?.photo_url}
    {@const id = person.id}
    <CropEditor
      src={person.photo_url}
      crop={person.photo_crop}
      {busy}
      onsave={(crop) => run(async () => (await setPhotoCrop(id, crop)).id)}
      oncancel={() => (cropping = false)}
    />
  {:else}
  <section class="photo" aria-label={L.photo}>
    {#if person?.photo_url}
      <!-- Vorschaubild = gewählter Ausschnitt; Klick zeigt das Original groß -->
      <button type="button" class="thumb" onclick={() => (viewingPhoto = true)}>
        <img src={thumbUrl(person.photo_url)} alt={L.photoAlt(fullName(person))} />
      </button>
      {#if viewingPhoto}
        <ImageViewer
          src={person.photo_url}
          alt={L.photoAlt(fullName(person))}
          onclose={() => (viewingPhoto = false)}
        />
      {/if}
    {:else}
      <div class="placeholder" aria-hidden="true">{person ? initials(person) : '?'}</div>
    {/if}
    <div class="photo-actions">
      {#if person}
        <input
          bind:this={fileInput}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          hidden
          onchange={onPhotoChosen}
        />
        <button type="button" disabled={busy || dirty} onclick={() => fileInput?.click()}>
          {person.photo_url ? L.replacePhoto : L.choosePhoto}
        </button>
        {#if person.photo_url}
          <button type="button" disabled={busy || dirty} onclick={() => (cropping = true)}>
            {L.chooseCrop}
          </button>
          <button type="button" class="danger" disabled={busy || dirty} onclick={removePhoto}>
            {L.removePhoto}
          </button>
        {/if}
        {#if dirty}<p class="muted">{L.photoSaveFirst}</p>{/if}
      {:else}
        <p class="muted">{L.photoAfterSave}</p>
      {/if}
    </div>
  </section>
  {/if}

  <!-- Belege je Angabe (Plan 18) – erst nach dem ersten Speichern möglich -->
  {#snippet cite(fact: PersonFact)}
    {#if person}
      <FactCitations
        owner={{ person_id: person.id }}
        {fact}
        label={FACT_LABELS[fact]}
        count={person.citation_counts?.[fact] ?? 0}
        oncount={(n) => oncitationcount?.(fact, n)}
      />
    {/if}
  {/snippet}

  <label>{L.givenNames}<input bind:value={form.given_names} /></label>
  <label>{L.surname}<input bind:value={form.surname} /></label>
  <label>{L.birthName}<input bind:value={form.birth_name} /></label>
  <label>{L.title}<input bind:value={form.title} /></label>
  {@render cite('name')}
  <label>
    {L.sex}
    <select bind:value={form.sex}>
      {#each Object.entries(SEX_LABELS) as [key, text]}<option value={key}>{text}</option>{/each}
    </select>
  </label>
  <DateInput label={L.birth} value={form.birth_date} onchange={(v) => setDate('birth_date', v)} />
  <PlaceInput label={L.birthPlace} bind:value={form.birth_place} {places} />
  {@render cite('birth')}
  <DateInput label={L.death} value={form.death_date} onchange={(v) => setDate('death_date', v)} />
  <label class="choice" title={deceased.disabled ? L.deceasedFromDate : ''}>
    <input
      type="checkbox"
      checked={deceased.checked}
      disabled={deceased.disabled}
      onchange={(e) => (form.deceased = e.currentTarget.checked)}
    />
    {L.deceased}
  </label>
  <PlaceInput label={L.deathPlace} bind:value={form.death_place} {places} />
  {@render cite('death')}
  <label>{L.occupation}<input bind:value={form.occupation} /></label>
  {@render cite('occupation')}
  <label>{L.notes}<textarea rows="4" bind:value={form.notes}></textarea></label>
  {#if person}
    <div class="general">{L.citations} – {FACT_LABELS.general}</div>
    {@render cite('general')}
  {:else}
    <p class="muted">{L.citationsAfterSave}</p>
  {/if}

  <!-- Rechercheaufgaben (Plan 20) – sofort gespeichert wie die Belege -->
  <h3 class="research-head">{L.research}</h3>
  {#if person}
    <ResearchList
      personId={person.id}
      count={person.open_tasks ?? 0}
      oncount={(n) => onopentasks?.(n)}
    />
  {:else}
    <p class="muted">{L.researchAfterSave}</p>
  {/if}

  {#if error}<p class="error" role="alert">{error}</p>{/if}

  <div class="buttons">
    <button type="submit" disabled={busy || invalid.birth_date || invalid.death_date}>
      {L.save}
    </button>
    {#if person}
      <button type="button" class="danger" onclick={remove} disabled={busy}>{L.delete}</button>
      {#if onreport}
        <!-- Ungespeichertes fragt App.select() vor dem Wechsel ab (lib/unsaved.ts) -->
        <button type="button" disabled={busy} onclick={() => person && onreport(person.id)}>
          {L.reportButton}
        </button>
      {/if}
    {/if}
  </div>

  {#if person}
    <section class="quick">
      <h3>{L.quickActions}</h3>
      <p class="muted">{L.quickActionHint}</p>
      {#snippet row(relation: Relation, label: string, title: string, create: () => void)}
        <div class="quick-row">
          <span>{label}</span>
          <button type="button" disabled={busy} {title} onclick={create}>{L.quickNew}</button>
          <button
            type="button"
            disabled={busy || dirty}
            title={dirty ? L.photoSaveFirst : undefined}
            aria-expanded={connecting === relation}
            onclick={() => startConnect(relation)}
          >
            {L.chooseExisting}
          </button>
        </div>
        {#if connecting === relation && person}
          {#if chosenId === null}
            <SearchBox
              persons={candidates(tree, person.id, relation)}
              onpick={(id) => (chosenId = id)}
              oncancel={cancelConnect}
              placeholder={L.chooseExistingHint}
              autofocus
              wide
            />
          {:else}
            <ConnectPanel
              {tree}
              {person}
              {relation}
              otherId={chosenId}
              {childFamilyId}
              {busy}
              onapply={connect}
              oncancel={cancelConnect}
            />
          {/if}
        {/if}
      {/snippet}

      {@render row('partner', L.quickPartner, L.addPartner, () =>
        quick((id) => addPartner(api, tree, id)),
      )}
      {#if partnerFamilies.length > 1}
        <label>
          {L.childOf}
          <select bind:value={childFamilyId}>
            {#each partnerFamilies as family}
              <option value={family.id}>{familyLabel(tree, family, person.id)}</option>
            {/each}
          </select>
        </label>
      {/if}
      {@render row('child', L.quickChild, L.addChild, () =>
        quick((id) => addChild(api, tree, id, childFamilyId)),
      )}
      {@render row('parent', L.quickParent, L.addParent, () =>
        quick((id) => addParent(api, tree, id)),
      )}
    </section>
  {/if}
</form>

<style>
  label.choice { display: flex; align-items: center; gap: 0.5rem; }
  .general { font-size: 0.85rem; color: var(--muted); margin-top: 0.3rem; }
  .research-head { margin: 1rem 0 0.4rem; }
  .choice input { width: auto; }
  .photo { display: flex; gap: 1rem; align-items: center; margin-bottom: 0.8rem; }
  .thumb { padding: 0; border: none; background: none; cursor: zoom-in; }
  .photo img, .placeholder {
    width: 120px;
    height: 120px;
    border-radius: 8px;
    border: 1px solid var(--card-stroke);
    object-fit: cover;
    display: block;
  }
  .placeholder {
    display: grid;
    place-items: center;
    font-size: 2rem;
    font-weight: 600;
    color: var(--muted);
    background: var(--bg);
  }
  .photo-actions { display: flex; flex-direction: column; gap: 0.4rem; align-items: flex-start; }
  .photo-actions p { margin: 0; font-size: 0.85rem; }
  .quick-row { display: flex; gap: 0.4rem; align-items: center; margin-bottom: 0.4rem; }
  .quick-row span { width: 5.5rem; font-weight: 600; }
  .quick-row button { flex: 1; }
</style>
