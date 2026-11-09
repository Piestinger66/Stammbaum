# Plan 2: Frontend-MVP – Umsetzungsplan

> **Für ausführende Agenten:** Mit `executing-plans` umsetzen. Schritte sind Checkboxen (`- [ ]`).
> **Commits und Pushes nur nach Freigabe durch den Nutzer** (CLAUDE.md). Software-Installationen
> (Task 1) vorher ankündigen.

**Ziel:** Die Stammbaum-App im Browser bedienbar machen: Baum als SVG mit Zoom/Pan, Personen und
Familien anlegen/bearbeiten/löschen, Schnellaktionen (Partner/Kind/Elternteil), GEDCOM-Export
und Sicherung per Button. Ausgeliefert vom FastAPI-Server unter `http://127.0.0.1:8000`.

**Architektur:** Svelte 5 + TypeScript, gebaut mit Vite. Das Frontend spricht **nur über
`lib/api/`** mit dem Backend (Spielregel aus design.md). Die Zeichenfläche (`TreeView`) erhält ein
fertiges `Layout` (Positionen) und weiß nicht, wie es berechnet wurde – dadurch ist der
Layout-Algorithmus austauschbar (Spike in Task 11, später weitere Darstellungsarten in Phase 2).
Alle Oberflächentexte stehen in `lib/labels.de.ts`.

**Tech-Stack:** Node LTS + npm (über nvm-windows), Vite, Svelte 5 (Runes), TypeScript, Vitest;
für den Spike zusätzlich `elkjs`.

**Voraussetzung:** Plan 1 ist umgesetzt (Backend unter `backend/`, Testfamilie unter `seed/`).

**Konventionen:** Bezeichner englisch, Kommentare und UI-Texte deutsch. Befehle – sofern nicht
anders angegeben – im Verzeichnis `frontend/`. Logik, die sich ohne Browser testen lässt, liegt in
`.ts`-Dateien mit Vitest-Tests; `.svelte`-Komponenten bleiben dünn und werden im Browser geprüft.

---

## Dateistruktur (Ergebnis dieses Plans)

```
frontend/
├── package.json, vite.config.ts, index.html, tsconfig*.json, svelte.config.js
└── src/
    ├── main.ts, app.css, App.svelte
    ├── lib/
    │   ├── types.ts              # TypeScript-Abbild der API-Schemas
    │   ├── labels.de.ts          # ALLE Oberflächentexte (deutsch)
    │   ├── format.ts             # Datum/Name formatieren, Datumseingabe parsen
    │   ├── actions.ts            # Schnellaktionen (Partner/Kind/Elternteil), Hilfsfunktionen
    │   ├── api/client.ts         # einziger HTTP-Zugang zur API
    │   ├── api/files.ts          # Datei-Abstraktion (Download; später native Dialoge)
    │   ├── tree/layout.ts        # Layout-Schnittstelle + eigenes Generationen-Layout
    │   ├── tree/edges.ts         # Verbindungslinien aus dem Layout
    │   ├── tree/panzoom.ts       # Zoom/Pan-Mathematik
    │   ├── tree/elkLayout.ts     # Spike: alternatives Layout mit ELK.js
    │   └── test/testFamily.ts    # Testfamilie aus seed/ als Tree (nur Tests)
    └── components/
        ├── Toolbar.svelte, TreeView.svelte, PersonCard.svelte
        ├── PersonForm.svelte, FamilyForm.svelte, DateInput.svelte
backend/stammbaum/config.py, main.py  # liefert frontend/dist aus
```

---

## Chunk 1: Grundlage

### Task 1: Node/npm reparieren, Frontend anlegen

**Befund:** Node 22.22.3 ist über **nvm-windows** installiert (`C:\nvm4w\nodejs`), aber der Ordner
`node_modules` ist leer – npm fehlt.

**Files:**
- Create: `frontend/` (per Vorlage), `frontend/src/lib/.gitkeep` entfällt
- Modify: `frontend/vite.config.ts` (ersetzen), `frontend/src/app.css` (ersetzen)
- Delete: `frontend/src/lib/Counter.svelte`, `frontend/src/assets/`, `frontend/public/vite.svg` (Vorlagenreste)

- [ ] **Step 1: Node LTS mit npm installieren (Rückfrage beim Nutzer – Software-Installation)**

Run (PowerShell): `nvm install lts` und anschließend `nvm use lts`
Prüfen in neuem Terminal: `node --version` und `npm --version` → beide geben eine Version aus.
Falls `nvm use` Adminrechte verlangt: Nutzer führt den Befehl selbst aus.

- [ ] **Step 2: Projekt aus Vorlage erzeugen** (im Projektwurzelverzeichnis)

Run: `npm create vite@latest frontend -- --template svelte-ts`
Fragt die Vorlage, ob sofort installiert/gestartet werden soll: **nein**.
Danach: `cd frontend` und `npm install` und `npm install -D vitest`

- [ ] **Step 3: Vorlagenreste löschen**

`src/lib/Counter.svelte`, `src/assets/` und `public/vite.svg` löschen; in `index.html` den
`<link rel="icon" …vite.svg>` entfernen und `<title>` auf `Stammbaum` setzen,
`<html lang="de">` setzen.

- [ ] **Step 4: `frontend/vite.config.ts` ersetzen**

```ts
import { svelte } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  plugins: [svelte()],
  server: {
    port: 5173,
    // Im Entwicklungsmodus leitet Vite /api an das Backend weiter.
    // changeOrigin setzt den Host-Header auf 127.0.0.1:8000 (Backend prüft den Host).
    proxy: { '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true } },
  },
  test: {
    environment: 'node',
    include: ['src/**/*.test.ts'],
  },
});
```

- [ ] **Step 5: Test-Skript in `frontend/package.json` ergänzen**

Im Abschnitt `"scripts"` ergänzen: `"test": "vitest run"`

- [ ] **Step 6: `frontend/src/app.css` ersetzen** (Farben als CSS-Variablen – Grundlage für
editierbare Farben in Phase 2)

```css
:root {
  --bg: #f6f4ef;
  --panel: #ffffff;
  --text: #2b2b2b;
  --muted: #6b6b6b;
  --accent: #2f6f5e;
  --danger: #b3261e;
  --warning: #9a6700;
  --card-fill: #ffffff;
  --card-male: #e8eef6;
  --card-female: #f6e9ee;
  --card-stroke: #9a8f7a;
  --edge: #8a8170;
  --selected: #2f6f5e;
  font-family: system-ui, 'Segoe UI', sans-serif;
  color: var(--text);
  background: var(--bg);
}

* { box-sizing: border-box; }
html, body, #app { height: 100%; margin: 0; }

button {
  font: inherit;
  padding: 0.35rem 0.8rem;
  border: 1px solid var(--card-stroke);
  border-radius: 6px;
  background: var(--panel);
  cursor: pointer;
}
button:disabled { opacity: 0.5; cursor: default; }
button.danger { color: var(--danger); border-color: var(--danger); }
button.icon { border: none; background: none; font-size: 1.3rem; padding: 0 0.4rem; }

input, select, textarea { font: inherit; padding: 0.3rem 0.4rem; width: 100%; }

.error { color: var(--danger); }
.muted { color: var(--muted); }
```

- [ ] **Step 7: Prüfen**

Run: `npm run build` → Ausgabe endet ohne Fehler, Ordner `frontend/dist/` existiert.
Run: `npm test` → „No test files found“ ist hier in Ordnung (Exit-Code ≠ 0 akzeptiert).

- [ ] **Step 8: Commit (nach Freigabe)**

```bash
git add frontend
git commit -m "chore: Frontend-Grundgerüst mit Vite, Svelte und Vitest"
```

---

### Task 2: Typen, Texte, Formatierung

**Files:**
- Create: `frontend/src/lib/types.ts`, `frontend/src/lib/labels.de.ts`, `frontend/src/lib/format.ts`
- Test: `frontend/src/lib/format.test.ts`

- [ ] **Step 1: `frontend/src/lib/types.ts`** (Abbild von `backend/stammbaum/schemas.py`)

```ts
// TypeScript-Abbild der API-Schemas (backend/stammbaum/schemas.py).

export type Qualifier = 'exact' | 'about' | 'before' | 'after' | 'between';
export type Sex = 'M' | 'F' | 'X' | 'U';
export type FamilyKind = 'marriage' | 'partnership' | 'unknown';
export type ChildRelation = 'birth' | 'adopted' | 'foster';

export interface PartialDate {
  year: number;
  month?: number | null;
  day?: number | null;
}

export interface FuzzyDate {
  qualifier: Qualifier;
  date1: PartialDate;
  date2?: PartialDate | null;
}

export interface Warning {
  code: string;
  message: string;
}

export interface PersonInput {
  given_names: string;
  surname: string;
  birth_name: string | null;
  title: string | null;
  sex: Sex;
  birth_date: FuzzyDate | null;
  birth_place: string | null;
  death_date: FuzzyDate | null;
  death_place: string | null;
  occupation: string | null;
  notes: string | null;
}

export interface Person extends PersonInput {
  id: number;
  warnings: Warning[];
}

export interface ChildLink {
  child_id: number;
  relation: ChildRelation;
}

export interface FamilyInput {
  partner1_id: number | null;
  partner2_id: number | null;
  kind: FamilyKind;
  marriage_date: FuzzyDate | null;
  marriage_place: string | null;
  end_date: FuzzyDate | null;
  children: ChildLink[];
}

export interface Family extends FamilyInput {
  id: number;
  warnings: Warning[];
}

export interface Tree {
  persons: Person[];
  families: Family[];
}
```

- [ ] **Step 2: `frontend/src/lib/labels.de.ts`**

```ts
// Alle Oberflächentexte an einer Stelle (Entscheidung in docs/design.md, Abschnitt "Sprache").
import type { ChildRelation, FamilyKind, Qualifier, Sex } from './types';

export const SEX_LABELS: Record<Sex, string> = {
  M: 'männlich',
  F: 'weiblich',
  X: 'divers',
  U: 'unbekannt',
};

export const KIND_LABELS: Record<FamilyKind, string> = {
  marriage: 'Ehe',
  partnership: 'Partnerschaft',
  unknown: 'unbekannt',
};

export const RELATION_LABELS: Record<ChildRelation, string> = {
  birth: 'leiblich',
  adopted: 'adoptiert',
  foster: 'Pflegekind',
};

export const QUALIFIER_LABELS: Record<Qualifier, string> = {
  exact: 'genau',
  about: 'um',
  before: 'vor',
  after: 'nach',
  between: 'zwischen',
};

export const L = {
  appTitle: 'Stammbaum',
  loading: 'Lade Stammbaum …',
  emptyTree: 'Noch keine Personen erfasst. Lege mit „Neue Person“ die erste an.',
  newPerson: 'Neue Person',
  fitView: 'Ansicht einpassen',
  exportGedcom: 'GEDCOM exportieren',
  backup: 'Sicherung erstellen',
  close: 'Schließen',
  save: 'Speichern',
  delete: 'Löschen',
  confirmDeletePerson: (name: string) => `${name} wirklich löschen?`,
  givenNames: 'Vorname(n)',
  surname: 'Nachname',
  birthName: 'Geburtsname',
  title: 'Titel',
  sex: 'Geschlecht',
  birth: 'Geburt',
  birthPlace: 'Geburtsort',
  death: 'Tod',
  deathPlace: 'Sterbeort',
  occupation: 'Beruf',
  notes: 'Anmerkungen',
  quickActions: 'Schnellaktionen',
  addPartner: 'Partner/in hinzufügen',
  addChild: 'Kind hinzufügen',
  addParent: 'Elternteil hinzufügen',
  childOf: 'Kind aus Verbindung',
  quickActionHint: 'Schnellaktionen nutzen den gespeicherten Stand.',
  family: 'Familie',
  kind: 'Art der Verbindung',
  marriage: 'Heirat',
  marriagePlace: 'Heiratsort',
  end: 'Ende (z. B. Scheidung, Trennung)',
  children: 'Kinder',
  noChildren: 'Keine Kinder eingetragen.',
  removeChild: 'Kind aus dieser Familie entfernen',
  deleteFamily: 'Familie löschen',
  confirmDeleteFamily: 'Familie löschen? Die Personen bleiben erhalten.',
  unknownPerson: 'unbekannt',
  unnamed: 'Unbenannt',
  withPartner: (name: string) => `mit ${name}`,
  withoutPartner: 'ohne Partner/in',
  datePlaceholder: 'TT.MM.JJJJ, MM.JJJJ oder JJJJ',
  and: 'und',
  secondDateMissing: 'Bitte das zweite Datum angeben.',
  invalidDate: (text: string) => `„${text}“ ist kein gültiges Datum.`,
  bothParentsSet: 'Beide Elternteile sind bereits eingetragen.',
  serverError: (status: number) => `Der Server meldet einen Fehler (${status}).`,
  invalidInput: 'Ungültige Eingabe.',
  treeLabel: 'Stammbaum',
  familyLabel: 'Familie bearbeiten',
} as const;
```

