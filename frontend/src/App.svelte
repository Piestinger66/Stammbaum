<script lang="ts">
  import { onMount, tick } from 'svelte';
  import AppearancePanel from './components/AppearancePanel.svelte';
  import FamilyForm from './components/FamilyForm.svelte';
  import GroupPanel from './components/GroupPanel.svelte';
  import PersonForm from './components/PersonForm.svelte';
  import Sidebar from './components/Sidebar.svelte';
  import TreeView from './components/TreeView.svelte';
  import ViewsPanel from './components/ViewsPanel.svelte';
  import RestorePanel from './components/RestorePanel.svelte';
  import GedcomPanel from './components/GedcomPanel.svelte';
  import ReportPanel from './components/ReportPanel.svelte';
  import PlacesPanel from './components/PlacesPanel.svelte';
  import ResearchPanel from './components/ResearchPanel.svelte';
  import SourcesPanel from './components/SourcesPanel.svelte';
  import TextPanel from './components/TextPanel.svelte';
  import TreePanel from './components/TreePanel.svelte';
  import { listTrees, loadTestfamily, openTree } from './lib/api/trees';
  import {
    currentTree,
    pageTitle,
    testfamilyQuestion,
    type TreeAction,
    type TreeInfo,
  } from './lib/trees';
  import { NEW_TEXT } from './lib/tree/texts';
  import { api } from './lib/api/client';
  import { saveImage } from './lib/api/files';
  import { fullName, nameList } from './lib/format';
  import { renderImage, type ImageFormat } from './lib/export/image';
  import { getAppearance, saveAppearance } from './lib/api/settings';
  import * as viewsApi from './lib/api/views';
  import { createHistory } from './lib/history';
  import {
    cssVars,
    DEFAULT_APPEARANCE,
    showsResearch,
    resolveColors,
    STYLE_LAYOUT,
    type Appearance,
    type StyleId,
  } from './lib/theme/styles';
  import { L } from './lib/labels.de';
  import {
    collapsible,
    EMPTY_COLLAPSE,
    isCollapsed,
    isEmpty,
    prune,
    reveal,
    toggle,
    toggleKey,
    visibleTree,
    type CollapseState,
    type Direction,
  } from './lib/tree/collapse';
  import { elkLayout } from './lib/tree/elkLayout';
  import { focusOf } from './lib/tree/focus';
  import { alignGroup, distributeGroup, toggleMark } from './lib/tree/group';
  import { EMPTY_LAYOUT } from './lib/tree/layout';
  import { maxCardHeight } from './lib/tree/cardContent';
  import { visibleBackground } from './lib/background';
  import { confirmLeave } from './lib/unsaved';
  import {
    buildLayout,
    flip,
    fromLayout,
    merge,
    placeMissing,
    rowStep,
    snap,
    toList,
    toPositions,
    type Positions,
  } from './lib/tree/positions';
  import type { Tree, View, ViewText } from './lib/types';

  type Selection =
    | { kind: 'person'; id: number }
    | { kind: 'family'; id: number }
    | { kind: 'new' }
    | { kind: 'appearance' }
    | { kind: 'views' }
    | { kind: 'restore' }
    | { kind: 'gedcom' }
    | { kind: 'report'; personId: number | null }
    | { kind: 'sources' }
    | { kind: 'places' }
    | { kind: 'research' }
    | { kind: 'trees'; mode: TreeAction }
    | { kind: 'text'; id: number }
    | null;

  let tree = $state<Tree>({ persons: [], families: [] });
  let selection = $state<Selection>(null);
  /** Seitenleiste wechseln – vorher nachfragen, wenn dort etwas ungespeichert ist.
   *  false = Nutzer bleibt lieber. (Nach dem Speichern setzt reload() direkt.) */
  function select(next: Selection): boolean {
    if (JSON.stringify(next) === JSON.stringify(selection)) return true;
    if (!confirmLeave()) return false;
    selection = next;
    return true;
  }
  let error = $state('');
  const showError = (e: unknown) => (error = e instanceof Error ? e.message : String(e));
  // Kurzer Hinweis (z. B. „Gespeichert als …“), verschwindet von selbst.
  let notice = $state('');
  let noticeTimer: ReturnType<typeof setTimeout> | undefined;
  function showNotice(message: string) {
    notice = message;
    clearTimeout(noticeTimer);
    noticeTimer = setTimeout(() => (notice = ''), 5000);
  }
  /** Ganze Ansicht als Bild speichern (Plan 6, Schritt 6). */
  async function exportImage(format: ImageFormat) {
    const svg = treeView?.element();
    if (!svg) return;
    try {
      const message = await saveImage(await renderImage(svg, format), format, currentView?.name ?? '');
      if (message) showNotice(message);
    } catch (e) {
      showError(e);
    }
  }

  let loading = $state(true);
  // Erst nach erfolgreichem Laden darf „Noch keine Personen“ erscheinen – sonst sähe z. B. eine
  // fehlende Sitzung (Plan 15) wie ein leerer, verlorener Baum aus.
  let treeLoaded = $state(false);
  let treeView = $state<ReturnType<typeof TreeView>>();

  // --- Farben (global je Darstellung, im Backend gespeichert) --------------------------
  // `appearance` ist das, was zu sehen ist – während der Farbwähler offen ist, kann das vom
  // gespeicherten Stand abweichen.
  let appearance = $state<Appearance>(DEFAULT_APPEARANCE);
  let savedAppearance: Appearance = DEFAULT_APPEARANCE;

  async function storeAppearance(next: Appearance) {
    appearance = next;
    try {
      appearance = savedAppearance = await saveAppearance(next);
    } catch (e) {
      appearance = savedAppearance; // letzten gespeicherten Stand wiederherstellen
      showError(e);
    }
  }

  // --- Ansichten: Darstellung, Klapp-Zustand und Positionen (Plan 5) -------------------
  let views = $state<View[]>([]);
  let viewId = $state<number | null>(null);
  const currentView = $derived(views.find((v) => v.id === viewId));
  const style = $derived<StyleId>(currentView?.style ?? 'classic');
  const styleLayout = $derived(STYLE_LAYOUT[style]);

  $effect(() => {
    // Auf <html> setzen, damit Baum, Seitenleiste und Panels dieselben Farben nutzen.
    const root = document.documentElement.style;
    for (const [name, value] of Object.entries(cssVars(resolveColors(appearance, style)))) {
      root.setProperty(name, value);
    }
  });

  // Zuletzt geöffnete Ansicht merkt sich der Browser – nur eine Bequemlichkeit.
  const ACTIVE_VIEW_KEY = 'stammbaum.view';
  function rememberedViewId(): number | null {
    try {
      return Number(window.localStorage.getItem(ACTIVE_VIEW_KEY)) || null;
    } catch {
      return null;
    }
  }
  function rememberViewId(id: number) {
    try {
      window.localStorage.setItem(ACTIVE_VIEW_KEY, String(id));
    } catch {
      // gesperrt (privates Fenster) – dann eben nicht
    }
  }

  /** Positionen der aktuellen Ansicht. `null` = noch nicht geladen. */
  let positions = $state.raw<Positions | null>(null);
  // Rückgängig/Wiederholen gemeinsam für Karten und freie Texte (nur Positionen).
  type Point = { x: number; y: number };
  type Change = { persons?: Positions; texts?: Map<number, Point> };
  const history = createHistory<Change>();
  /** Freie Texte der aktuellen Ansicht (Plan 6, Schritt 3). */
  let texts = $state<ViewText[]>([]);
  let needsFit = false;

  let collapse = $state<CollapseState>(EMPTY_COLLAPSE);
  const visibility = $derived(visibleTree(tree, collapse));
  const canCollapse = $derived(collapsible(tree));

  // Synchron aus den gespeicherten Positionen – ELK läuft nur noch bei Bedarf (arrange).
  const layout = $derived(
    positions ? buildLayout(visibility.tree, positions, styleLayout) : EMPTY_LAYOUT,
  );

  function setView(view: View) {
    views = views.map((v) => (v.id === view.id ? view : v));
  }

  // --- Hintergrundbild (Plan 6, Schritt 5) ----------------------------------------------
  async function uploadBackground(file: File) {
    if (viewId === null) return;
    try {
      setView(await viewsApi.uploadBackground(viewId, file));
    } catch (e) {
      showError(e);
    }
  }
  async function removeBackground() {
    const view = currentView;
    if (!view || !confirm(L.confirmRemoveBackground)) return;
    try {
      await viewsApi.deleteBackground(view.id);
      setView({ ...view, background_url: null });
    } catch (e) {
      showError(e);
    }
  }
  async function setOpacity(opacity: number, save: boolean) {
    const view = currentView;
    if (!view) return;
    setView({ ...view, background_opacity: opacity }); // sofort anzeigen
    if (!save) return;
    try {
      await viewsApi.updateView(view.id, { background_opacity: opacity });
    } catch (e) {
      showError(e);
    }
  }
  // Vorübergehend ausblenden (für alle Ansichten bis zum Neuladen, nicht gespeichert).
  // Der Bildexport nimmt das sichtbare SVG – ein ausgeblendetes Bild fehlt also auch dort.
  let backgroundShown = $state(true);
  const background = $derived(visibleBackground(currentView, backgroundShown));

  function setCollapse(next: CollapseState) {
    collapse = next;
    const id = viewId;
    if (id === null) return;
    viewsApi
      .updateView(id, { collapse: next })
      .then(setView)
      .catch(showError);
  }

  async function selectView(id: number) {
    viewId = id;
    rememberViewId(id);
    history.clear();
    positions = null;
    try {
      const view = await viewsApi.getView(id);
      if (viewId !== id) return; // inzwischen andere Ansicht gewählt
      collapse = view.collapse;
      positions = toPositions(view.positions);
      colors = new Map(view.positions.flatMap((p) => (p.color ? [[p.person_id, p.color]] : [])));
      texts = view.texts;
      needsFit = true;
    } catch (e) {
      showError(e);
    }
  }

  /** Positionen speichern; schlägt das fehl, den Stand des Backends wieder laden. */
  async function persist(part: Positions) {
    const id = viewId;
    const known = new Set(tree.persons.map((p) => p.id));
    const list = toList(part).filter((p) => known.has(p.person_id));
    if (id === null || list.length === 0) return;
    try {
      await viewsApi.savePositions(id, list);
    } catch (e) {
      showError(e);
      if (viewId === id) selectView(id);
    }
  }

  /** Positionen ändern (anzeigen + speichern), optional mit Rückgängig-Eintrag. */
  function applyPositions(part: Positions, record = false) {
    if (!positions) return;
    if (record) {
      const before: Positions = new Map();
      for (const id of part.keys()) {
        const old = positions.get(id);
        if (old) before.set(id, old);
      }
      history.push({ before: { persons: before }, after: { persons: part } });
    }
    positions = merge(positions, part);
    persist(part);
  }

  // ELK über den ganzen Baum – auch über eingeklappte Zweige, damit Klappen nichts verschiebt.
  let arrangeRun = 0;
  async function arrange(record: boolean) {
    const run = ++arrangeRun;
    const id = viewId;
    try {
      const result = fromLayout(await elkLayout(tree, styleLayout));
      if (run !== arrangeRun || id !== viewId || !positions) return;
      applyPositions(result, record);
      needsFit = true;
    } catch (e) {
      showError(e);
    }
  }

  // Ansicht ohne Positionen → ELK. Neue Personen → freier Platz neben einem Verwandten.
  $effect(() => {
    if (loading || !positions || tree.persons.length === 0) return;
    if (positions.size === 0) {
      arrange(false);
      return;
    }
    const placed = placeMissing(tree, positions, styleLayout);
    if (placed.size > 0) applyPositions(placed);
  });

  // Nach dem Laden einer Ansicht (oder „Neu anordnen“) den Baum einpassen.
  $effect(() => {
    if (layout.persons.length > 0 && needsFit) {
      needsFit = false;
      tick().then(() => treeView?.fit());
    }
  });

  function undo(redo: boolean) {
    const change = redo ? history.redo() : history.undo();
    if (change?.persons) applyPositions(change.persons);
    if (change?.texts) moveTexts(change.texts);
  }

  // --- Freie Texte ----------------------------------------------------------------------
  async function saveText(next: ViewText) {
    texts = texts.map((t) => (t.id === next.id ? next : t));
    const id = viewId;
    if (id === null) return;
    try {
      await viewsApi.updateText(id, next.id, next);
    } catch (e) {
      showError(e);
      selectView(id); // Stand des Backends wiederherstellen
    }
  }
  function moveTexts(moves: Map<number, Point>) {
    for (const [id, p] of moves) {
      const t = texts.find((x) => x.id === id);
      if (t) saveText({ ...t, ...p });
    }
  }
  async function addText() {
    if (!confirmLeave()) return;
    const id = viewId;
    const center = treeView?.viewCenter() ?? { x: 0, y: 0 };
    if (id === null) return;
    try {
      const created = await viewsApi.createText(id, { ...NEW_TEXT, x: snap(center.x), y: snap(center.y) });
      texts = [...texts, created];
      selection = { kind: 'text', id: created.id };
    } catch (e) {
      showError(e);
    }
  }
  async function removeText(textId: number) {
    const id = viewId;
    if (id === null) return;
    try {
      await viewsApi.deleteText(id, textId);
      texts = texts.filter((t) => t.id !== textId);
      selection = null;
    } catch (e) {
      showError(e);
    }
  }
  const selectedText = $derived.by(() => {
    const sel = selection;
    return sel?.kind === 'text' ? texts.find((t) => t.id === sel.id) : undefined;
  });

  function onkeydown(e: KeyboardEvent) {
    // In Eingabefeldern gehören Esc und Strg+Z dem Feld.
    const target = e.target as HTMLElement;
    if (target.closest('input, textarea, select, [contenteditable="true"]')) return;
    if (e.key === 'Escape' && (focus || marked.size > 0)) {
      // Esc hebt Hervorhebung und Markierung auf (wie ein Klick ins Leere)
      focusDismissed = true;
      clearMarks();
      return;
    }
    if (!(e.ctrlKey || e.metaKey) || e.altKey) return;
    const key = e.key.toLowerCase();
    if (key === 'z' && !e.shiftKey) undo(false);
    else if (key === 'y' || (key === 'z' && e.shiftKey)) undo(true);
    else return;
    e.preventDefault();
  }

  async function changeStyle(next: StyleId) {
    const id = viewId;
    if (id === null || next === style) return;
    const cardH = maxCardHeight(tree.persons);
    const factor = rowStep(STYLE_LAYOUT[next], cardH) / rowStep(STYLE_LAYOUT[style], cardH);
    try {
      setView(await viewsApi.updateView(id, { style: next }));
      // Klassisch und Äste wachsen in entgegengesetzte Richtungen: Anordnung spiegeln und
      // die Ebenenabstände an die neue Darstellung anpassen.
      if (positions && positions.size > 0) {
        history.clear(); // alte Schritte passen nicht mehr zur gespiegelten Anordnung
        // Texte gleich mitspiegeln (gleiche Achse wie die Karten), sonst stünden sie daneben.
        const ys = [...positions.values()].map((p) => p.y);
        const top = Math.min(...ys);
        const bottom = Math.max(...ys);
        moveTexts(new Map(texts.map((t) => [t.id, { x: t.x, y: snap(top + (bottom - t.y) * factor) }])));
        applyPositions(flip(positions, factor));
      }
      needsFit = true;
    } catch (e) {
      showError(e);
    }
  }

  async function createView(copyFrom?: View) {
    try {
      const created = await viewsApi.createView(
        copyFrom
          ? { name: L.copyName(copyFrom.name), style: copyFrom.style, copy_from: copyFrom.id }
          : { name: L.newViewName, style },
      );
      views = [...views, created];
      await selectView(created.id);
    } catch (e) {
      showError(e);
    }
  }

  async function renameView(view: View, name: string) {
    try {
      setView(await viewsApi.updateView(view.id, { name }));
    } catch (e) {
      showError(e);
    }
  }

  async function deleteView(view: View) {
    try {
      await viewsApi.deleteView(view.id);
      views = views.filter((v) => v.id !== view.id);
      if (view.id === viewId && views.length > 0) await selectView(views[0].id);
    } catch (e) {
      showError(e);
    }
  }

  // --- Klappen und Suche -----------------------------------------------------------------
  function toggleState(personId: number, direction: Direction) {
    if (!canCollapse[direction].has(personId)) return null;
    return {
      collapsed: isCollapsed(collapse, personId, direction),
      hidden: visibility.hiddenCount.get(toggleKey(personId, direction)) ?? 0,
    };
  }

  let flashPersonId = $state<number | null>(null);
  let flashTimer: ReturnType<typeof setTimeout> | undefined;

  async function focusPerson(personId: number) {
    await tick(); // erst Seitenleiste und Layout aktualisieren – sie ändern die Zeichenfläche
    if (!treeView?.centerOnPerson(personId)) return;
    flashPersonId = null; // zurücksetzen, damit die Animation erneut startet
    tick().then(() => (flashPersonId = personId));
    clearTimeout(flashTimer);
    flashTimer = setTimeout(() => (flashPersonId = null), 1500);
  }

  function onsearchpick(personId: number) {
    const opened = reveal(tree, collapse, personId);
    selectPerson(personId);
    if (opened !== collapse) setCollapse(opened);
    focusPerson(personId);
  }

  // Fokus-Hervorhebung: folgt der ausgewählten Person; ein Klick ins Leere hebt nur die
  // Hervorhebung auf, ein offenes Formular bleibt offen.
  let focusDismissed = $state(false);
  const focus = $derived.by(() => {
    const sel = selection;
    return sel?.kind === 'person' && !focusDismissed ? focusOf(tree, sel.id) : null;
  });
  function selectPerson(id: number) {
    if (!select({ kind: 'person', id })) return;
    focusDismissed = false;
    clearMarks(); // normaler Klick hebt die Gruppenmarkierung auf
  }

  // Lokale Kopie: TypeScript verliert die Eingrenzung von `selection` in Callbacks.
  const selectedPerson = $derived.by(() => {
    const sel = selection;
    return sel?.kind === 'person' ? tree.persons.find((p) => p.id === sel.id) : undefined;
  });
  const selectedFamily = $derived.by(() => {
    const sel = selection;
    return sel?.kind === 'family' ? tree.families.find((f) => f.id === sel.id) : undefined;
  });

  /** Baum neu laden. select: Person auswählen; null = Auswahl aufheben; weglassen = beibehalten. */
  async function reload(select?: number | null) {
    try {
      tree = await api.getTree();
      treeLoaded = true;
      // Gelöschte Personen o. Ä. aus dem Klapp-Zustand entfernen.
      const pruned = prune(collapse, tree);
      if (JSON.stringify(pruned) !== JSON.stringify(collapse)) setCollapse(pruned);
      if (select !== undefined) selection = select === null ? null : { kind: 'person', id: select };
      error = '';
    } catch (e) {
      showError(e);
    } finally {
      loading = false;
    }
  }

  // Mehrere Stammbäume (Plan 10): Liste für das Menü oben links und den Seitentitel.
  let trees = $state<TreeInfo[]>([]);
  async function loadTrees() {
    trees = await listTrees();
  }
  $effect(() => {
    document.title = pageTitle(currentTree(trees)?.name);
  });
  async function switchTree(target: TreeInfo) {
    try {
      await openTree(target.id);
      // Neu laden: nichts vom alten Baum (Verlauf, Auswahl, Ansicht) bleibt im Speicher.
      location.reload();
    } catch (e) {
      showError(e);
    }
  }

  // Testfamilie (Plan 11): nach Rückfrage laden, danach ist sie geöffnet → neu laden.
  async function openTestfamily() {
    if (!confirm(testfamilyQuestion(trees))) return;
    showNotice(L.treeWorking);
    try {
      await loadTestfamily();
      location.reload();
    } catch (e) {
      showError(e);
    }
  }

  onMount(() => {
    reload();
    loadTrees().catch(showError);
    getAppearance()
      .then((loaded) => (appearance = savedAppearance = loaded))
      .catch(showError);
    viewsApi
      .listViews()
      .then((loaded) => {
        views = loaded;
        const remembered = rememberedViewId();
        selectView(loaded.some((v) => v.id === remembered) ? remembered! : loaded[0].id);
      })
      .catch(showError);
  });

  // Karten ziehen (einzeln oder als Gruppe): laufend anzeigen, beim Loslassen speichern.
  const onmove = (changes: Positions) => {
    if (positions) positions = merge(positions, changes);
  };
  const onmoved = (from: Positions, to: Positions) => {
    history.push({ before: { persons: from }, after: { persons: to } });
    persist(to);
  };

  // Für das gemeinsame Verschieben markierte Karten (Strg+Klick, Rahmen mit Umschalt).
  let marked = $state.raw<Set<number>>(new Set());
  const clearMarks = () => {
    if (marked.size > 0) marked = new Set();
  };

  // Kartenfarben dieser Ansicht (Plan 6, Schritt 3b) – Person → Farbe.
  let colors = $state.raw(new Map<number, string>());
  async function setGroupColor(color: string | null) {
    const id = viewId;
    if (id === null) return;
    const ids = [...marked];
    const next = new Map(colors);
    for (const personId of ids) {
      if (color) next.set(personId, color);
      else next.delete(personId);
    }
    colors = next; // sofort anzeigen
    try {
      await viewsApi.setCardColors(id, ids, color);
    } catch (e) {
      showError(e);
      selectView(id); // Stand des Backends wiederherstellen
    }
  }

  /** Markierte Personen löschen (Plan 6, Schritt 3c) – mit Rückfrage, das Backend sichert vorher. */
  async function deleteGroup() {
    const ids = [...marked];
    const names = ids.map((id) => tree.persons.find((p) => p.id === id)).flatMap((p) => (p ? [fullName(p)] : []));
    if (!confirm(L.confirmDeleteGroup(ids.length, nameList(names)))) return;
    try {
      const { deleted, backup } = await api.deletePersons(ids);
      clearMarks();
      await reload(null);
      showNotice(L.groupDeleted(deleted, backup));
    } catch (e) {
      showError(e);
    }
  }

  /** Ergebnis von Ausrichten/Verteilen übernehmen – ein Rückgängig-Schritt wie ein Gruppenzug. */
  function applyGroup(changes: Positions) {
    if (!positions || changes.size === 0) return;
    const from = new Map([...changes.keys()].map((id) => [id, positions!.get(id)!]));
    onmove(changes);
    onmoved(from, changes);
  }
