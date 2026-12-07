// Symbole der Seitenleiste (Wunschliste 5): einfache Strichzeichnungen im 24er-Raster,
// selbst gezeichnet statt einer Symbol-Bibliothek – zwölf Symbole lohnen keine Abhängigkeit.
export const ICONS = {
  tree: 'M12 3a5 5 0 0 1 5 5 4 4 0 0 1-1 7.9H8A4 4 0 0 1 7 8a5 5 0 0 1 5-5z M12 16v5',
  search: 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14z M20 20l-4.5-4.5',
  newPerson: 'M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z M2 21v-1a7 7 0 0 1 14 0v1 M19 8v6 M16 11h6',
  text: 'M5 7V4h14v3 M12 4v16 M9 20h6',
  rearrange: 'M20 11a8 8 0 0 0-14.9-4 M4 3v4h4 M4 13a8 8 0 0 0 14.9 4 M20 21v-4h-4',
  view: 'M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z',
  views: 'M9 6h12 M9 12h12 M9 18h12 M4 6h.01 M4 12h.01 M4 18h.01',
  fit: 'M4 9V4h5 M20 9V4h-5 M4 15v5h5 M20 15v5h-5',
  expandAll: 'M12 3v7 M9 7l3 3 3-3 M12 21v-7 M9 17l3-3 3 3 M4 12h16',
  appearance: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z M12 3v18 M12 8h5 M12 12h6 M12 16h5',
  image: 'M4 5h16v14H4z M4 16l5-5 4 4 2-2 5 5 M15 9h.01',
  gedcom: 'M14 3H6v18h12V7z M14 3v4h4 M12 10v7 M9 14l3 3 3-3',
  report: 'M6 3h9l4 4v14H6z M14 3v5h5 M9 8h3 M9 12h7 M9 16h7',
  backup: 'M5 3h11l3 3v15H5z M8 3v5h7V3 M8 21v-7h8v7',
  restore: 'M9 14L4 9l5-5 M4 9h11a5 5 0 0 1 0 10h-3',
  sources: 'M4 5a2 2 0 0 1 2-2h13v15H6a2 2 0 0 0-2 2z M4 20a2 2 0 0 0 2 2h13v-4 M9 8h6 M9 12h6',
  places: 'M12 21s-6-5.5-6-11a6 6 0 0 1 12 0c0 5.5-6 11-6 11z M12 8h.01',
  research:
    'M10 3a7 7 0 1 0 0 14 7 7 0 0 0 0-14z M21 21l-6-6 M8 8a2 2 0 1 1 2.5 1.9c-.4.2-.5.5-.5 1.1 M10 14h.01',
  collapse: 'M15 6l-6 6 6 6',
  expand: 'M9 6l6 6-6 6',
} as const;

export type IconName = keyof typeof ICONS;