- [ ] **Step 3: Failing Tests** – `frontend/src/lib/format.test.ts`

```ts
import { describe, expect, it } from 'vitest';
import {
  birthNameSuffix,
  formatFuzzyDate,
  formatPartialDate,
  fullName,
  lifeSpan,
  parsePartialDate,
  truncate,
} from './format';

describe('formatPartialDate', () => {
  it('formatiert vollständige und unvollständige Daten', () => {
    expect(formatPartialDate({ year: 1890, month: 3, day: 2 })).toBe('02.03.1890');
    expect(formatPartialDate({ year: 1890, month: 3 })).toBe('03.1890');
    expect(formatPartialDate({ year: 1890 })).toBe('1890');
  });
});

describe('formatFuzzyDate', () => {
  it('setzt den Qualifier davor', () => {
    expect(formatFuzzyDate({ qualifier: 'about', date1: { year: 1890 } })).toBe('um 1890');
    expect(formatFuzzyDate({ qualifier: 'before', date1: { year: 1920 } })).toBe('vor 1920');
    expect(formatFuzzyDate({ qualifier: 'after', date1: { year: 1924 } })).toBe('nach 1924');
    expect(formatFuzzyDate({ qualifier: 'exact', date1: { year: 1919, month: 5, day: 2 } })).toBe(
      '02.05.1919',
    );
  });

  it('formatiert Zeitspannen', () => {
    expect(
      formatFuzzyDate({ qualifier: 'between', date1: { year: 1918 }, date2: { year: 1921 } }),
    ).toBe('zwischen 1918 und 1921');
  });

  it('liefert für fehlende Daten einen leeren Text', () => {
    expect(formatFuzzyDate(null)).toBe('');
  });
});

describe('Namen und Lebensdaten', () => {
  const person = {
    title: 'Dr.',
    given_names: 'Ernst',
    surname: 'Lindner',
    birth_name: null,
    birth_date: { qualifier: 'exact' as const, date1: { year: 1924 } },
    death_date: { qualifier: 'about' as const, date1: { year: 1999 } },
  };

  it('setzt den vollen Namen zusammen', () => {
    expect(fullName(person)).toBe('Dr. Ernst Lindner');
    expect(fullName({ title: null, given_names: '', surname: '' })).toBe('Unbenannt');
  });

  it('formatiert die Lebensdaten', () => {
    expect(lifeSpan(person)).toBe('* 1924  † um 1999');
    expect(lifeSpan({ birth_date: null, death_date: null })).toBe('');
  });

  it('zeigt den Geburtsnamen', () => {
    expect(birthNameSuffix({ birth_name: 'Huber' })).toBe('geb. Huber');
    expect(birthNameSuffix({ birth_name: null })).toBe('');
  });
});

describe('parsePartialDate', () => {
  it('erkennt die drei Schreibweisen', () => {
    expect(parsePartialDate('2.5.1919')).toEqual({ year: 1919, month: 5, day: 2 });
    expect(parsePartialDate('05.1919')).toEqual({ year: 1919, month: 5, day: null });
    expect(parsePartialDate(' 1919 ')).toEqual({ year: 1919, month: null, day: null });
  });

  it('liefert null für leere Eingaben', () => {
    expect(parsePartialDate('   ')).toBeNull();
  });

  it('lehnt Unsinn ab', () => {
    expect(() => parsePartialDate('gestern')).toThrow('kein gültiges Datum');
    expect(() => parsePartialDate('13.1919')).toThrow('kein gültiges Datum');
  });
});

describe('truncate', () => {
  it('kürzt mit Auslassungszeichen', () => {
    expect(truncate('Berger', 10)).toBe('Berger');
    expect(truncate('Grafikdesignerin', 8)).toBe('Grafikd…');
  });
});
```

- [ ] **Step 4: Tests laufen lassen** – Run: `npm test` → Expected: FAIL (Modul `./format` fehlt)

- [ ] **Step 5: `frontend/src/lib/format.ts`**

```ts
// Anzeige von Datum und Namen sowie Auswertung der Datumseingabe.
import { L } from './labels.de';
import type { FuzzyDate, PartialDate, Person } from './types';

const pad = (n: number) => String(n).padStart(2, '0');

export function formatPartialDate(date: PartialDate): string {
  if (date.day && date.month) return `${pad(date.day)}.${pad(date.month)}.${date.year}`;
  if (date.month) return `${pad(date.month)}.${date.year}`;
  return String(date.year);
}

export function formatFuzzyDate(date: FuzzyDate | null | undefined): string {
  if (!date) return '';
  const first = formatPartialDate(date.date1);
  switch (date.qualifier) {
    case 'about':
      return `um ${first}`;
    case 'before':
      return `vor ${first}`;
    case 'after':
      return `nach ${first}`;
    case 'between':
      return `zwischen ${first} und ${date.date2 ? formatPartialDate(date.date2) : '?'}`;
    default:
      return first;
  }
}

export function fullName(p: Pick<Person, 'title' | 'given_names' | 'surname'>): string {
  return [p.title, p.given_names, p.surname].filter(Boolean).join(' ') || L.unnamed;
}

export function birthNameSuffix(p: Pick<Person, 'birth_name'>): string {
  return p.birth_name ? `geb. ${p.birth_name}` : '';
}

export function lifeSpan(p: Pick<Person, 'birth_date' | 'death_date'>): string {
  const parts: string[] = [];
  if (p.birth_date) parts.push(`* ${formatFuzzyDate(p.birth_date)}`);
  if (p.death_date) parts.push(`† ${formatFuzzyDate(p.death_date)}`);
  return parts.join('  ');
}

/**
 * Wertet eine Datumseingabe aus: "TT.MM.JJJJ", "MM.JJJJ" oder "JJJJ".
 * Leere Eingabe → null. Ob es einen Tag wirklich gibt (29.02.), prüft das Backend.
 */
export function parsePartialDate(text: string): PartialDate | null {
  const value = text.trim();
  if (value === '') return null;
  const full = /^(\d{1,2})\.(\d{1,2})\.(\d{1,4})$/.exec(value);
  const monthYear = /^(\d{1,2})\.(\d{1,4})$/.exec(value);
  const yearOnly = /^(\d{1,4})$/.exec(value);
  let result: PartialDate | null = null;
  if (full) result = { year: +full[3], month: +full[2], day: +full[1] };
  else if (monthYear) result = { year: +monthYear[2], month: +monthYear[1], day: null };
  else if (yearOnly) result = { year: +yearOnly[1], month: null, day: null };
  const valid =
    result !== null &&
    result.year >= 1 &&
    (result.month == null || (result.month >= 1 && result.month <= 12)) &&
    (result.day == null || (result.day >= 1 && result.day <= 31));
  if (!valid) throw new Error(L.invalidDate(value));
  return result;
}

export function truncate(text: string, max: number): string {
  return text.length <= max ? text : `${text.slice(0, max - 1)}…`;
}
```

- [ ] **Step 6: Tests laufen lassen** – Run: `npm test` → Expected: alle PASS

- [ ] **Step 7: Commit (nach Freigabe)**

```bash
git add frontend/src/lib
git commit -m "feat(frontend): Typen, deutsche Texte und Datumsformatierung"
```

---

### Task 3: API-Client und Datei-Abstraktion

**Files:**
- Create: `frontend/src/lib/api/client.ts`, `frontend/src/lib/api/files.ts`
- Test: `frontend/src/lib/api/client.test.ts`, `frontend/src/lib/api/files.test.ts`

- [ ] **Step 1: Failing Tests** – `frontend/src/lib/api/client.test.ts`

```ts
import { describe, expect, it } from 'vitest';
import { errorFromResponse } from './client';

describe('errorFromResponse', () => {
  it('übernimmt fachliche Fehler des Backends', () => {
    const error = errorFromResponse(422, {
      detail: { code: 'cycle', message: 'Person 3 wäre dadurch ihr eigener Vorfahre.' },
    });
    expect(error.code).toBe('cycle');
    expect(error.message).toBe('Person 3 wäre dadurch ihr eigener Vorfahre.');
  });

  it('fasst Validierungsfehler zusammen und entfernt den englischen Vorspann', () => {
    const error = errorFromResponse(422, {
      detail: [{ msg: 'Value error, Den 29.2.1927 gibt es nicht.' }],
    });
    expect(error.code).toBe('validation');
    expect(error.message).toBe('Den 29.2.1927 gibt es nicht.');
  });

  it('liefert eine allgemeine Meldung bei unbekanntem Inhalt', () => {
    expect(errorFromResponse(500, null).message).toBe('Der Server meldet einen Fehler (500).');
  });
});
```

`frontend/src/lib/api/files.test.ts`:

```ts
import { describe, expect, it } from 'vitest';
import { filenameFromHeader } from './files';

describe('filenameFromHeader', () => {
  it('liest den Dateinamen aus Content-Disposition', () => {
    expect(filenameFromHeader('attachment; filename="stammbaum.ged"')).toBe('stammbaum.ged');
    expect(filenameFromHeader('attachment; filename=stammbaum-20261109.db')).toBe(
      'stammbaum-20261109.db',
    );
  });

  it('liefert null ohne Dateinamen', () => {
    expect(filenameFromHeader(null)).toBeNull();
    expect(filenameFromHeader('inline')).toBeNull();
  });
});
```

- [ ] **Step 2: Tests laufen lassen** – Expected: FAIL (Module fehlen)

- [ ] **Step 3: `frontend/src/lib/api/client.ts`**

```ts
// Einziger Zugang des Frontends zur HTTP-API (Spielregel aus docs/design.md).
import { L } from '../labels.de';
import type { Family, FamilyInput, Person, PersonInput, Tree } from '../types';

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string | null,
    message: string,
  ) {
    super(message);
  }
}

/** Übersetzt eine Fehlerantwort des Backends in eine verständliche Meldung. */
export function errorFromResponse(status: number, body: unknown): ApiError {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (detail && typeof detail === 'object' && !Array.isArray(detail) && 'message' in detail) {
    const { code, message } = detail as { code?: string; message: string };
    return new ApiError(status, code ?? null, message);
  }
  if (Array.isArray(detail)) {
    // Pydantic-Validierungsfehler: eigene Meldungen tragen den Vorspann "Value error, ".
    const message = detail
      .map((item) => String((item as { msg?: string })?.msg ?? '').replace(/^Value error, /, ''))
      .filter(Boolean)
      .join(' ');
    return new ApiError(status, 'validation', message || L.invalidInput);
  }
  return new ApiError(status, null, L.serverError(status));
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    throw errorFromResponse(response.status, payload);
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}

export interface Api {
  getTree(): Promise<Tree>;
  createPerson(input: PersonInput): Promise<Person>;
  updatePerson(id: number, input: PersonInput): Promise<Person>;
  deletePerson(id: number): Promise<void>;
  createFamily(input: FamilyInput): Promise<Family>;
  updateFamily(id: number, input: FamilyInput): Promise<Family>;
  deleteFamily(id: number): Promise<void>;
}

export const api: Api = {
  getTree: () => request('GET', '/tree'),
  createPerson: (input) => request('POST', '/persons', input),
  updatePerson: (id, input) => request('PUT', `/persons/${id}`, input),
  deletePerson: (id) => request('DELETE', `/persons/${id}`),
  createFamily: (input) => request('POST', '/families', input),
  updateFamily: (id, input) => request('PUT', `/families/${id}`, input),
  deleteFamily: (id) => request('DELETE', `/families/${id}`),
};
```

