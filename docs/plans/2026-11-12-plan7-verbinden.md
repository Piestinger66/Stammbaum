# Plan 7: Bestehende Personen verbinden (erledigt 2026-11-12)

> **Für ausführende Agenten:** Schritt für Schritt umsetzen (TDD), nach jedem Schritt Kontrollpunkt
> mit dem Nutzer. **Commits und Pushes nur nach Freigabe** (CLAUDE.md). Neue Funktionen auch in
> `docs/anleitung.md` beschreiben.

**Ziel:** Zwei Personen, die es schon gibt, nachträglich als Partner, Elternteil oder Kind
verbinden. Bisher legen die Schnellaktionen immer eine neue Person an (Lücke aus ROADMAP Phase 1,
gefunden beim Vervollständigen der Anleitung).

**Architektur:** Das Backend kann es schon: Familien nehmen beliebige vorhandene Personen auf und
prüfen harte Fehler (gleiche Person zweimal als Partner, Zyklus, doppeltes Kind). Neu ist nur die
Bedienung. Die Logik liegt als reine Funktionen in `frontend/src/lib/connect.ts`: Sie bekommen den
Baum und die Wahl und liefern **Optionen** für die Rückfrage sowie **genau eine Familienänderung**
(anlegen oder ändern). Ein API-Aufruf je Verbindung → nie halb gespeichert. Oberfläche:
`PersonPicker.svelte` (Suche) und `ConnectPanel.svelte` (Rückfrage) im Personenformular.

**Technik:** Svelte 5, TypeScript, vitest; Backend FastAPI/pytest nur für die Zyklus-Meldung.

---

## Entscheidungen des Nutzers (2026-11-12)

- **Einstieg:** bei den Schnellaktionen. Jede bekommt neben „+ Neue Person“ den Knopf
  „Bestehende wählen …“ mit Suchfeld (gleiche Suche wie Strg+F). Kein Ziehen Karte-auf-Karte,
  vorerst keine Änderung am Familienformular.
- **Partner:** Hat die Person Familien mit freier Partnerstelle, wird **nachgefragt**: „in Familie
  mit ‹Kindern› eintragen“ oder „neue, eigene Verbindung“. Sonst direkt neue Verbindung (Art Ehe).
- **Kind:** Art wählbar mit **Vorschlag**: „leiblich“, außer das Kind hat schon leibliche Eltern →
  „adoptiert“ und Hinweis „hat bereits leibliche Eltern: …“.

## Festlegungen (aus dem Entwurf, vom Nutzer freigegeben)

- **Elternteil:** Hat das Kind eine Elternfamilie mit freier Stelle → diese füllen (wie heute bei
  „Elternteil hinzufügen“). Hat es keine Elternfamilie → nachfragen: „als Kind in Familie
  ‹X & Y› eintragen“ (je Familie des gewählten Elternteils) oder „nur ‹X› als Elternteil“. Sind
  beide Elternstellen besetzt → bekannte Meldung „Beide Elternteile sind bereits eingetragen.“
  (Adoptiveltern verbindet man von der Elternseite aus über „Kind“ mit Art „adoptiert“.)
- **Suche blendet aus:** die Person selbst, bereits genau so Verbundene (Partner / Kinder /
  Eltern) und Personen, die einen Zyklus erzeugen würden (als Kind: eigene Vorfahren; als
  Elternteil: eigene Nachkommen). Das Backend prüft trotzdem weiter.
- **Ungespeicherte Formulareingaben** sperren „Bestehende wählen …“ (wie bei den Fotos), denn das
  Neuladen danach erzeugt das Formular neu.
- **Nach dem Verbinden:** Baum neu laden, das Formular der bearbeiteten Person bleibt offen. Die
  gewählte Person behält ihre Kartenposition (sie ist ja schon platziert).

---

## Schritte

