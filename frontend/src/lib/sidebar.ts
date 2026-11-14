// Seitenleiste ein- oder ausgeklappt (Wunschliste 5) – merkt sich der Browser, nur eine
// Bequemlichkeit: Ist der Speicher gesperrt (privates Fenster), startet sie ausgeklappt.
export const SIDEBAR_KEY = 'stammbaum.sidebar';

type Store = Pick<Storage, 'getItem' | 'setItem'>;

function defaultStore(): Store | null {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

export function loadCollapsed(store: Store | null = defaultStore()): boolean {
  try {
    return store?.getItem(SIDEBAR_KEY) === 'collapsed';
  } catch {
    return false;
  }
}

export function saveCollapsed(collapsed: boolean, store: Store | null = defaultStore()): void {
  try {
    store?.setItem(SIDEBAR_KEY, collapsed ? 'collapsed' : 'expanded');
  } catch {
    // gesperrt – dann eben nicht
  }
}