- [ ] **Step 4: `frontend/src/lib/api/files.ts`**

```ts
// Datei-Abstraktion (Spielregel aus docs/design.md): Im Browser ein normaler Download.
// Im späteren pywebview-Fenster wird nur diese Datei auf native Dialoge umgestellt.
import { errorFromResponse } from './client';

export function filenameFromHeader(header: string | null): string | null {
  const match = header ? /filename="?([^";]+)"?/i.exec(header) : null;
  return match ? match[1] : null;
}

async function download(path: string, method: 'GET' | 'POST', fallbackName: string) {
  const response = await fetch(`/api${path}`, { method });
  if (!response.ok) {
    throw errorFromResponse(response.status, await response.json().catch(() => null));
  }
  const name = filenameFromHeader(response.headers.get('Content-Disposition')) ?? fallbackName;
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  link.click();
  URL.revokeObjectURL(url);
}

export const exportGedcom = () => download('/export/gedcom', 'GET', 'stammbaum.ged');
export const createBackup = () => download('/backup', 'POST', 'stammbaum-sicherung.db');
```

- [ ] **Step 5: Tests laufen lassen** – Expected: alle PASS

- [ ] **Step 6: Commit (nach Freigabe)**

```bash
git add frontend/src/lib/api
git commit -m "feat(frontend): API-Client und Datei-Abstraktion"
```

---

## Chunk 2: Baum-Logik (ohne Browser testbar)

### Task 4: Testfamilie als Tree für Tests

**Files:**
- Create: `frontend/src/lib/test/testFamily.ts`

- [ ] **Step 1: `frontend/src/lib/test/testFamily.ts`**

```ts
// Lädt seed/testfamilie.json als Tree – wie es GET /api/tree liefern würde.
// IDs entsprechen der Reihenfolge in der Datei: p01 → 1, p02 → 2, …
import rawSeed from '../../../../seed/testfamilie.json';
import type { Family, FuzzyDate, Person, Tree } from '../types';

type SeedDate = { qualifier?: FuzzyDate['qualifier']; date1: FuzzyDate['date1']; date2?: FuzzyDate['date1'] };
type SeedPerson = Partial<Omit<Person, 'id' | 'warnings' | 'birth_date' | 'death_date'>> & {
  key: string;
  birth_date?: SeedDate;
  death_date?: SeedDate;
};
type SeedFamily = {
  partner1?: string;
  partner2?: string;
  kind?: Family['kind'];
  marriage_date?: SeedDate;
  marriage_place?: string;
  end_date?: SeedDate;
  children?: { person: string; relation?: Family['children'][number]['relation'] }[];
};

const seed = rawSeed as unknown as { persons: SeedPerson[]; families: SeedFamily[] };

const toDate = (d?: SeedDate): FuzzyDate | null =>
  d ? { qualifier: d.qualifier ?? 'exact', date1: d.date1, date2: d.date2 ?? null } : null;

export function personId(key: string): number {
  return seed.persons.findIndex((p) => p.key === key) + 1;
}

export function loadTestFamily(): Tree {
  const persons: Person[] = seed.persons.map(({ key, birth_date, death_date, ...rest }) => ({
    given_names: '',
    surname: '',
    birth_name: null,
    title: null,
    sex: 'U',
    birth_place: null,
    death_place: null,
    occupation: null,
    notes: null,
    ...rest,
    birth_date: toDate(birth_date),
    death_date: toDate(death_date),
    id: personId(key),
    warnings: [],
  }));
  const families: Family[] = seed.families.map((f, index) => ({
    id: index + 1,
    partner1_id: f.partner1 ? personId(f.partner1) : null,
    partner2_id: f.partner2 ? personId(f.partner2) : null,
    kind: f.kind ?? 'unknown',
    marriage_date: toDate(f.marriage_date),
    marriage_place: f.marriage_place ?? null,
    end_date: toDate(f.end_date),
    children: (f.children ?? []).map((c) => ({
      child_id: personId(c.person),
      relation: c.relation ?? 'birth',
    })),
    warnings: [],
  }));
  return { persons, families };
}
```

(Kein eigener Test – wird von Task 5 und 6 mitgetestet. Falls `svelte-check` den JSON-Import
bemängelt: in `tsconfig.app.json` unter `compilerOptions` `"resolveJsonModule": true` ergänzen.)

---

### Task 5: Layout-Schnittstelle und Generationen-Layout

**Idee des Algorithmus:**
1. **Generationen:** Partner stehen in derselben Generation (Maximum), Kinder eine darunter.
   Wiederholen, bis sich nichts mehr ändert (konvergiert, weil das Backend Zyklen verhindert).
2. **Reihenfolge je Generation:** Jede Person bekommt als Anker die x-Mitte ihrer Elternfamilie
   (Eingeheiratete: den Anker ihres Partners); sortiert nach Anker, dann Geburtsdatum.
3. **Partner-Cluster:** Wer mit wem verheiratet ist, steht zusammen. Bei mehreren Ehen steht die
   Person in der Mitte (2. Partner links, 1. rechts) – so grenzen beide Ehen an sie an.
4. **Knotenpunkt je Familie:** unter der Mitte der Partner; von dort laufen die Linien zu den Kindern.

**Files:**
- Create: `frontend/src/lib/tree/layout.ts`
- Test: `frontend/src/lib/tree/layout.test.ts`

- [ ] **Step 1: Failing Tests** – `frontend/src/lib/tree/layout.test.ts`

```ts
import { describe, expect, it } from 'vitest';
import { loadTestFamily, personId } from '../test/testFamily';
import { CARD_H, CARD_W, EMPTY_LAYOUT, H_GAP, assignGenerations, computeLayout } from './layout';

const tree = loadTestFamily();
const layout = computeLayout(tree);
const node = (key: string) => layout.persons.find((n) => n.id === personId(key))!;

describe('assignGenerations', () => {
  it('ordnet Blutsverwandte und Eingeheiratete richtig ein', () => {
    const gen = assignGenerations(tree);
    expect(gen.get(personId('p01'))).toBe(0); // Johann
    expect(gen.get(personId('p05'))).toBe(1); // Karl
    expect(gen.get(personId('p08'))).toBe(1); // Rosa, eingeheiratet ohne Eltern
    expect(gen.get(personId('p13'))).toBe(2); // Sabine, eingeheiratet
    expect(gen.get(personId('p18'))).toBe(3); // Julia
    expect(gen.get(personId('p20'))).toBe(3); // Lena
  });
});

describe('computeLayout', () => {
  it('platziert jede Person genau einmal', () => {
    const ids = layout.persons.map((n) => n.id).sort((a, b) => a - b);
    expect(ids).toEqual(tree.persons.map((p) => p.id).sort((a, b) => a - b));
  });

  it('lässt Karten nicht überlappen', () => {
    const rows = new Map<number, number[]>();
    for (const n of layout.persons) rows.set(n.y, [...(rows.get(n.y) ?? []), n.x]);
    for (const xs of rows.values()) {
      xs.sort((a, b) => a - b);
      for (let i = 1; i < xs.length; i++) expect(xs[i] - xs[i - 1]).toBeGreaterThanOrEqual(CARD_W + H_GAP);
    }
  });

  it('setzt beide Ehefrauen direkt neben Karl', () => {
    const karl = node('p05');
    expect(Math.abs(node('p07').x - karl.x)).toBe(CARD_W + H_GAP); // Hedwig
    expect(Math.abs(node('p08').x - karl.x)).toBe(CARD_W + H_GAP); // Rosa
  });

  it('setzt Kinder unter ihre Eltern', () => {
    for (const family of tree.families) {
      for (const partnerId of [family.partner1_id, family.partner2_id]) {
        if (partnerId === null) continue;
        const parent = layout.persons.find((n) => n.id === partnerId)!;
        for (const link of family.children) {
          const child = layout.persons.find((n) => n.id === link.child_id)!;
          expect(child.y).toBeGreaterThan(parent.y);
        }
      }
    }
  });

  it('erzeugt einen Knotenpunkt je Familie unterhalb der Partner', () => {
    expect(layout.families).toHaveLength(tree.families.length);
    const junction = layout.families.find((f) => f.id === 1)!; // Johann & Maria
    expect(junction.x).toBe((node('p01').x + node('p02').x) / 2 + CARD_W / 2);
    expect(junction.y).toBeGreaterThan(node('p01').y + CARD_H);
  });

  it('meldet eine Größe, die alle Karten umfasst', () => {
    for (const n of layout.persons) {
      expect(n.x + CARD_W).toBeLessThanOrEqual(layout.width);
      expect(n.y + CARD_H).toBeLessThanOrEqual(layout.height);
    }
  });

  it('ist für einen leeren Baum leer', () => {
    expect(computeLayout({ persons: [], families: [] })).toEqual(EMPTY_LAYOUT);
  });

  it('ist deterministisch', () => {
    expect(computeLayout(tree)).toEqual(layout);
  });
});
```

- [ ] **Step 2: Tests laufen lassen** – Expected: FAIL (Modul `./layout` fehlt)

- [ ] **Step 3: `frontend/src/lib/tree/layout.ts`**

