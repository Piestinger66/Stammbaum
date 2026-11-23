import { afterEach, describe, expect, it, vi } from 'vitest';
import { confirmLeave, hasUnsaved, trackUnsaved } from './unsaved';

describe('unsaved', () => {
  const stops: (() => void)[] = [];
  const track = (check: () => boolean) => stops.push(trackUnsaved(check));
  afterEach(() => stops.splice(0).forEach((stop) => stop()));

  it('ohne angemeldete Prüfung ist nichts ungespeichert', () => {
    expect(hasUnsaved()).toBe(false);
    const ask = vi.fn(() => false);
    expect(confirmLeave(ask)).toBe(true);
    expect(ask).not.toHaveBeenCalled();
  });

  it('fragt nur, wenn eine Prüfung anschlägt', () => {
    let dirty = false;
    track(() => false);
    track(() => dirty);
    const ask = vi.fn(() => false);
    expect(confirmLeave(ask)).toBe(true);
    dirty = true;
    expect(confirmLeave(ask)).toBe(false);
    expect(ask).toHaveBeenCalledTimes(1);
    expect(confirmLeave(() => true)).toBe(true);
  });

  it('nach dem Abmelden zählt die Prüfung nicht mehr', () => {
    const stop = trackUnsaved(() => true);
    expect(hasUnsaved()).toBe(true);
    stop();
    expect(hasUnsaved()).toBe(false);
  });
});