1. [x] Backend: Zyklus-Meldung nennt Namen statt IDs
2. [x] `connect.ts`: Kandidaten für die Suche
3. [x] `connect.ts`: Partner verbinden
4. [x] `connect.ts`: Kind verbinden
5. [x] `connect.ts`: Elternteil verbinden
6. [x] Oberfläche: `PersonPicker`, `ConnectPanel`, Einbau in `PersonForm`, Browser-Prüfung
7. [x] Doku: Anleitung (Grenze entfällt), ROADMAP, Abweichungen hier

---

## Schritt 1: Zyklus-Meldung mit Namen

**Dateien:** `backend/stammbaum/services/families.py` (`_validate`), Test in
`backend/tests/test_api_families.py`.

- Test zuerst: Familie anlegen, in der ein Kind gleichzeitig Vorfahre eines Partners ist →
  422 mit Meldung **„Lena Berger wäre dadurch ihr eigener Vorfahre.“** (Vor- und Nachname,
  leere Teile weglassen; ganz ohne Namen „Unbenannt“ wie im Frontend `L.unnamed`).
- Umsetzung: Person laden, Name zusammensetzen, Code `cycle` bleibt.
- `uv run pytest`, `uv run ruff check stammbaum tests`.

## Schritt 2: Kandidaten

**Dateien:** neu `frontend/src/lib/connect.ts`, `frontend/src/lib/connect.test.ts`
(Testdaten-Muster aus `lib/test/testFamily.ts`).

```ts
export type Relation = 'partner' | 'child' | 'parent';
/** Personen, die für diese Beziehung zur Wahl stehen (Reihenfolge wie im Baum). */
export function candidates(tree: Tree, personId: number, relation: Relation): Person[];
```

Tests:
- Person selbst nie dabei.
- `partner`: bestehende Partner fehlen, alle anderen da.
- `child`: bestehende Kinder (aller Familien der Person) und alle **Vorfahren** fehlen.
- `parent`: bestehende Eltern und alle **Nachkommen** fehlen.

Die Suche selbst übernimmt `searchPersons` (`lib/search.ts`) auf dieser Liste.

## Schritt 3: Partner

```ts
export type FamilyChange =
  | { op: 'create'; input: FamilyInput }
  | { op: 'update'; familyId: number; input: FamilyInput };
export interface ConnectOption { label: string; change: FamilyChange; }
export function partnerOptions(tree: Tree, personId: number, otherId: number): ConnectOption[];
export async function applyChange(api: Api, change: FamilyChange): Promise<void>;
```

Tests:
- Keine Familie mit freier Stelle → genau eine Option: neue Familie
  `{partner1: person, partner2: other, kind: 'marriage'}`.
- Familie mit freier Stelle (Kinder Lena, Paul) → Option „In Familie mit Lena, Paul eintragen“
  (update, freie Stelle gefüllt, Kinder unverändert) **plus** „Neue, eigene Verbindung“.
- Mehrere solche Familien → je eine Option. Familie ohne Kinder: „In bestehende Verbindung
  (ohne Kinder) eintragen“.
- `applyChange` ruft genau `createFamily` bzw. `updateFamily` auf (Fake-Api wie in
  `actions.test.ts`).

## Schritt 4: Kind

```ts
export function suggestedRelation(tree: Tree, childId: number):
  { relation: ChildRelation; birthParents: string | null };
export function childChange(tree: Tree, personId: number, childId: number,
  familyId: number | null, relation: ChildRelation): FamilyChange;
```

Tests:
- Kind ohne Elternfamilie → `birth`, `birthParents: null`.
- Kind mit leiblicher Elternfamilie → `adopted`, `birthParents: "Otto Brandt und Maria Brandt"`
  (Namen wie `familyLabel`; ein Elternteil → nur dieser Name).
- Kind nur adoptiert/Pflege woanders → Vorschlag bleibt `birth`.
- `childChange` mit `familyId` → update, Kind mit gewählter Art angehängt; mit `null` → neue
  Familie, Person allein als Elternteil (wie `addChild`).
- Auswahl der Familie wie heute über „Kind aus Verbindung“ (`familiesAsPartner`).

## Schritt 5: Elternteil