```ts
// Layout-Schnittstelle und eigenes Generationen-Layout.
// Die Zeichenfläche kennt nur `Layout` – der Algorithmus ist austauschbar.
import type { Family, Person, Tree } from '../types';

export const CARD_W = 180;
export const CARD_H = 80;
export const H_GAP = 30;
export const V_GAP = 90;
export const MARGIN = 20;

/** Position einer Personenkarte (linke obere Ecke). */
export interface PersonNode {
  id: number;
  x: number;
  y: number;
  generation: number;
}

/** Knotenpunkt einer Familie – von hier laufen die Linien zu den Kindern. */
export interface FamilyNode {
  id: number;
  x: number;
  y: number;
}

export interface Layout {
  persons: PersonNode[];
  families: FamilyNode[];
  width: number;
  height: number;
}

export type LayoutEngine = (tree: Tree) => Layout | Promise<Layout>;

export const EMPTY_LAYOUT: Layout = { persons: [], families: [], width: 0, height: 0 };

const partnersOf = (f: Family): number[] =>
  [f.partner1_id, f.partner2_id].filter((id): id is number => id !== null);

const birthKey = (p: Person): number => {
  const d = p.birth_date?.date1;
  return d ? d.year * 10_000 + (d.month ?? 0) * 100 + (d.day ?? 0) : Number.MAX_SAFE_INTEGER;
};

const mean = (values: number[]) => values.reduce((sum, v) => sum + v, 0) / values.length;

/** Generation je Person: Partner gleichauf (Maximum), Kinder eine Ebene tiefer. */
export function assignGenerations(tree: Tree): Map<number, number> {
  const gen = new Map(tree.persons.map((p) => [p.id, 0]));
  // Obergrenze nur als Sicherung – ohne Zyklen konvergiert das deutlich früher.
  for (let round = 0; round <= tree.persons.length; round++) {
    let changed = false;
    for (const family of tree.families) {
      const partners = partnersOf(family).filter((id) => gen.has(id));
      if (partners.length === 0) continue;
      const level = Math.max(...partners.map((id) => gen.get(id)!));
      for (const id of partners) {
        if (gen.get(id)! < level) {
          gen.set(id, level);
          changed = true;
        }
      }
      for (const { child_id } of family.children) {
        if (gen.has(child_id) && gen.get(child_id)! < level + 1) {
          gen.set(child_id, level + 1);
          changed = true;
        }
      }
    }
    if (!changed) break;
  }
  return gen;
}

export function computeLayout(tree: Tree): Layout {
  if (tree.persons.length === 0) return EMPTY_LAYOUT;

  const gen = assignGenerations(tree);
  const partnerList = new Map<number, number[]>();
  const parentFamily = new Map<number, Family>();
  for (const family of tree.families) {
    const [a, b] = [family.partner1_id, family.partner2_id];
    if (a !== null && b !== null) {
      partnerList.set(a, [...(partnerList.get(a) ?? []), b]);
      partnerList.set(b, [...(partnerList.get(b) ?? []), a]);
    }
    for (const { child_id } of family.children) {
      if (!parentFamily.has(child_id)) parentFamily.set(child_id, family);
    }
  }

  const centerX = new Map<number, number>();
  const maxGen = Math.max(...gen.values());
  let maxRow = 0;

  for (let g = 0; g <= maxGen; g++) {
    // Anker = x-Mitte der (bereits platzierten) Elternfamilie.
    const ownAnchor = (id: number): number => {
      const family = parentFamily.get(id);
      const xs = family ? partnersOf(family).flatMap((pid) => centerX.get(pid) ?? []) : [];
      return xs.length ? mean(xs) : NaN;
    };
    // Eingeheiratete übernehmen den Anker ihres Partners.
    const anchor = (p: Person): number => {
      const own = ownAnchor(p.id);
      if (!Number.isNaN(own)) return own;
      for (const partner of partnerList.get(p.id) ?? []) {
        const viaPartner = ownAnchor(partner);
        if (!Number.isNaN(viaPartner)) return viaPartner;
      }
      return Number.MAX_SAFE_INTEGER;
    };

    const sorted = tree.persons
      .filter((p) => gen.get(p.id) === g)
      .sort((p, q) => anchor(p) - anchor(q) || birthKey(p) - birthKey(q) || p.id - q.id);

    const row: number[] = [];
    const placed = new Set<number>();
    for (const person of sorted) {
      if (placed.has(person.id)) continue;
      for (const id of partnerCluster(person.id, g, gen, partnerList, placed)) {
        row.push(id);
        placed.add(id);
      }
    }
    row.forEach((id, i) => centerX.set(id, MARGIN + i * (CARD_W + H_GAP) + CARD_W / 2));
    maxRow = Math.max(maxRow, row.length);
  }

  const top = (id: number) => MARGIN + gen.get(id)! * (CARD_H + V_GAP);
  const persons: PersonNode[] = tree.persons.map((p) => ({
    id: p.id,
    x: centerX.get(p.id)! - CARD_W / 2,
    y: top(p.id),
    generation: gen.get(p.id)!,
  }));

  const families: FamilyNode[] = [];
  for (const family of tree.families) {
    const partners = partnersOf(family);
    const children = family.children.map((c) => c.child_id);
    if (partners.length > 0) {
      families.push({
        id: family.id,
        x: mean(partners.map((id) => centerX.get(id)!)),
        y: Math.max(...partners.map(top)) + CARD_H + V_GAP * 0.35,
      });
    } else if (children.length > 0) {
      families.push({
        id: family.id,
        x: mean(children.map((id) => centerX.get(id)!)),
        y: Math.min(...children.map(top)) - V_GAP * 0.65,
      });
    }
  }

  return {
    persons,
    families,
    width: 2 * MARGIN + maxRow * (CARD_W + H_GAP) - H_GAP,
    height: 2 * MARGIN + (maxGen + 1) * (CARD_H + V_GAP) - V_GAP,
  };
}

/**
 * Reihenfolge einer Gruppe von Partnern derselben Generation.
 * Die Person mit den meisten Partnern steht in der Mitte: 1. Partner rechts, 2. links, …
 */
function partnerCluster(
  start: number,
  generation: number,
  gen: Map<number, number>,
  partnerList: Map<number, number[]>,
  placed: Set<number>,
): number[] {
  const inCluster = (id: number) => gen.get(id) === generation && !placed.has(id);
  const members = new Set([start]);
  const queue = [start];
  while (queue.length) {
    for (const partner of partnerList.get(queue.shift()!) ?? []) {
      if (inCluster(partner) && !members.has(partner)) {
        members.add(partner);
        queue.push(partner);
      }
    }
  }
  if (members.size === 1) return [start];

  const count = (id: number) => (partnerList.get(id) ?? []).filter((p) => members.has(p)).length;
  const hub = [...members].sort((a, b) => count(b) - count(a) || a - b)[0];
  const left: number[] = [];
  const right: number[] = [];
  (partnerList.get(hub) ?? [])
    .filter((p) => members.has(p))
    .forEach((p, i) => (i % 2 === 0 ? right : left).push(p));
  const ordered = [...left.reverse(), hub, ...right];
  // Seltene Ketten (Partner eines Partners) hinten anhängen.
  for (const id of members) if (!ordered.includes(id)) ordered.push(id);
  return ordered;
}
```

- [ ] **Step 4: Tests laufen lassen** – Expected: alle PASS

- [ ] **Step 5: Commit (nach Freigabe)**

```bash
git add frontend/src/lib/test frontend/src/lib/tree/layout.ts frontend/src/lib/tree/layout.test.ts
git commit -m "feat(frontend): Layout-Schnittstelle und Generationen-Layout"
```

---

### Task 6: Verbindungslinien und Zoom/Pan-Mathematik

**Files:**
- Create: `frontend/src/lib/tree/edges.ts`, `frontend/src/lib/tree/panzoom.ts`
- Test: `frontend/src/lib/tree/edges.test.ts`, `frontend/src/lib/tree/panzoom.test.ts`

- [ ] **Step 1: Failing Tests** – `frontend/src/lib/tree/edges.test.ts`

```ts
import { describe, expect, it } from 'vitest';
import { blankPerson } from '../actions';
import type { Tree } from '../types';
import { familyPaths } from './edges';
import { CARD_H, CARD_W, computeLayout } from './layout';

const person = (id: number) => ({ ...blankPerson(), id, warnings: [] });
const tree: Tree = {
  persons: [person(1), person(2), person(3)],
  families: [
    {
      id: 10,
      partner1_id: 1,
      partner2_id: 2,
      kind: 'marriage',
      marriage_date: null,
      marriage_place: null,
      end_date: null,
      children: [{ child_id: 3, relation: 'birth' }],
      warnings: [],
    },
  ],
};

describe('familyPaths', () => {
  const layout = computeLayout(tree);
  const paths = familyPaths(tree, layout);
  const at = (id: number) => layout.persons.find((n) => n.id === id)!;

  it('verbindet jeden Partner und jedes Kind mit dem Knotenpunkt', () => {
    expect(paths.filter((p) => p.kind === 'partner')).toHaveLength(2);
    expect(paths.filter((p) => p.kind === 'child')).toHaveLength(1);
  });

  it('beginnt Partnerlinien unten mittig an der Karte', () => {
    const p = at(1);
    const line = paths.find((e) => e.key === '10-p1')!;
    expect(line.d.startsWith(`M ${p.x + CARD_W / 2} ${p.y + CARD_H}`)).toBe(true);
  });

  it('endet Kindlinien oben mittig an der Karte', () => {
    const c = at(3);
    const line = paths.find((e) => e.key === '10-c3')!;
    expect(line.d.endsWith(`H ${c.x + CARD_W / 2} V ${c.y}`)).toBe(true);
  });
});
```

`frontend/src/lib/tree/panzoom.test.ts`:

```ts
import { describe, expect, it } from 'vitest';
import { MAX_SCALE, MIN_SCALE, fitToView, panBy, zoomAt } from './panzoom';

describe('zoomAt', () => {
  it('hält den Punkt unter dem Mauszeiger fest', () => {
    const view = { x: 10, y: 20, scale: 1 };
    const next = zoomAt(view, 2, 110, 120);
    // Weltpunkt unter dem Zeiger vorher: (100, 100) → nachher an derselben Bildschirmstelle.
    expect(100 * next.scale + next.x).toBeCloseTo(110);
    expect(100 * next.scale + next.y).toBeCloseTo(120);
  });

  it('begrenzt den Zoom', () => {
    expect(zoomAt({ x: 0, y: 0, scale: 1 }, 100, 0, 0).scale).toBe(MAX_SCALE);
    expect(zoomAt({ x: 0, y: 0, scale: 1 }, 0.001, 0, 0).scale).toBe(MIN_SCALE);
  });
});

describe('panBy', () => {
  it('verschiebt die Ansicht', () => {
    expect(panBy({ x: 1, y: 2, scale: 1.5 }, 10, -5)).toEqual({ x: 11, y: -3, scale: 1.5 });
  });
});

describe('fitToView', () => {
  it('passt einen großen Baum ein und zentriert ihn', () => {
    const view = fitToView({ width: 2000, height: 1000 }, { width: 1040, height: 600 }, 20);
    expect(view.scale).toBeCloseTo(0.5);
    expect(view.x).toBeCloseTo(20);
    expect(view.y).toBeCloseTo((600 - 500) / 2);
  });

  it('vergrößert kleine Bäume nicht über 100 %', () => {
    expect(fitToView({ width: 100, height: 100 }, { width: 1000, height: 800 }).scale).toBe(1);
  });
});
```

- [ ] **Step 2: Tests laufen lassen** – Expected: FAIL (Module fehlen; `blankPerson` folgt in
Task 7 – bis dahin schlägt `edges.test.ts` auch am Import fehl)

- [ ] **Step 3: `frontend/src/lib/tree/edges.ts`**

```ts
// Rechtwinklige Verbindungslinien: Partner → Knotenpunkt → Kinder.
// Funktioniert mit jedem Layout, das Personen und Knotenpunkte positioniert.
import type { Tree } from '../types';
import { CARD_H, CARD_W, type Layout } from './layout';

export interface EdgePath {
  key: string;
  kind: 'partner' | 'child';
  d: string;
}

export function familyPaths(tree: Tree, layout: Layout): EdgePath[] {
  const nodes = new Map(layout.persons.map((n) => [n.id, n]));
  const junctions = new Map(layout.families.map((j) => [j.id, j]));
  const paths: EdgePath[] = [];

  for (const family of tree.families) {
    const j = junctions.get(family.id);
    if (!j) continue;
    for (const partnerId of [family.partner1_id, family.partner2_id]) {
      const p = partnerId === null ? undefined : nodes.get(partnerId);
      if (!p) continue;
      const px = p.x + CARD_W / 2;
      paths.push({
        key: `${family.id}-p${partnerId}`,
        kind: 'partner',
        d: `M ${px} ${p.y + CARD_H} V ${j.y} H ${j.x}`,
      });
    }
    for (const { child_id } of family.children) {
      const c = nodes.get(child_id);
      if (!c) continue;
      const busY = j.y + (c.y - j.y) / 2;
      paths.push({
        key: `${family.id}-c${child_id}`,
        kind: 'child',
        d: `M ${j.x} ${j.y} V ${busY} H ${c.x + CARD_W / 2} V ${c.y}`,
      });
    }
  }
  return paths;
}
```

- [ ] **Step 4: `frontend/src/lib/tree/panzoom.ts`**

