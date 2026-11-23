// Schutz vor stillem Verlust ungespeicherter Eingaben. Formulare und Belegliste melden hier
// eine Prüffunktion an; die App fragt vor jedem Wechsel der Seitenleiste nach.
import { L } from './labels.de';

type Check = () => boolean;
const checks = new Set<Check>();

/** Prüffunktion anmelden – liefert die Abmeldung (passt als Rückgabe von $effect). */
export function trackUnsaved(check: Check): () => void {
  checks.add(check);
  return () => {
    checks.delete(check);
  };
}

export const hasUnsaved = (): boolean => [...checks].some((check) => check());

/** true = verlassen erlaubt (nichts ungespeichert oder Nutzer will verwerfen). */
export function confirmLeave(ask: (message: string) => boolean = (m) => confirm(m)): boolean {
  return !hasUnsaved() || ask(L.confirmDiscardUnsaved);
}
