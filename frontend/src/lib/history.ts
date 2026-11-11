// Rückgängig/Wiederholen (Strg+Z / Strg+Y) für Änderungen an der Anordnung – nur für die
// laufende Sitzung. Ein Schritt merkt sich den Zustand davor und danach (bei Positionen: nur
// die betroffenen Karten).

export interface Step<T> {
  before: T;
  after: T;
}

export function createHistory<T>(limit = 100) {
  let done: Step<T>[] = [];
  let undone: Step<T>[] = [];

  return {
    push(step: Step<T>) {
      done.push(step);
      if (done.length > limit) done.shift();
      undone = [];
    },
    /** Zustand, der wiederherzustellen ist – oder null, wenn nichts mehr da ist. */
    undo(): T | null {
      const step = done.pop();
      if (!step) return null;
      undone.push(step);
      return step.before;
    },
    redo(): T | null {
      const step = undone.pop();
      if (!step) return null;
      done.push(step);
      return step.after;
    },
    canUndo: () => done.length > 0,
    canRedo: () => undone.length > 0,
    clear() {
      done = [];
      undone = [];
    },
  };
}
