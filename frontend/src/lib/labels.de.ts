// Alle Oberflächentexte an einer Stelle (Entscheidung in docs/design.md, Abschnitt "Sprache").
import type { ColorSlot, StyleId } from './theme/styles';
import type { ChildRelation, FamilyKind, Qualifier, Sex } from './types';

export const STYLE_LABELS: Record<StyleId, string> = {
  classic: 'Klassisch',
  branches: 'Baum mit Ästen',
};

export const COLOR_LABELS: Record<ColorSlot, string> = {
  background: 'Hintergrund',
  card: 'Karte',
  cardMale: 'Karte männlich',
  cardFemale: 'Karte weiblich',
  cardStroke: 'Kartenrahmen',
  edge: 'Linien',
  selected: 'Markierung',
  text: 'Schrift',
};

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

export const FACT_LABELS = {
  general: 'Person allgemein',
  name: 'Name',
  birth: 'Geburt',
  death: 'Tod',
  occupation: 'Beruf',
} as const;

export const FAMILY_FACT_LABELS = {
  general: 'Familie allgemein',
  marriage: 'Heirat',
  end: 'Ende',
} as const;

export const L = {
  appTitle: 'Ahnengrün',
  loading: 'Lade Stammbaum …',
  emptyTree: 'Noch keine Personen erfasst. Lege mit „Neue Person“ die erste an.',
  newPerson: 'Neue Person',
  fitView: 'Alles zeigen',
  fitViewHint: 'Zoom und Ausschnitt so einstellen, dass alle sichtbaren Karten ins Fenster passen',
  exportGedcom: 'GEDCOM exportieren …',
  gedcomTitle: 'GEDCOM exportieren',
  gedcomHint:
    'Speichert den Stammbaum im Austauschformat GEDCOM – für andere Ahnenprogramme oder Online-Plattformen.',
  // Plan 16: Format und Fotos
  gedcomFormat: 'Format',
  gedcomVersion551: '5.5.1 – von fast allen Programmen lesbar',
  gedcomVersion70: '7.0 – aktueller Standard',
  gedcomFormatHint:
    '5.5.1 lesen fast alle Programme. 7.0 ist der neue Standard, aber noch nicht überall unterstützt.',
  gedcomPhotos: 'Fotos mitgeben',
  gedcomPhotosHint: (version: '5.5.1' | '7.0') =>
    version === '7.0'
      ? 'Ergibt eine GEDZIP-Datei (.gdz) mit GEDCOM-Datei und Fotos.'
      : 'Ergibt ein ZIP-Archiv (.zip) mit GEDCOM-Datei und Ordner „photos“.',
  gedcomPhotoCount: (count: number) =>
    `${count} ${count === 1 ? 'Foto' : 'Fotos'} mitgegeben.`,
  gedcomAnonymize: 'Lebende Personen anonymisieren',
  gedcomLivingCount: (living: number, total: number) =>
    `${living} von ${total} ${total === 1 ? 'Person gilt' : 'Personen gelten'} als lebend.`,
  gedcomAnonymizeHint:
    'Bei Lebenden fallen Vorname, Geburtsname, Titel, Daten, Orte, Beruf, Notizen und Foto weg. Nachname, Geschlecht und Verbindungen bleiben, damit der Baum zusammenhängt. Heirats- und Scheidungsdaten fehlen, wenn ein Partner lebt.',
  gedcomCompleteHint:
    'Achtung: Die Datei enthält alle Angaben – auch die lebender Personen. Nur für eigene Zwecke verwenden.',
  gedcomExportButton: 'Exportieren',
  backup: 'Sicherung erstellen',
  restore: 'Wiederherstellen …',
  // Seitenleiste (Wunschliste 5)
  groupEdit: 'Bearbeiten',
  groupView: 'Ansicht',
  groupExport: 'Export und Sicherung',
  sidebar: 'Seitenleiste',
  sidebarCollapse: 'Leiste einklappen',
  sidebarExpand: 'Leiste ausklappen',
  restoreTitle: 'Sicherung wiederherstellen',
  restoreHint:
    'Stellt den Stand einer Sicherung wieder her. Der aktuelle Stand wird vorher automatisch gesichert – so kannst du jederzeit zurück.',
  restoreEmpty: 'Noch keine Sicherungen vorhanden.',
  restoreButton: 'Wiederherstellen',
  restoreOtherFile: 'Andere Datei wählen …',
  restoreOtherFileHint: 'z. B. eine Sicherung vom USB-Stick oder aus der Cloud (ZIP)',
  restoreRunning: 'Wird wiederhergestellt …',
  confirmRestore: (date: string) =>
    `Stand vom ${date} wiederherstellen?

Alles, was seitdem geändert wurde, geht verloren. Der aktuelle Stand wird vorher gesichert, damit du zurück kannst.`,
  confirmRestoreFile: (file: string) =>
    `Sicherung „${file}“ wiederherstellen?

Der jetzige Stand wird dabei ersetzt. Er wird vorher gesichert, damit du zurück kannst.`,
  restoreDone: (safety: string) =>
    `Wiederhergestellt. Der vorherige Stand liegt als „${safety}“ in data/backups. Die Ansicht wird neu geladen.`,
  confirmDeleteBackup: (date: string, reason: string) =>
    `Sicherung vom ${date} (${reason}) endgültig löschen? Das lässt sich nicht rückgängig machen.`,
  backupDamaged: 'beschädigt',
  backupReasons: {
    manual: 'von Hand erstellt',
    'vor-loeschen': 'vor dem Löschen',
    'vor-wiederherstellen': 'vor dem Wiederherstellen',
    'vor-update': 'vor dem Programm-Update',
    'vor-zusammenfuehren': 'vor dem Zusammenführen von Orten',
    'vor-zuruecksetzen': 'vor dem Zurücksetzen',
    'vor-umzug': 'vor dem Umzug in den Baumordner',
    'vor-testfamilie': 'vor dem Laden der Testfamilie',
    'vor-reparatur': 'vor einer Reparatur',
  },
  exportImage: 'Bild exportieren …',
  background: 'Hintergrundbild (diese Ansicht)',
  backgroundHint: 'Wird automatisch so groß, dass es alle Karten abdeckt. JPEG, PNG oder WebP.',
  backgroundArea: (w: number, h: number, ratio: string) =>
    `Fläche dieser Ansicht: ${w.toLocaleString('de-DE')} × ${h.toLocaleString('de-DE')} Pixel, Seitenverhältnis ${ratio}. ` +
    'Ein Bild in diesem Format wird kaum beschnitten. Mehr als 4.096 Pixel an der längeren Seite bringen nichts – größere Bilder werden verkleinert.',
  backgroundChoose: 'Bild wählen …',
  backgroundReplace: 'Anderes Bild …',
  backgroundRemove: 'Entfernen',
  backgroundOpacity: 'Deckkraft',
  backgroundShow: 'Hintergrundbild anzeigen',
  backgroundShowHint:
    'Nur vorübergehend: gilt für alle Ansichten, bis die Seite neu geladen oder das Programm neu gestartet wird. Ein ausgeblendetes Bild fehlt auch im Bildexport.',
  confirmRemoveBackground: 'Hintergrundbild dieser Ansicht entfernen?',
  groupTitle: (n: number) => `${n} Karten markiert`,
  groupClear: 'Markierung aufheben',
  groupAlign: 'Ausrichten',
  alignModes: {
    left: 'Links', hcenter: 'Mitte', right: 'Rechts', top: 'Oben', vcenter: 'Mitte', bottom: 'Unten',
  } as Record<string, string>,
  groupDistribute: 'Gleichmäßig verteilen',
  groupColor: 'Kartenfarbe (Rand)',
  groupColorCustom: 'Eigene:',
  groupColorRemove: 'Farbe entfernen',
  groupDelete: 'Markierte Personen löschen …',
  confirmDeleteGroup: (count: number, names: string) =>
    `Diese ${count} Personen endgültig löschen – aus allen Ansichten?

${names}

Vorher wird automatisch eine Sicherung angelegt.`,
  groupDeleted: (count: number, backup: string) => `${count} Personen gelöscht. Sicherung: „${backup}“ in data/backups.`,
  distributeX: 'Waagerecht',
  distributeY: 'Senkrecht',
  groupHint:
    'Gilt nur für diese Ansicht. Strg+Z nimmt Ausrichten/Verteilen zurück, eine Farbe entfernst du mit „Farbe entfernen“. Esc hebt die Markierung auf.',
  exportImageHint: 'Ganze Ansicht als Bild speichern (ohne Hervorhebung und Schalter)',
  close: 'Schließen',
  confirmDiscardUnsaved:
    'Es gibt ungespeicherte Änderungen (Formular oder Beleg). Verwerfen und fortfahren?',
  viewFull: 'Klicken für Originalgröße',
  viewFit: 'Klicken zum Einpassen ins Fenster',
  save: 'Speichern',
  delete: 'Löschen',
  confirmDeletePerson: (name: string) =>
    `${name} wirklich löschen – aus allen Ansichten?

Vorher wird automatisch eine Sicherung angelegt.`,
  personDeleted: (name: string, backup: string) =>
    `${name} gelöscht. Sicherung: „${backup}“ in data/backups.`,
  givenNames: 'Vorname(n)',
  surname: 'Nachname',
  birthName: 'Geburtsname',
  title: 'Titel',
  sex: 'Geschlecht',
  birth: 'Geburt',
  birthPlace: 'Geburtsort',
  death: 'Tod',
  deceased: 'verstorben',
  deceasedFromDate: 'Ergibt sich aus dem Sterbedatum',
  deathPlace: 'Sterbeort',
  placeSuggestions: 'Vorschläge aus dem Ortsverzeichnis',
  placeNew: 'Neuer Ort – wird beim Speichern im Ortsverzeichnis angelegt',
  placeExisting: (name: string) => `Vorhandener Ort „${name}“`,
  placeUses: (n: number) => (n === 1 ? '1 Verwendung' : `${n} Verwendungen`),
  occupation: 'Beruf',
  notes: 'Anmerkungen',
  quickActions: 'Schnellaktionen',
  addPartner: 'Partner/in hinzufügen',
  addChild: 'Kind hinzufügen',
  addParent: 'Elternteil hinzufügen',
  childOf: 'Kind aus Verbindung',
  quickActionHint: 'Schnellaktionen nutzen den gespeicherten Stand.',
  connectIntoFamily: (children: string) => `In die Familie mit ${children} eintragen`,
  connectIntoChildless: 'In die bestehende Verbindung (ohne Kinder) eintragen',
  connectNewFamily: 'Neue, eigene Verbindung',
  quickPartner: 'Partner/in',
  quickChild: 'Kind',
  quickParent: 'Elternteil',
  quickNew: '+ Neue Person',
  chooseExisting: 'Bestehende wählen …',
  chooseExistingHint: 'Person suchen, die verbunden werden soll …',
  connectTitle: {
    partner: (name: string) => `${name} als Partner/in verbinden`,
    child: (name: string) => `${name} als Kind verbinden`,
    parent: (name: string) => `${name} als Elternteil verbinden`,
  },
  connectChildRelation: 'Art',
  connectChildAlone: (name: string) => `Neue Familie mit ${name} als einzigem Elternteil`,
  connectHasBirthParents: (name: string, parents: string) =>
    `${name} hat bereits leibliche Eltern: ${parents}.`,
  connectApply: 'Übernehmen',
  connectAsParentNext: (other: string) => `Als Elternteil neben ${other} eintragen`,
  connectAsChildOf: (parents: string) => `Als Kind von ${parents} eintragen`,
  connectOnlyParent: (parent: string) => `Nur ${parent} als Elternteil (neue Verbindung)`,
  family: 'Familie',
  kind: 'Art der Verbindung',
  marriage: 'Heirat',
  marriagePlace: 'Heiratsort',
  end: 'Ende (z. B. Scheidung, Trennung)',
  endShort: 'Ende',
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
  photo: 'Foto',
  photoAlt: (name: string) => `Foto von ${name}`,
  choosePhoto: 'Foto wählen …',
  replacePhoto: 'Anderes Foto …',
  removePhoto: 'Foto entfernen',
  confirmRemovePhoto: 'Foto wirklich entfernen?',
  photoTooLarge: 'Das Bild ist zu groß (höchstens 20 MB).',
  photoAfterSave: 'Ein Foto kann nach dem ersten Speichern hinzugefügt werden.',
  photoSaveFirst: 'Bitte zuerst die Änderungen speichern.',
  chooseCrop: 'Ausschnitt wählen …',
  cropHint: 'Rahmen verschieben (Maus oder Pfeiltasten), Größe mit Mausrad, +/− oder Regler.',
  cropFrame: 'Bildausschnitt',
  cropSize: 'Größe',
  cropPreview: 'Vorschau',
  cropSave: 'Ausschnitt übernehmen',
  cancel: 'Abbrechen',
  collapseAncestors: 'Vorfahren ausblenden',
  expandAncestors: (n: number) => `Vorfahren einblenden (${n} verborgen)`,
  collapseDescendants: 'Nachkommen ausblenden',
  expandDescendants: (n: number) => `Nachkommen einblenden (${n} verborgen)`,
  expandAll: 'Alle Zweige einblenden',
  search: 'Person suchen',
  searchPlaceholder: 'Person suchen … (Strg+F)',
  noResults: 'Keine Treffer',
  savedAs: (name: string) => `Gespeichert als „${name}“.`,
  appearance: 'Darstellung',
  colors: 'Farben',
  colorCustom: 'angepasst',
  resetColors: 'Auf Standard zurücksetzen',
  appearanceHint: 'Farben gelten je Darstellung und werden sofort gespeichert.',
  appearanceViewHint: 'Die Darstellung gilt für die aktuelle Ansicht.',
  view: 'Ansicht',
  views: 'Ansichten',
  viewsHint:
    'Jede Ansicht hat eigene Kartenpositionen, eingeklappte Zweige und eine eigene Darstellung.',
  viewName: 'Name der Ansicht',
  newView: 'Neue Ansicht',
  newViewName: 'Neue Ansicht',
  copyView: 'Duplizieren',
  copyName: (name: string) => `${name} (Kopie)`,
  deleteView: 'Löschen',
  confirmDeleteView: (name: string) =>
    `Ansicht „${name}“ löschen? Ihre Anordnung geht verloren, die Personen bleiben erhalten.`,
  current: 'aktuell',
  freeText: 'Text',
  addText: 'Text hinzufügen',
  freeTextContent: 'Text (mehrzeilig möglich)',
  textSize: 'Größe',
  textSizes: { small: 'Klein', medium: 'Mittel', large: 'Groß' },
  textAlign: 'Ausrichtung',
  textAligns: { left: 'Links', center: 'Mitte', right: 'Rechts' },
  bold: 'Fett',
  italic: 'Kursiv',
  framed: 'Rahmen mit Hintergrund',
  ownColor: 'Eigene Farbe',
  freeTextHint: 'Verschieben durch Ziehen. Der Text gehört nur zu dieser Ansicht.',
  deleteText: 'Text löschen',
  confirmDeleteText: 'Diesen Text löschen?',
  rearrange: 'Neu anordnen',
  rearrangeHint: 'Alle Karten automatisch anordnen (rückgängig mit Strg+Z)',
  // Mehrere Stammbäume (Plan 10)
  treeMenu: 'Stammbaum wechseln oder verwalten',
  treeNew: 'Neuer Stammbaum …',
  treeFromBackup: 'Aus Sicherung anlegen …',
  treeRename: 'Umbenennen …',
  treeDelete: 'Stammbaum löschen …',
  treeNameLabel: 'Name des Stammbaums',
  treeNameEmpty: 'Bitte einen Namen eingeben.',
  treeNameTooLong: 'Der Name darf höchstens 60 Zeichen lang sein.',
  treeNameTaken: (name: string) => `Einen Stammbaum „${name}“ gibt es schon.`,
  treeNewTitle: 'Neuer Stammbaum',
  treeNewHint: 'Legt einen leeren Stammbaum an und öffnet ihn. Ihre anderen Stammbäume bleiben unverändert.',
  treeNewButton: 'Anlegen und öffnen',
  treeBackupTitle: 'Stammbaum aus Sicherung anlegen',
  treeBackupHint:
    'Legt aus einer Sicherungsdatei (ZIP) einen neuen Stammbaum an – z. B. um einen gelöschten Stammbaum zurückzuholen oder einen Stammbaum zu kopieren. Kein bestehender Stammbaum wird verändert.',
  treeBackupFile: 'Sicherungsdatei (ZIP)',
  treeBackupButton: 'Anlegen und öffnen',
  treeBackupNoFile: 'Bitte eine Sicherungsdatei wählen.',
  chooseFile: 'Datei wählen …',
  noFileChosen: 'keine Datei gewählt',
  // GEDCOM-Import (Plan 12)
  treeFromGedcom: 'Aus GEDCOM-Datei anlegen …',
  treeGedcomTitle: 'Stammbaum aus GEDCOM-Datei anlegen',
  treeGedcomHint:
    'Übernimmt eine GEDCOM-Datei aus einem anderen Ahnenprogramm (z. B. Ancestry, MyHeritage, Gramps) als neuen Stammbaum. Was nicht in die Felder passt – Taufe, Wohnorte, Quellen … –, steht danach in den Anmerkungen der Personen. Fotos kommen mit, wenn sie im selben ZIP- oder GEDZIP-Archiv liegen oder – im Programmfenster über „Datei wählen“ – neben der .ged-Datei (je Person das Hauptbild, weitere Dateien stehen in den Anmerkungen). Kein bestehender Stammbaum wird verändert.',
  treeGedcomFile: 'GEDCOM-Datei (.ged) oder Archiv mit Fotos (.zip, .gdz)',
  treeGedcomButton: 'Anlegen',
  treeGedcomNoFile: 'Bitte eine GEDCOM-Datei wählen.',
  treeGedcomOpen: 'Stammbaum öffnen',
  gedcomImported: (persons: number, families: number, photos = 0) =>
    `Angelegt: ${persons} ${persons === 1 ? 'Person' : 'Personen'} und ${families} ${families === 1 ? 'Familie' : 'Familien'}` +
    (photos > 0 ? `, dazu ${photos} ${photos === 1 ? 'Foto' : 'Fotos'}.` : '.'),
  gedcomImportedSources: (sources: number, citations: number, scans: number) =>
    `Quellen: ${sources}, Belege: ${citations}` + (scans > 0 ? `, Scans: ${scans}.` : '.'),
  gedcomOrigin: (source: string | null, encoding: string) =>
    source ? `Aus „${source}“, Zeichensatz ${encoding}.` : `Zeichensatz ${encoding}.`,
  gedcomInNotes: 'In die Anmerkungen übernommen',
  gedcomDates: 'Unlesbare Datumsangaben (stehen in den Anmerkungen)',
  gedcomNotImported: 'Nicht übernommen',
  gedcomProblems: 'Hinweise und Fehler in der Datei',
  gedcomNothingSpecial: 'Alles ließ sich in die Felder übernehmen.',
  treeRenameTitle: 'Stammbaum umbenennen',
  treeRenameButton: 'Umbenennen',
  treeDeleteTitle: 'Stammbaum löschen',
  treeDeleteHint:
    'Der geöffnete Stammbaum kann nicht gelöscht werden. Vor dem Löschen entsteht eine Sicherung im Ordner „geloeschte-baeume“, der Ordner des Stammbaums kommt in den Papierkorb.',
  treeDeleteWhich: 'Welcher Stammbaum?',
  treeDeleteChoose: '– bitte wählen –',
  treeDeleteNone: 'Es gibt keinen anderen Stammbaum. Der geöffnete kann nicht gelöscht werden.',
  treeDeleteConfirm: (name: string) => `Zur Bestätigung den Namen eintippen: ${name}`,
  treeDeleteButton: 'Endgültig löschen',
  treeDeleted: (name: string) =>
    `„${name}“ wurde gelöscht. Die Sicherung liegt im Ordner „geloeschte-baeume“.`,
  treeWorking: 'Einen Moment …',
  // Testfamilie (Plan 11)
  testfamilyLoad: 'Testfamilie laden …',
  testfamilyNew:
    'Testfamilie laden? Es entsteht ein neuer Stammbaum „Testfamilie“ mit 31 Personen zum Ausprobieren. Ihre anderen Stammbäume bleiben unverändert.',
  testfamilyReplace:
    'Testfamilie neu laden? Der vorhandene Stammbaum „Testfamilie“ wird durch den Ausgangsstand ersetzt – Ihre Änderungen darin gehen verloren (vorher entsteht eine Sicherung). Andere Stammbäume bleiben unverändert.',
  // --- Quellen und Belege (Plan 18) ---
  citations: 'Belege',
  citationsFor: (fact: string) => `Belege zu „${fact}“`,
  noCitations: 'Noch kein Beleg.',
  addCitation: '+ Beleg',
  newCitation: 'Neuer Beleg',
  newCitationPickSource: 'Neuer Beleg – Quelle wählen',
  citationSource: 'Quelle',
  thisCitation: 'Dieser Beleg',
  sourcePart: (uses: number) =>
    uses > 1 ? `Quelle – Änderungen gelten für alle ${uses} Belege` : 'Quelle',
  existingSources: 'Vorhandene Quellen:',
  noSourceHits: 'Keine passende Quelle – unten neu anlegen.',
  source: 'Quelle',
  sources: 'Quellen',
  page: 'Fundstelle',
  pageHint: 'z. B. S. 47, Nr. 112',
  citationNote: 'Notiz',
  sourceSearch: 'Quelle suchen …',
  newSource: (title: string) => (title ? `Neue Quelle „${title}“ anlegen` : 'Neue Quelle anlegen'),
  sourceTitle: 'Titel',
  sourceAuthor: 'Autor / Herausgeber',
  sourceRepository: 'Archiv',
  sourceCallNumber: 'Signatur',
  sourceUrl: 'Link (https://…)',
  sourceNote: 'Notiz zur Quelle',
  addScan: 'Scan hinzufügen',
  scanAlt: (n: number) => `Scan ${n}`,
  removeScan: 'Scan entfernen',
  confirmRemoveScan: 'Diesen Scan wirklich entfernen?',
  confirmDeleteCitation: 'Diesen Beleg wirklich löschen? Seine Scans werden mit gelöscht, die Quelle bleibt.',
  editCitation: 'Bearbeiten',
  deleteCitation: 'Löschen',
  citationsAfterSave: 'Belege lassen sich nach dem ersten Speichern hinzufügen.',
  openLink: 'Link öffnen',
  allSources: 'Alle Quellen',
  noSources: 'Noch keine Quellen. Quellen entstehen beim Anlegen eines Belegs im Formular einer Person oder Familie – oder hier.',
  sourceUses: (n: number) => (n === 1 ? 'bei 1 Angabe' : `bei ${n} Angaben`),
  sourceUsedAt: (n: number) => (n === 0 ? 'Nirgends verwendet' : n === 1 ? 'Verwendet bei 1 Angabe' : `Verwendet bei ${n} Angaben`),
  sourceInUse: 'Eine verwendete Quelle lässt sich nicht löschen – erst die Belege entfernen.',
  confirmDeleteSource: (title: string) => `Quelle „${title}“ wirklich löschen?`,
  // Orte (Plan 19)
  places: 'Orte',
  placeSearch: 'Ort suchen …',
  newPlace: (name: string) => (name ? `Neuer Ort „${name}“` : 'Neuer Ort'),
  allPlaces: 'Alle Orte',
  noPlaces: 'Noch keine Orte. Orte entstehen beim Eintragen von Geburts-, Sterbe- oder Heiratsort – oder hier.',
  placeName: 'Name',
  placeParish: 'Kirchengemeinde',
  placeLatitude: 'Breite (z. B. 48,2107)',
  placeLongitude: 'Länge (z. B. 13,4889)',
  placeNote: 'Notiz zum Ort',
  showOnMap: 'Auf Karte zeigen (OpenStreetMap)',
  coordinateErrors: {
    both: 'Breite und Länge bitte gemeinsam angeben.',
    latitude: 'Die Breite muss eine Zahl zwischen −90 und 90 sein.',
    longitude: 'Die Länge muss eine Zahl zwischen −180 und 180 sein.',
  },
  placeUsedAt: (n: number) => (n === 0 ? 'Nirgends verwendet' : n === 1 ? 'Verwendet bei 1 Angabe' : `Verwendet bei ${n} Angaben`),
  placeInUse: 'Ein verwendeter Ort lässt sich nicht löschen – zusammenführen oder erst die Angaben ändern.',
  confirmDeletePlace: (name: string) => `Ort „${name}“ wirklich löschen?`,
  mergeTitle: 'Doppelten Ort zusammenführen',
  mergeHint: 'Alle Angaben mit diesem Ort bekommen den gewählten Ort; dieser Eintrag verschwindet. Fehlende Kirchengemeinde, Koordinaten und Notiz übernimmt der gewählte Ort von hier.',
  mergeTarget: 'Aufgehen lassen in …',
  mergeChoose: '– Ort wählen –',
  mergeButton: 'Zusammenführen',
  confirmMerge: (from: string, into: string, n: number) =>
    `„${from}“ in „${into}“ aufgehen lassen? ${n === 1 ? '1 Angabe bekommt' : `${n} Angaben bekommen`} den Ort „${into}“, „${from}“ wird gelöscht. Vorher entsteht eine Sicherung.`,
} as const;