```ts
export function parentOptions(tree: Tree, childId: number, parentId: number): ConnectOption[];
// wirft Error(L.bothParentsSet), wenn keine Stelle frei ist
```

Tests:
- Elternfamilie mit freier Stelle → genau eine Option (update, Stelle gefüllt).
- Beide Stellen besetzt → `bothParentsSet`.
- Keine Elternfamilie, Elternteil ohne eigene Familien → eine Option: neue Familie
  `{partner1: parent, children: [{child, 'birth'}]}`.
- Keine Elternfamilie, Elternteil hat Familie mit Partnerin → Optionen „Als Kind in Familie
  ‹X & Y› eintragen“ (update, Kind angehängt) und „Nur ‹X› als Elternteil“ (create).

## Schritt 6: Oberfläche

**Dateien:** neu `frontend/src/components/PersonPicker.svelte`,
`frontend/src/components/ConnectPanel.svelte`; ändern `PersonForm.svelte`, `lib/labels.de.ts`.

- Schnellaktionen: je Zeile „+ Neue Person“ (bisherige Aktion) und „Bestehende wählen …“.
- Klick → `PersonPicker` darunter (Suchfeld mit Fokus, Pfeiltasten/Enter/Esc wie `SearchBox`,
  Treffer mit Lebensdaten zur Unterscheidung gleichnamiger Personen).
- Nach der Wahl → `ConnectPanel`: Satz, was passiert, Optionen als Radioknöpfe (nur wenn mehr als
  eine), beim Kind Auswahl der Art mit Vorschlag und Hinweis, „Übernehmen“ / „Abbrechen“.
- Fehler aus dem Backend (Zyklus, doppelter Partner) erscheinen wie bisher im Formular.
- Prüfung im Browser mit den Testdaten (Partner-Rückfrage, Kind mit leiblichen Eltern,
  Elternteil mit Familie), `npm run check`, `npm test`.

## Schritt 7: Doku

- `docs/anleitung.md`: Abschnitt Schnellaktionen um „Bestehende wählen …“ ergänzen, Kasten
  „Grenze“ entfernen, Warnzeichen-Abschnitt (Zyklus) prüfen.
- `ROADMAP.md`: Punkt „Bestehende Personen verbinden“ abhaken.
- Abweichungen vom Plan unten festhalten.

---

## Abweichungen

- **Schritt 1:** Meldung geschlechtsneutral statt „ihr eigener Vorfahre“: „Unmöglich: Otto Berger
  wäre damit Vorfahre von sich selbst.“ Wiederverwendet `display_name` aus
  `services/warnings.py`; deren Ersatztext ohne Namen ist jetzt „Unbenannt“ statt „Person 12“
  (auch in Warnungen, einheitlich mit dem Frontend).
- **Schritt 6:** Kein eigenes `PersonPicker`: Das vorhandene `SearchBox` bekam Optionen
  (`shortcut` für Strg+F nur in der Werkzeugleiste, `placeholder`, `autofocus`, `oncancel`, `wide`)
  und eindeutige Listen-IDs über `$props.id()`. Schnellaktionen als Zeilen „Partner/in / Kind /
  Elternteil“ mit „+ Neue Person“ und „Bestehende wählen …“.
- **Schritt 6:** `addChild` nutzt **nicht** `childChange` – das ergäbe einen Kreis-Import
  `actions.ts` ↔ `connect.ts` für etwa sechs doppelte Zeilen. Doppelung bewusst belassen.
- **Schritt 6, Browser-Prüfung** auf einer Kopie der Daten (launch-Eintrag `backend-test` mit
  `--env-file`, gitignored): Partner in freie Stelle (Monika → Familie Peter/Lena), Kind mit
  leiblichen Eltern (Hinweis + „adoptiert“ vorgewählt), Elternteil mit Familie (Johann als Kind
  von Ernst & Helga), beide Elternstellen besetzt (Meldung, „Übernehmen“ gesperrt). Ergänzt:
  „Kind aus Verbindung:“ vor der Familie in der Rückfrage.