```ts
// Zoom/Pan-Mathematik. Bildschirmpunkt = Weltpunkt * scale + (x, y).

export interface View {
  x: number;
  y: number;
  scale: number;
}

export const MIN_SCALE = 0.2;
export const MAX_SCALE = 3;

const clamp = (value: number) => Math.min(MAX_SCALE, Math.max(MIN_SCALE, value));

/** Zoomt so, dass der Punkt (px, py) auf dem Bildschirm an seiner Stelle bleibt. */
export function zoomAt(view: View, factor: number, px: number, py: number): View {
  const scale = clamp(view.scale * factor);
  const k = scale / view.scale;
  return { scale, x: px - (px - view.x) * k, y: py - (py - view.y) * k };
}

export function panBy(view: View, dx: number, dy: number): View {
  return { ...view, x: view.x + dx, y: view.y + dy };
}

/** Passt den ganzen Baum ins Fenster (höchstens 100 %) und zentriert ihn. */
export function fitToView(
  content: { width: number; height: number },
  viewport: { width: number; height: number },
  padding = 40,
): View {
  if (content.width === 0 || content.height === 0) return { x: padding, y: padding, scale: 1 };
  const scale = clamp(
    Math.min(
      (viewport.width - 2 * padding) / content.width,
      (viewport.height - 2 * padding) / content.height,
      1,
    ),
  );
  return {
    scale,
    x: (viewport.width - content.width * scale) / 2,
    y: (viewport.height - content.height * scale) / 2,
  };
}
```

- [ ] **Step 5: Tests laufen lassen** – `panzoom.test.ts` PASS; `edges.test.ts` bis Task 7 rot
(fehlendes `blankPerson`) – das ist erwartet.

---

### Task 7: Schnellaktionen und Hilfsfunktionen

**Files:**
- Create: `frontend/src/lib/actions.ts`
- Test: `frontend/src/lib/actions.test.ts`

- [ ] **Step 1: Failing Tests** – `frontend/src/lib/actions.test.ts`

```ts
import { beforeEach, describe, expect, it } from 'vitest';
import {
  addChild,
  addParent,
  addPartner,
  blankPerson,
  emptyFamily,
  familyLabel,
  normalizePersonInput,
} from './actions';
import type { Api } from './api/client';
import type { Family, FamilyInput, Person, PersonInput, Tree } from './types';

/** Speicher-Attrappe statt echtem Backend. */
class FakeApi implements Api {
  persons = new Map<number, Person>();
  families = new Map<number, Family>();
  failFamilies = false;
  private next = 1;

  tree(): Tree {
    return { persons: [...this.persons.values()], families: [...this.families.values()] };
  }
  async getTree() {
    return this.tree();
  }
  async createPerson(input: PersonInput) {
    const person = { ...input, id: this.next++, warnings: [] };
    this.persons.set(person.id, person);
    return person;
  }
  async updatePerson(id: number, input: PersonInput) {
    const person = { ...input, id, warnings: [] };
    this.persons.set(id, person);
    return person;
  }
  async deletePerson(id: number) {
    this.persons.delete(id);
  }
  async createFamily(input: FamilyInput) {
    if (this.failFamilies) throw new Error('kaputt');
    const family = { ...input, id: this.next++, warnings: [] };
    this.families.set(family.id, family);
    return family;
  }
  async updateFamily(id: number, input: FamilyInput) {
    if (this.failFamilies) throw new Error('kaputt');
    const family = { ...input, id, warnings: [] };
    this.families.set(id, family);
    return family;
  }
  async deleteFamily(id: number) {
    this.families.delete(id);
  }
}

let api: FakeApi;
let karl: Person;

beforeEach(async () => {
  api = new FakeApi();
  karl = await api.createPerson(blankPerson({ given_names: 'Karl', surname: 'Berger', sex: 'M' }));
});

describe('addPartner', () => {
  it('legt Partnerin und Ehe an', async () => {
    const id = await addPartner(api, api.tree(), karl.id);
    expect(api.persons.get(id)!.sex).toBe('F');
    const [family] = api.families.values();
    expect(family).toMatchObject({ partner1_id: karl.id, partner2_id: id, kind: 'marriage' });
  });

  it('räumt die neue Person wieder ab, wenn die Familie scheitert', async () => {
    api.failFamilies = true;
    await expect(addPartner(api, api.tree(), karl.id)).rejects.toThrow('kaputt');
    expect([...api.persons.keys()]).toEqual([karl.id]);
  });
});

describe('addChild', () => {
  it('legt ohne Familie eine Ein-Eltern-Familie an und vererbt den Nachnamen', async () => {
    const id = await addChild(api, api.tree(), karl.id, null);
    expect(api.persons.get(id)!.surname).toBe('Berger');
    const [family] = api.families.values();
    expect(family.partner1_id).toBe(karl.id);
    expect(family.children).toEqual([{ child_id: id, relation: 'birth' }]);
  });

  it('hängt das Kind an eine bestehende Familie an', async () => {
    const first = await api.createPerson(blankPerson());
    const family = await api.createFamily(
      emptyFamily({ partner1_id: karl.id, children: [{ child_id: first.id, relation: 'birth' }] }),
    );
    const id = await addChild(api, api.tree(), karl.id, family.id);
    expect(api.families.get(family.id)!.children.map((c) => c.child_id)).toEqual([first.id, id]);
  });
});

describe('addParent', () => {
  it('legt ohne Elternfamilie eine neue an', async () => {
    const id = await addParent(api, api.tree(), karl.id);
    const [family] = api.families.values();
    expect(family.partner1_id).toBe(id);
    expect(family.children).toEqual([{ child_id: karl.id, relation: 'birth' }]);
  });

  it('füllt den freien Platz einer bestehenden Elternfamilie', async () => {
    const mother = await api.createPerson(blankPerson());
    const family = await api.createFamily(
      emptyFamily({ partner1_id: mother.id, children: [{ child_id: karl.id, relation: 'birth' }] }),
    );
    const id = await addParent(api, api.tree(), karl.id);
    expect(api.families.get(family.id)!.partner2_id).toBe(id);
  });

  it('lehnt einen dritten Elternteil ab, ohne eine Person anzulegen', async () => {
    const [a, b] = [await api.createPerson(blankPerson()), await api.createPerson(blankPerson())];
    await api.createFamily(
      emptyFamily({
        partner1_id: a.id,
        partner2_id: b.id,
        children: [{ child_id: karl.id, relation: 'birth' }],
      }),
    );
    const before = api.persons.size;
    await expect(addParent(api, api.tree(), karl.id)).rejects.toThrow('bereits eingetragen');
    expect(api.persons.size).toBe(before);
  });
});

describe('Hilfsfunktionen', () => {
  it('wandelt leere Texte in null und trimmt', () => {
    const input = normalizePersonInput(blankPerson({ given_names: ' Karl ', birth_name: '  ' }));
    expect(input.given_names).toBe('Karl');
    expect(input.birth_name).toBeNull();
  });

  it('beschreibt eine Familie aus Sicht einer Person', async () => {
    const rosa = await api.createPerson(blankPerson({ given_names: 'Rosa', surname: 'Berger' }));
    const family = await api.createFamily(emptyFamily({ partner1_id: karl.id, partner2_id: rosa.id }));
    expect(familyLabel(api.tree(), family, karl.id)).toBe('mit Rosa Berger');
    const single = await api.createFamily(emptyFamily({ partner1_id: karl.id }));
    expect(familyLabel(api.tree(), single, karl.id)).toBe('ohne Partner/in');
  });
});
```

- [ ] **Step 2: Tests laufen lassen** – Expected: FAIL (Modul `./actions` fehlt)

- [ ] **Step 3: `frontend/src/lib/actions.ts`**

```ts
// Hilfsfunktionen und Schnellaktionen. Alles läuft über die übergebene Api –
// dadurch ohne Backend testbar.
import type { Api } from './api/client';
import { fullName } from './format';
import { L } from './labels.de';
import type { Family, FamilyInput, Person, PersonInput, Sex, Tree } from './types';

export function blankPerson(overrides: Partial<PersonInput> = {}): PersonInput {
  return {
    given_names: '',
    surname: '',
    birth_name: null,
    title: null,
    sex: 'U',
    birth_date: null,
    birth_place: null,
    death_date: null,
    death_place: null,
    occupation: null,
    notes: null,
    ...overrides,
  };
}

export function emptyFamily(overrides: Partial<FamilyInput> = {}): FamilyInput {
  return {
    partner1_id: null,
    partner2_id: null,
    kind: 'unknown',
    marriage_date: null,
    marriage_place: null,
    end_date: null,
    children: [],
    ...overrides,
  };
}

export function toPersonInput(person: Person): PersonInput {
  const { id: _id, warnings: _warnings, ...input } = person;
  return input;
}

export function familyToInput(family: Family): FamilyInput {
  const { id: _id, warnings: _warnings, ...input } = family;
  return { ...input, children: input.children.map((c) => ({ ...c })) };
}

const NULLABLE_TEXT = [
  'birth_name',
  'title',
  'birth_place',
  'death_place',
  'occupation',
  'notes',
] as const;

/** Trimmt Texte; leere optionale Felder werden zu null. */
export function normalizePersonInput(input: PersonInput): PersonInput {
  const result = { ...input, given_names: input.given_names.trim(), surname: input.surname.trim() };
  for (const field of NULLABLE_TEXT) {
    const value = input[field]?.trim() ?? '';
    result[field] = value === '' ? null : value;
  }
  return result;
}

export const familiesAsPartner = (tree: Tree, personId: number): Family[] =>
  tree.families.filter((f) => f.partner1_id === personId || f.partner2_id === personId);

export const parentFamily = (tree: Tree, personId: number): Family | undefined =>
  tree.families.find((f) => f.children.some((c) => c.child_id === personId));

export function familyLabel(tree: Tree, family: Family, personId: number): string {
  const otherId = family.partner1_id === personId ? family.partner2_id : family.partner1_id;
  const other = tree.persons.find((p) => p.id === otherId);
  return other ? L.withPartner(fullName(other)) : L.withoutPartner;
}

const oppositeSex = (sex: Sex): Sex => (sex === 'M' ? 'F' : sex === 'F' ? 'M' : 'U');

function findPerson(tree: Tree, id: number): Person {
  const person = tree.persons.find((p) => p.id === id);
  if (!person) throw new Error(`Person ${id} nicht gefunden.`);
  return person;
}

/** Führt step aus; scheitert er, wird die gerade angelegte Person wieder gelöscht. */
async function withCleanup(api: Api, newPersonId: number, step: () => Promise<unknown>) {
  try {
    await step();
  } catch (error) {
    await api.deletePerson(newPersonId).catch(() => undefined);
    throw error;
  }
}

/** Legt eine Partnerin/einen Partner samt Ehe an. Gibt die neue Personen-ID zurück. */
export async function addPartner(api: Api, tree: Tree, personId: number): Promise<number> {
  const person = findPerson(tree, personId);
  const partner = await api.createPerson(blankPerson({ sex: oppositeSex(person.sex) }));
  await withCleanup(api, partner.id, () =>
    api.createFamily(
      emptyFamily({ partner1_id: personId, partner2_id: partner.id, kind: 'marriage' }),
    ),
  );
  return partner.id;
}

/**
 * Legt ein Kind an. familyId = Familie, in die es gehört; null = neue Ein-Eltern-Familie.
 */
export async function addChild(
  api: Api,
  tree: Tree,
  personId: number,
  familyId: number | null,
): Promise<number> {
  const person = findPerson(tree, personId);
  const child = await api.createPerson(blankPerson({ surname: person.surname }));
  const link = { child_id: child.id, relation: 'birth' as const };
  const family = familyId === null ? undefined : tree.families.find((f) => f.id === familyId);
  await withCleanup(api, child.id, () => {
    if (family) {
      const input = familyToInput(family);
      return api.updateFamily(family.id, { ...input, children: [...input.children, link] });
    }
    return api.createFamily(emptyFamily({ partner1_id: personId, children: [link] }));
  });
  return child.id;
}

/** Legt einen Elternteil an – in der bestehenden Elternfamilie oder in einer neuen. */
export async function addParent(api: Api, tree: Tree, personId: number): Promise<number> {
  const person = findPerson(tree, personId);
  const family = parentFamily(tree, personId);
  if (family && family.partner1_id !== null && family.partner2_id !== null) {
    throw new Error(L.bothParentsSet);
  }
  const parent = await api.createPerson(blankPerson({ surname: person.surname }));
  await withCleanup(api, parent.id, () => {
    if (family) {
      const input = familyToInput(family);
      if (input.partner1_id === null) input.partner1_id = parent.id;
      else input.partner2_id = parent.id;
      return api.updateFamily(family.id, input);
    }
    return api.createFamily(
      emptyFamily({ partner1_id: parent.id, children: [{ child_id: personId, relation: 'birth' }] }),
    );
  });
  return parent.id;
}
```

