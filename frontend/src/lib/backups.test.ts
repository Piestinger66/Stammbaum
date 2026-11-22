import { describe, expect, it } from 'vitest';
import { backupDate, formatSize, personsLabel, reasonLabel } from './backups';
import { L } from './labels.de';

describe('Anzeige einer Sicherung', () => {
  it('Datum und Uhrzeit wie im Dateinamen – ohne Zeitzonen-Verschiebung', () => {
    expect(backupDate('2026-11-12T17:49:05')).toBe('12.11.2026 17:49');
    expect(backupDate('2026-01-02T03:04:00')).toBe('02.01.2026 03:04');
  });

  it('Anlass verständlich', () => {
    expect(reasonLabel(null)).toBe(L.backupReasons.manual);
    expect(reasonLabel('vor-loeschen')).toBe(L.backupReasons['vor-loeschen']);
    expect(reasonLabel('vor-wiederherstellen')).toBe(L.backupReasons['vor-wiederherstellen']);
    expect(reasonLabel('vor-zuruecksetzen')).toBe(L.backupReasons['vor-zuruecksetzen']);
    expect(reasonLabel('vor-update')).toBe(L.backupReasons['vor-update']);
    // Anlässe aus Plan 10/11 und der Reparatur vom 2026-11-13
    expect(reasonLabel('vor-umzug')).toBe('vor dem Umzug in den Baumordner');
    expect(reasonLabel('vor-testfamilie')).toBe('vor dem Laden der Testfamilie');
    expect(reasonLabel('vor-reparatur')).toBe('vor einer Reparatur');
    expect(reasonLabel('etwas-neues')).toBe('etwas neues'); // unbekannt: lesbar statt leer
  });

  it('Größe in KB oder MB mit deutschem Komma', () => {
    expect(formatSize(3_314_064)).toBe('3,2 MB');
    expect(formatSize(850 * 1024)).toBe('850 KB');
    expect(formatSize(500)).toBe('1 KB');
  });

  it('Personenzahl oder Hinweis auf Beschädigung', () => {
    expect(personsLabel(1)).toBe('1 Person');
    expect(personsLabel(22)).toBe('22 Personen');
    expect(personsLabel(null)).toBe(L.backupDamaged);
  });
});
