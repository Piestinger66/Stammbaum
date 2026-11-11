import { describe, expect, it } from 'vitest';
import { createHistory } from './history';

const step = (from: number, to: number) => ({ before: from, after: to });

describe('createHistory', () => {
  it('liefert rückwärts "before" und vorwärts "after"', () => {
    const history = createHistory<number>();
    history.push(step(1, 2));
    history.push(step(2, 3));
    expect(history.undo()).toBe(2);
    expect(history.undo()).toBe(1);
    expect(history.undo()).toBeNull();
    expect(history.redo()).toBe(2);
    expect(history.redo()).toBe(3);
    expect(history.redo()).toBeNull();
  });

  it('verwirft die Wiederholen-Liste bei einem neuen Schritt', () => {
    const history = createHistory<number>();
    history.push(step(1, 2));
    history.undo();
    history.push(step(1, 5));
    expect(history.redo()).toBeNull();
    expect(history.undo()).toBe(1);
  });

  it('meldet, ob etwas rückgängig zu machen ist, und lässt sich leeren', () => {
    const history = createHistory<number>();
    expect(history.canUndo()).toBe(false);
    history.push(step(1, 2));
    expect(history.canUndo()).toBe(true);
    expect(history.canRedo()).toBe(false);
    history.undo();
    expect(history.canRedo()).toBe(true);
    history.clear();
    expect(history.canUndo()).toBe(false);
    expect(history.canRedo()).toBe(false);
  });

  it('behält höchstens die letzten Schritte', () => {
    const history = createHistory<number>(3);
    for (let i = 0; i < 5; i++) history.push(step(i, i + 1));
    expect(history.undo()).toBe(4);
    expect(history.undo()).toBe(3);
    expect(history.undo()).toBe(2);
    expect(history.undo()).toBeNull();
  });
});