- [ ] **Step 4: Tests laufen lassen** – Run: `npm test` → Expected: **alle** PASS (inkl. `edges.test.ts`)

- [ ] **Step 5: Commit (nach Freigabe)**

```bash
git add frontend/src/lib
git commit -m "feat(frontend): Verbindungslinien, Zoom/Pan und Schnellaktionen"
```

---

## Chunk 3: Oberfläche

### Task 8: Zeichenfläche (TreeView, PersonCard)

**Files:**
- Create: `frontend/src/components/PersonCard.svelte`, `frontend/src/components/TreeView.svelte`

- [ ] **Step 1: `frontend/src/components/PersonCard.svelte`**

```svelte
<script lang="ts">
  import { birthNameSuffix, fullName, lifeSpan, truncate } from '../lib/format';
  import { CARD_H, CARD_W } from '../lib/tree/layout';
  import type { Person } from '../lib/types';

  interface Props {
    person: Person;
    x: number;
    y: number;
    selected: boolean;
    onselect: () => void;
  }
  let { person, x, y, selected, onselect }: Props = $props();

  // Zeilen der Karte – leere Zeilen entfallen, der Rest rückt nach oben.
  const lines = $derived(
    [birthNameSuffix(person), lifeSpan(person), person.occupation ?? ''].filter(Boolean),
  );
</script>

<g
  class="card"
  class:selected
  class:male={person.sex === 'M'}
  class:female={person.sex === 'F'}
  transform="translate({x} {y})"
  role="button"
  tabindex="0"
  aria-label={fullName(person)}
  onclick={onselect}
  onkeydown={(e) => e.key === 'Enter' && onselect()}
>
  <rect width={CARD_W} height={CARD_H} rx="8" />
  <text x="10" y="22" class="name">{truncate(fullName(person), 22)}</text>
  {#each lines as line, i}
    <text x="10" y={40 + i * 16} class="line">{truncate(line, 28)}</text>
  {/each}
  {#if person.warnings.length}
    <text x={CARD_W - 22} y="22" class="warn">
      ⚠<title>{person.warnings.map((w) => w.message).join('\n')}</title>
    </text>
  {/if}
</g>

<style>
  .card { cursor: pointer; outline: none; }
  rect { fill: var(--card-fill); stroke: var(--card-stroke); stroke-width: 1.2; }
  .male rect { fill: var(--card-male); }
  .female rect { fill: var(--card-female); }
  .selected rect, .card:focus-visible rect { stroke: var(--selected); stroke-width: 3; }
  .name { font-size: 14px; font-weight: 600; fill: var(--text); }
  .line { font-size: 12px; fill: var(--muted); }
  .warn { font-size: 15px; fill: var(--warning); }
</style>
```

- [ ] **Step 2: `frontend/src/components/TreeView.svelte`**

```svelte
<script lang="ts">
  import { onMount } from 'svelte';
  import { L } from '../lib/labels.de';
  import { familyPaths } from '../lib/tree/edges';
  import type { Layout } from '../lib/tree/layout';
  import { fitToView, panBy, zoomAt, type View } from '../lib/tree/panzoom';
  import type { Tree } from '../lib/types';
  import PersonCard from './PersonCard.svelte';

  interface Props {
    tree: Tree;
    layout: Layout;
    selectedPersonId: number | null;
    selectedFamilyId: number | null;
    onselectperson: (id: number) => void;
    onselectfamily: (id: number) => void;
  }
  let { tree, layout, selectedPersonId, selectedFamilyId, onselectperson, onselectfamily }: Props =
    $props();

  let svg: SVGSVGElement;
  let view = $state<View>({ x: 40, y: 40, scale: 1 });
  let drag: { x: number; y: number; moved: boolean } | null = null;
  let suppressClick = false;

  const personsById = $derived(new Map(tree.persons.map((p) => [p.id, p])));
  const paths = $derived(familyPaths(tree, layout));

  /** Ganzen Baum einpassen – wird von außen über bind:this aufgerufen. */
  export function fit() {
    const box = svg.getBoundingClientRect();
    view = fitToView(layout, box);
  }

  onMount(() => {
    // Wheel-Listener explizit nicht-passiv, damit preventDefault das Seiten-Scrollen verhindert.
    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      const box = svg.getBoundingClientRect();
      view = zoomAt(view, e.deltaY < 0 ? 1.1 : 1 / 1.1, e.clientX - box.left, e.clientY - box.top);
    };
    svg.addEventListener('wheel', onWheel, { passive: false });
    return () => svg.removeEventListener('wheel', onWheel);
  });

  function onpointerdown(e: PointerEvent) {
    drag = { x: e.clientX, y: e.clientY, moved: false };
  }

  function onpointermove(e: PointerEvent) {
    if (!drag) return;
    const dx = e.clientX - drag.x;
    const dy = e.clientY - drag.y;
    // Kleine Bewegungen zählen noch als Klick.
    if (!drag.moved && Math.hypot(dx, dy) < 4) return;
    drag = { x: e.clientX, y: e.clientY, moved: true };
    view = panBy(view, dx, dy);
  }

  function endDrag() {
    suppressClick = drag?.moved ?? false;
    drag = null;
  }

  /** Klick nur auslösen, wenn vorher nicht gezogen wurde. */
  const clickUnlessDragged = (action: () => void) => () => {
    if (suppressClick) {
      suppressClick = false;
      return;
    }
    action();
  };
</script>

<svg
  bind:this={svg}
  class="tree"
  role="application"
  aria-label={L.treeLabel}
  {onpointerdown}
  {onpointermove}
  onpointerup={endDrag}
  onpointerleave={endDrag}
>
  <g transform="translate({view.x} {view.y}) scale({view.scale})">
    {#each paths as path (path.key)}
      <path d={path.d} class="edge" />
    {/each}
    {#each layout.families as junction (junction.id)}
      <circle
        class="junction"
        class:selected={junction.id === selectedFamilyId}
        cx={junction.x}
        cy={junction.y}
        r="7"
        role="button"
        tabindex="0"
        aria-label={L.familyLabel}
        onclick={clickUnlessDragged(() => onselectfamily(junction.id))}
        onkeydown={(e) => e.key === 'Enter' && onselectfamily(junction.id)}
      />
    {/each}
    {#each layout.persons as node (node.id)}
      {@const person = personsById.get(node.id)}
      {#if person}
        <PersonCard
          {person}
          x={node.x}
          y={node.y}
          selected={node.id === selectedPersonId}
          onselect={clickUnlessDragged(() => onselectperson(node.id))}
        />
      {/if}
    {/each}
  </g>
</svg>

<style>
  .tree { width: 100%; height: 100%; display: block; cursor: grab; touch-action: none; }
  .tree:active { cursor: grabbing; }
  .edge { fill: none; stroke: var(--edge); stroke-width: 1.5; }
  .junction { fill: var(--panel); stroke: var(--edge); stroke-width: 1.5; cursor: pointer; }
  .junction:hover, .junction.selected { fill: var(--selected); stroke: var(--selected); }
</style>
```

(Kein Commit hier – die Komponenten werden in Task 10 eingebunden und dort geprüft.)

---

### Task 9: Formulare (DateInput, PersonForm, FamilyForm, Toolbar)

**Files:**
- Create: `frontend/src/components/DateInput.svelte`, `PersonForm.svelte`, `FamilyForm.svelte`, `Toolbar.svelte`

- [ ] **Step 1: `frontend/src/components/DateInput.svelte`**

```svelte
<script lang="ts">
  import { formatPartialDate, parsePartialDate } from '../lib/format';
  import { L, QUALIFIER_LABELS } from '../lib/labels.de';
  import type { FuzzyDate, Qualifier } from '../lib/types';

  interface Props {
    label: string;
    value: FuzzyDate | null;
    /** null = kein Datum, undefined = Eingabe ungültig (Speichern sperren). */
    onchange: (value: FuzzyDate | null | undefined) => void;
  }
  let { label, value, onchange }: Props = $props();

  // Startwerte aus dem Datensatz; danach führt das Feld seinen eigenen Zustand.
  // Die Formulare werden bei jedem Datensatzwechsel neu erzeugt ({#key} in App.svelte).
  let qualifier = $state<Qualifier>(value?.qualifier ?? 'exact');
  let first = $state(value ? formatPartialDate(value.date1) : '');
  let second = $state(value?.date2 ? formatPartialDate(value.date2) : '');
  let error = $state('');

  function emit() {
    try {
      const date1 = parsePartialDate(first);
      if (!date1) {
        error = '';
        onchange(null);
        return;
      }
      const date2 = qualifier === 'between' ? parsePartialDate(second) : null;
      if (qualifier === 'between' && !date2) {
        error = L.secondDateMissing;
        onchange(undefined);
        return;
      }
      error = '';
      onchange({ qualifier, date1, date2 });
    } catch (e) {
      error = (e as Error).message;
      onchange(undefined);
    }
  }
</script>

<fieldset>
  <legend>{label}</legend>
  <div class="row">
    <select bind:value={qualifier} onchange={emit} aria-label="{label}: Genauigkeit">
      {#each Object.entries(QUALIFIER_LABELS) as [key, text]}
        <option value={key}>{text}</option>
      {/each}
    </select>
    <input bind:value={first} oninput={emit} placeholder={L.datePlaceholder} aria-label={label} />
    {#if qualifier === 'between'}
      <span>{L.and}</span>
      <input bind:value={second} oninput={emit} placeholder={L.datePlaceholder} aria-label="{label} bis" />
    {/if}
  </div>
  {#if error}<p class="error">{error}</p>{/if}
</fieldset>

<style>
  fieldset { border: none; padding: 0; margin: 0 0 0.6rem; }
  legend { font-size: 0.85rem; color: var(--muted); padding: 0; }
  .row { display: flex; gap: 0.4rem; align-items: center; }
  select { width: 7rem; flex: none; }
  .error { margin: 0.2rem 0 0; font-size: 0.85rem; }
</style>
```

- [ ] **Step 2: `frontend/src/components/PersonForm.svelte`**

```svelte
<script lang="ts">
  import {
    addChild,
    addParent,
    addPartner,
    blankPerson,
    familiesAsPartner,
    familyLabel,
    normalizePersonInput,
    toPersonInput,
  } from '../lib/actions';
  import { api } from '../lib/api/client';
  import { fullName } from '../lib/format';
  import { L, SEX_LABELS } from '../lib/labels.de';
  import type { FuzzyDate, Person, PersonInput, Tree } from '../lib/types';
  import DateInput from './DateInput.svelte';

  interface Props {
    person: Person | null; // null = neue Person
    tree: Tree;
    /** Nach jeder Änderung: Baum neu laden und diese Person auswählen (null = keine). */
    onchanged: (selectPersonId: number | null) => void;
    onclose: () => void;
  }
  let { person, tree, onchanged, onclose }: Props = $props();

  let form = $state<PersonInput>(person ? toPersonInput(person) : blankPerson());
  let invalid = $state({ birth_date: false, death_date: false });
  let error = $state('');
  let busy = $state(false);
  const partnerFamilies = $derived(person ? familiesAsPartner(tree, person.id) : []);
  let childFamilyId = $state<number | null>(null);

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
      const id = person.id;
      run(async () => {
        await api.deletePerson(id);
        return null;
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

  <label>{L.givenNames}<input bind:value={form.given_names} /></label>
  <label>{L.surname}<input bind:value={form.surname} /></label>
  <label>{L.birthName}<input bind:value={form.birth_name} /></label>
  <label>{L.title}<input bind:value={form.title} /></label>
  <label>
    {L.sex}
    <select bind:value={form.sex}>
      {#each Object.entries(SEX_LABELS) as [key, text]}<option value={key}>{text}</option>{/each}
    </select>
  </label>
  <DateInput label={L.birth} value={form.birth_date} onchange={(v) => setDate('birth_date', v)} />
  <label>{L.birthPlace}<input bind:value={form.birth_place} /></label>
  <DateInput label={L.death} value={form.death_date} onchange={(v) => setDate('death_date', v)} />
  <label>{L.deathPlace}<input bind:value={form.death_place} /></label>
  <label>{L.occupation}<input bind:value={form.occupation} /></label>
  <label>{L.notes}<textarea rows="4" bind:value={form.notes}></textarea></label>

  {#if error}<p class="error" role="alert">{error}</p>{/if}

  <div class="buttons">
    <button type="submit" disabled={busy || invalid.birth_date || invalid.death_date}>
      {L.save}
    </button>
    {#if person}
      <button type="button" class="danger" onclick={remove} disabled={busy}>{L.delete}</button>
    {/if}
  </div>

  {#if person}
    <section class="quick">
      <h3>{L.quickActions}</h3>
      <p class="muted">{L.quickActionHint}</p>
      <button type="button" disabled={busy} onclick={() => quick((id) => addPartner(api, tree, id))}>
        {L.addPartner}
      </button>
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
      <button
        type="button"
        disabled={busy}
        onclick={() =>
          quick((id) => addChild(api, tree, id, childFamilyId ?? partnerFamilies[0]?.id ?? null))}
      >
        {L.addChild}
      </button>
      <button type="button" disabled={busy} onclick={() => quick((id) => addParent(api, tree, id))}>
        {L.addParent}
      </button>
    </section>
  {/if}
</form>
```

