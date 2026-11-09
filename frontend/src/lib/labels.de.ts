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