</script>

<svelte:window {onkeydown} />

<div class="app">
  <Sidebar
    persons={tree.persons}
    {trees}
    onopentree={switchTree}
    ontreeaction={(mode) => select({ kind: 'trees', mode })}
    ontestfamily={openTestfamily}
    {views}
    {viewId}
    onselectview={selectView}
    onviews={() => select({ kind: 'views' })}
    onrearrange={() => arrange(true)}
    onaddtext={addText}
    canExpandAll={!isEmpty(collapse)}
    onnewperson={() => select({ kind: 'new' })}
    onappearance={() => select({ kind: 'appearance' })}
    onrestore={() => select({ kind: 'restore' })}
    ongedcom={() => select({ kind: 'gedcom' })}
    onreports={() => select({ kind: 'report', personId: null })}
    onsources={() => select({ kind: 'sources' })}
    onplaces={() => select({ kind: 'places' })}
    onresearch={() => select({ kind: 'research' })}
    onfit={() => treeView?.fit()}
    onexpandall={() => setCollapse(EMPTY_COLLAPSE)}
    {onsearchpick}
    onerror={(message) => (error = message)}
    onnotice={showNotice}
    onexportimage={exportImage}
  />

  <div class="workspace">
  {#if error}
    <div class="banner" role="alert">
      {error}
      <button class="icon" onclick={() => (error = '')} aria-label={L.close}>×</button>
    </div>
  {/if}
  {#if notice}
    <div class="banner notice" role="status">
      {notice}
      <button class="icon" onclick={() => (notice = '')} aria-label={L.close}>×</button>
    </div>
  {/if}

  <main>
    <section class="canvas">
      <TreeView
        bind:this={treeView}
        tree={visibility.tree}
        {layout}
        selectedPersonId={selection?.kind === 'person' ? selection.id : null}
        selectedFamilyId={selection?.kind === 'family' ? selection.id : null}
        {flashPersonId}
        variant={style}
        showResearch={showsResearch(appearance)}
        {toggleState}
        onselectperson={selectPerson}
        onselectfamily={(id) => select({ kind: 'family', id })}
        ontoggle={(id, direction) => setCollapse(toggle(collapse, id, direction))}
        ondragmove={onmove}
        ondragend={onmoved}
        {focus}
        onbackground={() => {
          focusDismissed = true;
          clearMarks();
        }}
        {marked}
        {colors}
        {background}
        onmarktoggle={(id) => (marked = toggleMark(marked, id))}
        {texts}
        selectedTextId={selection?.kind === 'text' ? selection.id : null}
        onselecttext={(id) => select({ kind: 'text', id })}
        ontextmove={(id, x, y) => (texts = texts.map((t) => (t.id === id ? { ...t, x, y } : t)))}
        ontextmoved={(id, from, to) => {
          history.push({ before: { texts: new Map([[id, from]]) }, after: { texts: new Map([[id, to]]) } });
          const t = texts.find((x) => x.id === id);
          if (t) saveText({ ...t, ...to });
        }}
        onmark={(ids, add) => (marked = new Set(add ? [...marked, ...ids] : ids))}
      />
      {#if loading}
        <p class="hint">{L.loading}</p>
      {:else if treeLoaded && tree.persons.length === 0 && selection === null}
        <p class="hint">{L.emptyTree}</p>
      {/if}
    </section>

    {#if marked.size >= 2}
      <aside>
        <GroupPanel
          count={marked.size}
          onalign={(mode) => positions && applyGroup(alignGroup(positions, marked, mode))}
          ondistribute={(axis) => positions && applyGroup(distributeGroup(positions, marked, axis))}
          oncolor={setGroupColor}
          ondelete={deleteGroup}
          onclose={clearMarks}
        />
      </aside>
    {:else if selection?.kind === 'appearance'}
      <aside>
        <AppearancePanel
          {appearance}
          {style}
          onstyle={changeStyle}
          onpreview={(next) => (appearance = next)}
          onsave={storeAppearance}
          background={{ url: currentView?.background_url ?? null, opacity: currentView?.background_opacity ?? 0.4 }}
          area={layout.persons.length > 0
            ? { width: Math.round(layout.width), height: Math.round(layout.height) }
            : null}
          onbackgroundfile={uploadBackground}
          onbackgroundremove={removeBackground}
          {backgroundShown}
          onbackgroundshown={(shown) => (backgroundShown = shown)}
          onopacity={setOpacity}
          onclose={() => select(null)}
        />
      </aside>
    {:else if selectedText}
      <aside>
        <TextPanel
          text={selectedText}
          onchange={saveText}
          ondelete={() => removeText(selectedText.id)}
          onclose={() => select(null)}
        />
      </aside>
    {:else if selection?.kind === 'sources'}
      <aside>
        <SourcesPanel
          onpickperson={onsearchpick}
          onpickfamily={(id) => select({ kind: 'family', id })}
          onclose={() => select(null)}
        />
      </aside>
    {:else if selection?.kind === 'places'}
      <aside>
        <PlacesPanel
          onpickperson={onsearchpick}
          onpickfamily={(id) => select({ kind: 'family', id })}
          onchanged={() => reload()}
          onclose={() => select(null)}
        />
      </aside>
    {:else if selection?.kind === 'research'}
      <aside>
        <ResearchPanel
          onpickperson={onsearchpick}
          onchanged={() => reload()}
          onclose={() => select(null)}
        />
      </aside>
    {:else if selection?.kind === 'gedcom'}
      <aside>
        <GedcomPanel onclose={() => select(null)} onnotice={showNotice} />
      </aside>
    {:else if selection?.kind === 'report'}
      <aside>
        <!-- {#key}: aus einem anderen Personenformular geöffnet → neu mit dieser Person -->
        {#key selection.personId}
          <ReportPanel
            persons={tree.persons}
            personId={selection.personId}
            onclose={() => select(null)}
            onnotice={showNotice}
          />
        {/key}
      </aside>
    {:else if selection?.kind === 'trees'}
      <aside>
        {#key selection.mode}
          <TreePanel
            mode={selection.mode}
            {trees}
            onclose={() => select(null)}
            onchanged={loadTrees}
            onnotice={showNotice}
          />
        {/key}
      </aside>
    {:else if selection?.kind === 'restore'}
      <aside>
        <RestorePanel onclose={() => select(null)} />
      </aside>
    {:else if selection?.kind === 'views'}
      <aside>
        <ViewsPanel
          {views}
          {viewId}
          onselect={(id) => id !== viewId && selectView(id)}
          oncreate={() => createView()}
          oncopy={(view) => createView(view)}
          onrename={renameView}
          ondelete={deleteView}
          onclose={() => select(null)}
        />
      </aside>
    {:else if selection?.kind === 'new'}
      <aside>
        <PersonForm person={null} {tree} onchanged={reload} onclose={() => select(null)} />
      </aside>
    {:else if selectedPerson}
      <!-- {#key} außen: neuer Datensatz → neues Formular und Seitenleiste wieder oben -->
      {#key selectedPerson}
        <aside>
          <PersonForm
            person={selectedPerson}
            {tree}
            onchanged={reload}
            onnotice={showNotice}
            onclose={() => select(null)}
            onreport={(id) => select({ kind: 'report', personId: id })}
            oncitationcount={(fact, n) => {
              // direkt in die Baumdaten statt reload() – das baute das Formular neu auf
              // (key) und verwürfe ungespeicherte Eingaben
              selectedPerson.citation_counts = { ...selectedPerson.citation_counts, [fact]: n };
            }}
            onopentasks={(n) => (selectedPerson.open_tasks = n)}
          />
        </aside>
      {/key}
    {:else if selectedFamily}
      {#key selectedFamily}
        <aside>
          <FamilyForm
            family={selectedFamily}
            {tree}
            onsaved={() => reload()}
            ondeleted={() => reload(null)}
            onclose={() => select(null)}
            oncitationcount={(fact, n) => {
              selectedFamily.citation_counts = { ...selectedFamily.citation_counts, [fact]: n };
            }}
          />
        </aside>
      {/key}
    {/if}
  </main>
  </div>
</div>

<style>
  .app { display: flex; height: 100%; }
  .workspace { flex: 1; display: flex; flex-direction: column; min-width: 0; }
  main { flex: 1; display: flex; min-height: 0; }
  .canvas { flex: 1; position: relative; min-width: 0; }
  aside {
    width: 24rem;
    overflow-y: auto;
    background: var(--panel);
    border-left: 1px solid var(--card-stroke);
  }
  .hint {
    position: absolute;
    top: 1rem;
    left: 50%;
    transform: translateX(-50%);
    color: var(--muted);
  }
  .banner {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.4rem 1rem;
    background: #fbe9e7;
    color: var(--danger);
  }
  .banner.notice { background: #e6f2ee; color: var(--accent); }
</style>
