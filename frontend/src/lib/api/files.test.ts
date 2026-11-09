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