- [ ] **Step 3: `frontend/src/components/FamilyForm.svelte`**

```svelte
<script lang="ts">
  import { familyToInput } from '../lib/actions';
  import { api } from '../lib/api/client';
  import { fullName } from '../lib/format';
  import { KIND_LABELS, L, RELATION_LABELS } from '../lib/labels.de';
  import type { Family, FamilyInput, FuzzyDate, Tree } from '../lib/types';
  import DateInput from './DateInput.svelte';

  interface Props {
    family: Family;
    tree: Tree;
    onsaved: () => void;
    ondeleted: () => void;
    onclose: () => void;
  }
  let { family, tree, onsaved, ondeleted, onclose }: Props = $props();

  let form = $state<FamilyInput>(familyToInput(family));
  let invalid = $state({ marriage_date: false, end_date: false });
  let error = $state('');
  let busy = $state(false);

  function nameOf(id: number | null): string {
    const person = id === null ? undefined : tree.persons.find((p) => p.id === id);
    return person ? fullName(person) : L.unknownPerson;
  }

  function setDate(field: 'marriage_date' | 'end_date', value: FuzzyDate | null | undefined) {
    invalid[field] = value === undefined;
    if (value !== undefined) form[field] = value;
  }

  async function run(task: () => Promise<unknown>, done: () => void) {
    busy = true;
    error = '';
    try {
      await task();
      done();
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    } finally {
      busy = false;
    }
  }

  const save = () =>
    run(
      () =>
        api.updateFamily(family.id, { ...form, marriage_place: form.marriage_place?.trim() || null }),
      onsaved,
    );

  function remove() {
    if (confirm(L.confirmDeleteFamily)) run(() => api.deleteFamily(family.id), ondeleted);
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
    <h2>{L.family}</h2>
    <button type="button" class="icon" onclick={onclose} aria-label={L.close}>×</button>
  </header>

  <p><strong>{nameOf(form.partner1_id)}</strong> &amp; <strong>{nameOf(form.partner2_id)}</strong></p>

  {#if family.warnings.length}
    <ul class="warnings">
      {#each family.warnings as warning}<li>⚠ {warning.message}</li>{/each}
    </ul>
  {/if}

  <label>
    {L.kind}
    <select bind:value={form.kind}>
      {#each Object.entries(KIND_LABELS) as [key, text]}<option value={key}>{text}</option>{/each}
    </select>
  </label>
  {#if form.kind === 'marriage'}
    <DateInput label={L.marriage} value={form.marriage_date} onchange={(v) => setDate('marriage_date', v)} />
    <label>{L.marriagePlace}<input bind:value={form.marriage_place} /></label>
  {/if}
  <DateInput label={L.end} value={form.end_date} onchange={(v) => setDate('end_date', v)} />

  <h3>{L.children}</h3>
  {#if form.children.length === 0}<p class="muted">{L.noChildren}</p>{/if}
  <ul class="children">
    {#each form.children as child (child.child_id)}
      <li>
        <span>{nameOf(child.child_id)}</span>
        <select bind:value={child.relation}>
          {#each Object.entries(RELATION_LABELS) as [key, text]}<option value={key}>{text}</option>{/each}
        </select>
        <button
          type="button"
          class="icon"
          aria-label={L.removeChild}
          onclick={() => (form.children = form.children.filter((c) => c.child_id !== child.child_id))}
        >×</button>
      </li>
    {/each}
  </ul>

  {#if error}<p class="error" role="alert">{error}</p>{/if}

  <div class="buttons">
    <button type="submit" disabled={busy || invalid.marriage_date || invalid.end_date}>{L.save}</button>
    <button type="button" class="danger" onclick={remove} disabled={busy}>{L.deleteFamily}</button>
  </div>
</form>

<style>
  .children { list-style: none; padding: 0; }
  .children li { display: flex; gap: 0.4rem; align-items: center; margin-bottom: 0.3rem; }
  .children span { flex: 1; }
  .children select { width: 8rem; }
</style>
```

- [ ] **Step 4: `frontend/src/components/Toolbar.svelte`**

```svelte
<script lang="ts">
  import { createBackup, exportGedcom } from '../lib/api/files';
  import { L } from '../lib/labels.de';

  interface Props {
    onnewperson: () => void;
    onfit: () => void;
    onerror: (message: string) => void;
  }
  let { onnewperson, onfit, onerror }: Props = $props();

  async function run(task: () => Promise<void>) {
    try {
      await task();
    } catch (e) {
      onerror(e instanceof Error ? e.message : String(e));
    }
  }
</script>

<header class="toolbar">
  <h1>{L.appTitle}</h1>
  <div class="actions">
    <button onclick={onnewperson}>{L.newPerson}</button>
    <button onclick={onfit}>{L.fitView}</button>
    <button onclick={() => run(exportGedcom)}>{L.exportGedcom}</button>
    <button onclick={() => run(createBackup)}>{L.backup}</button>
  </div>
</header>

<style>
  .toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.5rem 1rem;
    background: var(--panel);
    border-bottom: 1px solid var(--card-stroke);
  }
  h1 { font-size: 1.2rem; margin: 0; color: var(--accent); }
  .actions { display: flex; gap: 0.5rem; flex-wrap: wrap; }
</style>
```

---

### Task 10: App zusammensetzen und im Browser prüfen

**Files:**
- Modify: `frontend/src/App.svelte` (ersetzen), `frontend/src/app.css` (Panel-Stile ergänzen)

- [ ] **Step 1: `frontend/src/App.svelte` ersetzen**

```svelte
<script lang="ts">
  import { onMount } from 'svelte';
  import FamilyForm from './components/FamilyForm.svelte';
  import PersonForm from './components/PersonForm.svelte';
  import Toolbar from './components/Toolbar.svelte';
  import TreeView from './components/TreeView.svelte';
  import { api } from './lib/api/client';
  import { L } from './lib/labels.de';
  import { computeLayout } from './lib/tree/layout';
  import type { Tree } from './lib/types';

  type Selection =
    | { kind: 'person'; id: number }
    | { kind: 'family'; id: number }
    | { kind: 'new' }
    | null;

  let tree = $state<Tree>({ persons: [], families: [] });
  let selection = $state<Selection>(null);
  let error = $state('');
  let loading = $state(true);
  let treeView = $state<ReturnType<typeof TreeView>>();

  const layout = $derived(computeLayout(tree));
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
      if (select !== undefined) selection = select === null ? null : { kind: 'person', id: select };
      error = '';
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    } finally {
      loading = false;
    }
  }

  onMount(async () => {
    await reload();
    treeView?.fit();
  });
</script>

<div class="app">
  <Toolbar
    onnewperson={() => (selection = { kind: 'new' })}
    onfit={() => treeView?.fit()}
    onerror={(message) => (error = message)}
  />

  {#if error}
    <div class="banner" role="alert">
      {error}
      <button class="icon" onclick={() => (error = '')} aria-label={L.close}>×</button>
    </div>
  {/if}

  <main>
    <section class="canvas">
      <TreeView
        bind:this={treeView}
        {tree}
        {layout}
        selectedPersonId={selection?.kind === 'person' ? selection.id : null}
        selectedFamilyId={selection?.kind === 'family' ? selection.id : null}
        onselectperson={(id) => (selection = { kind: 'person', id })}
        onselectfamily={(id) => (selection = { kind: 'family', id })}
      />
      {#if loading}
        <p class="hint">{L.loading}</p>
      {:else if tree.persons.length === 0 && selection === null}
        <p class="hint">{L.emptyTree}</p>
      {/if}
    </section>

    {#if selection?.kind === 'new'}
      <aside>
        <PersonForm person={null} {tree} onchanged={reload} onclose={() => (selection = null)} />
      </aside>
    {:else if selectedPerson}
      <aside>
        {#key selectedPerson}
          <PersonForm person={selectedPerson} {tree} onchanged={reload} onclose={() => (selection = null)} />
        {/key}
      </aside>
    {:else if selectedFamily}
      <aside>
        {#key selectedFamily}
          <FamilyForm
            family={selectedFamily}
            {tree}
            onsaved={() => reload()}
            ondeleted={() => reload(null)}
            onclose={() => (selection = null)}
          />
        {/key}
      </aside>
    {/if}
  </main>
</div>

<style>
  .app { display: flex; flex-direction: column; height: 100%; }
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
</style>
```

- [ ] **Step 2: Panel-Stile in `frontend/src/app.css` anhängen**

```css
.panel { padding: 1rem; }
.panel header { display: flex; justify-content: space-between; align-items: center; }
.panel h2 { font-size: 1.15rem; margin: 0; }
.panel h3 { font-size: 1rem; margin: 1.2rem 0 0.4rem; }
.panel label { display: block; font-size: 0.85rem; color: var(--muted); margin-bottom: 0.6rem; }
.panel label input, .panel label select, .panel label textarea { color: var(--text); margin-top: 0.15rem; }
.panel .buttons { display: flex; gap: 0.5rem; margin-top: 0.8rem; }
.panel .quick button { display: block; width: 100%; margin-bottom: 0.4rem; text-align: left; }
.panel .warnings { color: var(--warning); padding-left: 1.1rem; }
```

- [ ] **Step 3: Typprüfung und Tests**

Run: `npm run check` → Expected: 0 Fehler (Warnungen zur Barrierefreiheit prüfen, Fehler beheben)
Run: `npm test` → Expected: alle PASS

- [ ] **Step 4: Im Browser prüfen (Entwicklungsmodus)**

Terminal 1 (im Ordner `backend/`): `uv run python -m stammbaum.seed --reset` und dann
`uv run python -m stammbaum`
Terminal 2 (im Ordner `frontend/`): `npm run dev` → `http://localhost:5173` öffnen

Checkliste:
- Testfamilie erscheint, „Ansicht einpassen“ zeigt alle 20 Karten; Mausrad zoomt um den Zeiger,
  Ziehen verschiebt
- Klick auf Karl → Formular rechts mit seinen Daten; Name ändern, Speichern → Karte zeigt neuen Namen
- Datum „um“ + „1890“ speichern → Karte zeigt „* um 1890“; „31.02.1900“ → Fehlermeldung vom Backend
- Schnellaktion „Kind hinzufügen“ bei Karl → Auswahl zwischen beiden Ehen; neues Kind erscheint
  unter der gewählten Ehe und ist sofort ausgewählt
