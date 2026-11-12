<script lang="ts">
  import { fullName, lifeSpan } from '../lib/format';
  import { L } from '../lib/labels.de';
  import { searchPersons } from '../lib/search';
  import type { Person } from '../lib/types';

  interface Props {
    persons: Person[];
    onpick: (personId: number) => void;
    /** Strg+F springt in dieses Feld – nur beim Suchfeld der Werkzeugleiste. */
    shortcut?: boolean;
    placeholder?: string;
    /** Beim Erscheinen gleich hineinschreiben können (Auswahl beim Verbinden). */
    autofocus?: boolean;
    /** Esc im Feld – z. B. die Auswahl beim Verbinden schließen. */
    oncancel?: () => void;
    /** Volle Breite statt fester Breite der Werkzeugleiste. */
    wide?: boolean;
  }
  let {
    persons,
    onpick,
    shortcut = false,
    placeholder = L.searchPlaceholder,
    autofocus = false,
    oncancel,
    wide = false,
  }: Props = $props();

  let query = $state('');
  let open = $state(false);
  let active = $state(0);
  let input: HTMLInputElement;

  const results = $derived(searchPersons(persons, query));
  // Eindeutige IDs: Es kann mehrere Suchfelder gleichzeitig geben.
  const uid = $props.id();
  const listId = `search-results-${uid}`;
  const optionId = (i: number) => `search-option-${uid}-${i}`;
  $effect(() => {
    if (autofocus) input.focus();
  });

  function pick(person: Person) {
    onpick(person.id);
    query = '';
    open = false;
    input.blur();
  }

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (!results.length) return;
      open = true;
      const step = e.key === 'ArrowDown' ? 1 : -1;
      active = (active + step + results.length) % results.length;
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (results[active]) pick(results[active]);
    } else if (e.key === 'Escape') {
      query = '';
      open = false;
      input.blur();
      oncancel?.();
    }
  }

  // Strg+F: Suchfeld statt Browsersuche (die hilft auf der Zeichenfläche wenig und
  // fehlt im späteren pywebview-Fenster ohnehin).
  function onWindowKeydown(e: KeyboardEvent) {
    if (shortcut && (e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'f') {
      e.preventDefault();
      input.focus();
      input.select();
    }
  }
</script>

<svelte:window onkeydown={onWindowKeydown} />

<div class="search" class:wide>
  <input
    bind:this={input}
    bind:value={query}
    type="search"
    {placeholder}
    aria-label={L.search}
    role="combobox"
    aria-autocomplete="list"
    aria-expanded={open && query.trim() !== ''}
    aria-controls={listId}
    aria-activedescendant={open && results.length ? optionId(active) : undefined}
    oninput={() => {
      open = true;
      active = 0;
    }}
    onfocus={() => (open = true)}
    onblur={() => (open = false)}
    {onkeydown}
  />
  {#if open && query.trim() !== ''}
    <ul id={listId} role="listbox" aria-label={L.search}>
      {#each results as person, i (person.id)}
        <!-- mousedown statt click: sonst schließt das blur des Felds die Liste vorher -->
        <li
          id={optionId(i)}
          role="option"
          aria-selected={i === active}
          class:active={i === active}
          onmousedown={(e) => {
            e.preventDefault();
            pick(person);
          }}
          onmouseenter={() => (active = i)}
        >
          <span class="name">{fullName(person)}</span>
          {#if person.birth_name}<span class="muted"> geb. {person.birth_name}</span>{/if}
          <span class="dates">{lifeSpan(person)}</span>
        </li>
      {:else}
        <li class="empty muted" role="option" aria-selected="false" aria-disabled="true">
          {L.noResults}
        </li>
      {/each}
    </ul>
  {/if}
</div>

<style>
  .search { position: relative; width: 18rem; }
  .search.wide { width: 100%; }
  input { border: 1px solid var(--card-stroke); border-radius: 6px; }
  ul {
    position: absolute;
    z-index: 10;
    top: calc(100% + 4px);
    left: 0;
    right: 0;
    margin: 0;
    padding: 0.25rem 0;
    list-style: none;
    background: var(--panel);
    border: 1px solid var(--card-stroke);
    border-radius: 6px;
    box-shadow: 0 4px 14px rgb(0 0 0 / 0.12);
    max-height: 22rem;
    overflow-y: auto;
  }
  li { padding: 0.35rem 0.7rem; cursor: pointer; }
  li.active { background: var(--bg); }
  li.empty { cursor: default; }
  .name { font-weight: 600; }
  .dates { display: block; font-size: 0.85rem; color: var(--muted); }
</style>
