// Eingeklappte Zweige im Browser merken (localStorage). Bewusst nur eine Bequemlichkeit:
// Ist der Speicher gesperrt (privates Fenster) oder der Inhalt kaputt, startet die App
// einfach mit allem ausgeklappt. Phase 3 übernimmt das in gespeicherte Ansichten (DB).
import { EMPTY_COLLAPSE, type CollapseState } from './tree/collapse';

export const STORAGE_KEY = 'stammbaum.collapsed';

const isIdList = (value: unknown): value is number[] =>
  Array.isArray(value) && value.every((v) => Number.isInteger(v));

export function loadCollapse(storage: Pick<Storage, 'getItem'> | undefined): CollapseState {
  try {
    const raw = storage?.getItem(STORAGE_KEY);
    if (!raw) return EMPTY_COLLAPSE;
    const data = JSON.parse(raw) as Partial<CollapseState>;
    if (!isIdList(data.up) || !isIdList(data.down)) return EMPTY_COLLAPSE;
    const order = Array.isArray(data.order)
      ? data.order.filter((k): k is string => typeof k === 'string')
      : [];
    return { up: data.up, down: data.down, order };
  } catch {
    return EMPTY_COLLAPSE;
  }
}

export function saveCollapse(storage: Pick<Storage, 'setItem'> | undefined, state: CollapseState) {
  try {
    storage?.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    // Speicher voll oder gesperrt – dann eben nur für diese Sitzung.
  }
}

/** localStorage, falls der Zugriff erlaubt ist (der Zugriff selbst kann schon werfen). */
export function browserStorage(): Storage | undefined {
  try {
    return window.localStorage;
  } catch {
    return undefined;
  }
}