- Klick auf einen Knotenpunkt → Familienformular; Art auf „Partnerschaft“ → Heiratsfelder verschwinden
- Person löschen (Bestätigung) → Karte und Linien verschwinden
- „GEDCOM exportieren“ und „Sicherung erstellen“ laden je eine Datei herunter
- Neue, leere Datenbank (`--reset` mit leerer Seed-Datei ist nicht nötig – einfach alle löschen):
  Hinweistext „Noch keine Personen erfasst“ erscheint

- [ ] **Step 5: Commit (nach Freigabe)**

```bash
git add frontend
git commit -m "feat(frontend): Baumansicht, Formulare und Schnellaktionen"
```

---

## Chunk 4: Layout-Spike, Auslieferung, Abschluss

### Task 11: Layout-Spike – eigenes Layout vs. ELK.js (Entscheidung durch den Nutzer)

**Ziel:** Mit echten Augen vergleichen, ob das eigene Generationen-Layout reicht oder ELK.js
(etablierter Graph-Layouter) deutlich besser aussieht. `family-chart` wird nicht mehr betrachtet:
Es bringt eigene Darstellung und Interaktion mit und passt nicht zur getrennten
Layout-/Darstellungsschicht.

**Files:**
- Create: `frontend/src/lib/tree/elkLayout.ts`
- Modify (vorübergehend): `frontend/src/App.svelte`

- [ ] **Step 1: ELK installieren** – Run: `npm install elkjs`

- [ ] **Step 2: `frontend/src/lib/tree/elkLayout.ts`**

```ts
// Spike: Layout mit ELK.js. Personen und Familien-Knotenpunkte sind Knoten eines Graphen,
// ELK ordnet sie in Ebenen von oben nach unten an.
import ELK from 'elkjs/lib/elk.bundled.js';
import type { Tree } from '../types';
import { CARD_H, CARD_W, EMPTY_LAYOUT, MARGIN, type Layout, type PersonNode } from './layout';

const JUNCTION = 8;

export async function elkLayout(tree: Tree): Promise<Layout> {
  if (tree.persons.length === 0) return EMPTY_LAYOUT;
  const edges: { id: string; sources: string[]; targets: string[] }[] = [];
  for (const family of tree.families) {
    for (const partnerId of [family.partner1_id, family.partner2_id]) {
      if (partnerId !== null) {
        edges.push({ id: `f${family.id}p${partnerId}`, sources: [`p${partnerId}`], targets: [`f${family.id}`] });
      }
    }
    for (const { child_id } of family.children) {
      edges.push({ id: `f${family.id}c${child_id}`, sources: [`f${family.id}`], targets: [`p${child_id}`] });
    }
  }
  const graph = await new ELK().layout({
    id: 'root',
    layoutOptions: {
      'elk.algorithm': 'layered',
      'elk.direction': 'DOWN',
      'elk.spacing.nodeNode': '30',
      'elk.layered.spacing.nodeNodeBetweenLayers': '40',
      'elk.padding': `[top=${MARGIN},left=${MARGIN},bottom=${MARGIN},right=${MARGIN}]`,
    },
    children: [
      ...tree.persons.map((p) => ({ id: `p${p.id}`, width: CARD_W, height: CARD_H })),
      ...tree.families.map((f) => ({ id: `f${f.id}`, width: JUNCTION, height: JUNCTION })),
    ],
    edges,
  });

  const persons: PersonNode[] = [];
  const families: Layout['families'] = [];
  for (const node of graph.children ?? []) {
    const id = Number(node.id.slice(1));
    if (node.id.startsWith('p')) persons.push({ id, x: node.x ?? 0, y: node.y ?? 0, generation: 0 });
    else families.push({ id, x: (node.x ?? 0) + JUNCTION / 2, y: (node.y ?? 0) + JUNCTION / 2 });
  }
  const levels = [...new Set(persons.map((p) => p.y))].sort((a, b) => a - b);
  for (const p of persons) p.generation = levels.indexOf(p.y);
  return { persons, families, width: graph.width ?? 0, height: graph.height ?? 0 };
}
```

- [ ] **Step 3: Vorübergehenden Umschalter in `App.svelte` einbauen**

Import ergänzen: `import { elkLayout } from './lib/tree/elkLayout';` sowie `EMPTY_LAYOUT` und
`type Layout` aus `./lib/tree/layout`. Die Zeile `const layout = $derived(computeLayout(tree));`
ersetzen durch:

```ts
  // SPIKE – nach der Entscheidung wieder entfernen.
  let engine = $state<'own' | 'elk'>('own');
  let layout = $state<Layout>(EMPTY_LAYOUT);
  $effect(() => {
    const current = tree;
    Promise.resolve(engine === 'elk' ? elkLayout(current) : computeLayout(current)).then(
      (result) => (layout = result),
    );
  });
```

und in der Vorlage direkt unter `<Toolbar … />` einfügen:

```svelte
  <label class="spike">
    Layout (Spike):
    <select bind:value={engine}>
      <option value="own">Eigenes Generationen-Layout</option>
      <option value="elk">ELK.js</option>
    </select>
  </label>
```

- [ ] **Step 4: Vergleich im Browser mit der Testfamilie** (wie Task 10, Step 4) – Kriterien:
1. Ehepaare nebeneinander? Karl zwischen Rosa und Hedwig?
2. Halbgeschwister (Peter vs. Thomas/Ursula) klar zuzuordnen?
3. Generationen auf einer Höhe (Rosa/Sabine eingeheiratet)?
4. Linienkreuzungen und Breite
5. Stabilität: Kind bei Ursula hinzufügen – springt das restliche Bild?

Screenshots beider Varianten dem Nutzer zeigen. **Der Nutzer entscheidet.**

- [ ] **Step 5: Entscheidung umsetzen**

- Variante behalten → Umschalter aus `App.svelte` entfernen (zurück zu `$derived(...)` bzw. bei
  ELK: `$effect` ohne `engine`), verworfene Datei löschen; bei „eigenes Layout“ zusätzlich
  `npm uninstall elkjs`.
- Ergebnis mit Begründung in `docs/design.md`, Abschnitt 6 „Darstellung“, festhalten
  (Risiko-Absatz zum Layout durch die Entscheidung ersetzen).
- `npm test` und `npm run check` → grün.

- [ ] **Step 6: Commit (nach Freigabe)**

```bash
git add frontend docs/design.md
git commit -m "feat(frontend): Layout-Entscheidung nach Spike"
```

---

### Task 12: Gebautes Frontend vom Backend ausliefern

**Files:**
- Modify: `backend/stammbaum/config.py`, `backend/stammbaum/main.py`
- Test: `backend/tests/test_frontend_serving.py`

- [ ] **Step 1: Failing Test** – `backend/tests/test_frontend_serving.py`

```python
from fastapi.testclient import TestClient

from stammbaum.config import Settings
from stammbaum.main import create_app


def test_serves_built_frontend(tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<h1>Stammbaum</h1>", encoding="utf-8")
    app = create_app(Settings(data_dir=tmp_path / "data", frontend_dir=dist))
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        assert "Stammbaum" in client.get("/").text
        assert client.get("/api/health").json() == {"status": "ok"}  # API hat Vorrang
    app.state.engine.dispose()


def test_without_built_frontend_root_is_404(client):
    assert client.get("/").status_code == 404
```

- [ ] **Step 2: Test laufen lassen** (im Ordner `backend/`) – Run: `uv run pytest tests/test_frontend_serving.py -v`
Expected: FAIL (`TypeError: … unexpected keyword argument 'frontend_dir'`)

- [ ] **Step 3: `backend/stammbaum/config.py` erweitern**

Nach `DEFAULT_DATA_DIR = …` ergänzen:

```python
DEFAULT_FRONTEND_DIR = PROJECT_ROOT / "frontend" / "dist"
```

In `Settings` nach `data_dir: Path` ergänzen:

```python
    frontend_dir: Path | None = None  # gebautes Frontend (npm run build); None = keins
```

`load_settings()` ersetzen:

```python
def load_settings() -> Settings:
    """Datenverzeichnis aus STAMMBAUM_DATA_DIR, sonst <Projekt>/data."""
    return Settings(
        data_dir=Path(os.environ.get("STAMMBAUM_DATA_DIR", DEFAULT_DATA_DIR)),
        frontend_dir=DEFAULT_FRONTEND_DIR,
    )
```

- [ ] **Step 4: `backend/stammbaum/main.py` erweitern**

Import ergänzen: `from fastapi.staticfiles import StaticFiles`
Direkt vor `return app` einfügen:

```python
    if settings.frontend_dir is not None and settings.frontend_dir.is_dir():
        # Zuletzt einbinden: /api/... hat Vorrang vor den statischen Dateien.
        app.mount("/", StaticFiles(directory=settings.frontend_dir, html=True), name="frontend")
```

- [ ] **Step 5: Tests laufen lassen** – Run: `uv run pytest -v` → Expected: alle PASS

- [ ] **Step 6: Ende-zu-Ende ohne Entwicklungsserver**

Run (in `frontend/`): `npm run build`
Run (in `backend/`): `uv run python -m stammbaum` → `http://127.0.0.1:8000` öffnen → App
erscheint, Bearbeiten funktioniert (Checkliste aus Task 10 stichprobenartig).

- [ ] **Step 7: README ergänzen** – Abschnitt „Entwicklung“ ersetzen durch:

```markdown
## Entwicklung

Voraussetzungen: [uv](https://docs.astral.sh/uv/) und Node.js (LTS) mit npm

    # Backend
    cd backend
    uv sync                              # Abhängigkeiten installieren
    uv run pytest                        # Tests
    uv run python -m stammbaum.seed      # Testdaten laden
    uv run python -m stammbaum           # Server starten → http://127.0.0.1:8000

    # Frontend (zweites Terminal)
    cd frontend
    npm install
    npm test                             # Tests
    npm run dev                          # Entwicklungsserver → http://localhost:5173
    npm run build                        # danach liefert der Backend-Server die App selbst aus
```

- [ ] **Step 8: Commit (nach Freigabe)**

```bash
git add backend README.md
git commit -m "feat: Backend liefert das gebaute Frontend aus"
```

---

### Task 13: Abschluss

**Files:**
- Modify: `ROADMAP.md`, `docs/design.md`

- [ ] **Step 1: Alle Prüfungen**

Run (in `frontend/`): `npm test` und `npm run check` und `npm run build` → grün
Run (in `backend/`): `uv run pytest` und `uv run ruff check .` → grün

- [ ] **Step 2: `ROADMAP.md` aktualisieren**

Phase 0: „Projektstruktur“ und „Frontend-Setup“ abhaken.
Phase 1: Layout-Spike (mit Ergebnis), Baumansicht, Klick-zum-Bearbeiten, Personenformular mit
Schnellaktionen abhaken; bei GEDCOM-Export und Datensicherung den Zusatz „Button folgt“ entfernen.
Neu in Phase 2 aufnehmen: „Familienknoten frei positionierbar / Layout-Feinschliff“, falls der
Spike Schwächen gezeigt hat.

- [ ] **Step 3: `docs/design.md`** – in Abschnitt 3 bei „Datenfluss“ ergänzen:
„Die Zeichenfläche erhält nur ein `Layout` (Positionen); der Layout-Algorithmus ist austauschbar.“

- [ ] **Step 4: Commit (nach Freigabe)**

```bash
git add ROADMAP.md docs/design.md
git commit -m "docs: Roadmap nach Abschluss von Plan 2 aktualisiert"
```

---

## Ausblick (nach Plan 2)

Phase 2 laut Roadmap: Fotos, Zweige ein-/ausklappen, Suche, editierbare Farben (die CSS-Variablen
sind dafür vorbereitet), weitere Darstellungsarten (über die Layout-Schnittstelle),
pywebview-Fenster zum Ausprobieren. Offen aus Plan 1: Wechsel `httpx` → `httpx2` (Entscheidung
des Nutzers).
