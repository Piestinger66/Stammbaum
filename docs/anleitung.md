# Stammbaum – Anleitung

Diese Anleitung erklärt, was die Knöpfe und Aktionen der App bewirken. Sie wächst mit: Jede
Verständnisfrage, die beim Ausprobieren auftaucht, wird hier beantwortet.

> **Stand:** im Aufbau. Bisher beschrieben: Programm starten, Den Stammbaum lesen, Navigieren, Ansichten, Bild exportieren. Die übrigen Bereiche
> (Personen und Familien erfassen, Fotos, Suche, Darstellung, Sicherung, Export) folgen.

---

## Programm starten

Doppelklick auf **Stammbaum** (das Baum-Symbol) auf dem Desktop. Das Programmfenster öffnet
sich ohne schwarzes Konsolenfenster.

- **Verknüpfung fehlt?** Einmalig im Ordner `backend` ausführen: `uv run stammbaum-verknuepfung`.
  Sie landet auf dem Desktop und kann von dort z. B. ins Startmenü oder an die Taskleiste.
- **Der erste Start nach einer Programm-Änderung dauert länger** (einige Sekunden bis etwa eine
  halbe Minute). Gemeint sind Änderungen am Programmcode, nicht an deinen Daten: Die Oberfläche
  liegt als Quelltext vor (`frontend/src`) und wird für das Fenster in eine fertige Fassung
  übersetzt (`frontend/dist`). Passt diese Fassung nicht mehr zum Quelltext – etwa nach einem
  Update oder wenn sie noch nie erzeugt wurde –, übersetzt das Programm sie beim Start neu. In
  dieser Zeit ist noch nichts zu sehen – bitte nicht ein zweites Mal klicken. Wer nur mit der App
  arbeitet und keinen Code ändert, bemerkt davon nichts.
- **„Der Stammbaum ist bereits geöffnet“?** Es kann immer nur ein Stammbaum gleichzeitig laufen,
  denn zwei Fenster auf denselben Daten würden die Änderungen des jeweils anderen nicht sehen
  und sich gegenseitig überschreiben. Das offene Fenster findest du in der Taskleiste. Das gilt
  auch für den Betrieb im Browser (`uv run python -m stammbaum`): Server und Programmfenster
  schließen sich gegenseitig aus. Nach einem Absturz ist die Sperre automatisch wieder frei.
- **Fehlermeldung beim Start?** Ein Meldungsfenster nennt den Grund. Die Einzelheiten des letzten
  Starts stehen in `data/logs/start.log`.

---

## Den Stammbaum lesen

- Jede **Karte** ist eine Person (blau = männlich, rosa = weiblich in „Klassisch“).
- Die Linien zweier Partner treffen sich in einem kleinen **Kreis, dem Knotenpunkt**. Er steht
  für die Familie (Ehe, Partnerschaft oder unbekannt). Von dort laufen Linien zu den **Kindern**
  dieser Familie.
- Liegen die Linien mehrerer Familien in einer Reihe übereinander, weichen sie auf leicht
  unterschiedliche Höhen aus. Steht der Knotenpunkt einer anderen Familie genau über einer Karte,
  trifft die Kindlinie etwas neben der Kartenmitte auf. So lässt sich jede Linie bis zu ihrer
  Familie zurückverfolgen.
- **Person anklicken hebt ihre nächsten Verwandten hervor:** Die Person, ihre Partner, Eltern
  und Kinder bleiben kräftig, alle anderen werden blass. Die Linien zu den Kindern erscheinen dick
  in der Markierungsfarbe, die zu den Eltern etwas heller. Geschwister bleiben blass. Ein Klick
  auf eine freie Stelle oder **Esc** hebt die Hervorhebung auf; das Formular bleibt dabei offen.
- **Im Zweifel nachsehen:** Ein Klick auf den Knotenpunkt öffnet die Familie mit beiden Partnern
  und allen Kindern. Das ist die verlässliche Auskunft, wer wessen Eltern sind.
- Steht eine Karte ungünstig, z. B. direkt über einer fremden Person, einfach an einen
  passenderen Platz ziehen.

## Navigieren: Zoomen, Ausschnitt verschieben, Alles zeigen

- **Mausrad:** zoomt hinein bzw. heraus, und zwar dort, wo der Mauszeiger steht.
- **Hintergrund ziehen:** verschiebt den sichtbaren Ausschnitt. Eine Karte zu ziehen verschiebt
  dagegen die Karte selbst (siehe „Karten verschieben“).
- **„Alles zeigen“:** stellt Zoom und Ausschnitt so ein, dass alle sichtbaren Karten ins
  Fenster passen, mittig und mit etwas Rand. Es wird nie über 100 % vergrößert, ein kleiner Baum
  bleibt also in normaler Größe. Eingeklappte Zweige zählen nicht mit.

Zoom und Ausschnitt sind nur der **Blick** auf den Baum: Sie verschieben keine Karten und werden
nicht gespeichert. „Alles zeigen“ ändert also nichts an der gespeicherten Ansicht (siehe
unten), es holt nur den Überblick zurück, z. B. nach starkem Hineinzoomen.

Die App zeigt auch von selbst alles: beim Öffnen oder Wechseln einer Ansicht, nach „Neu anordnen“
und nach einem Wechsel der Darstellung.

---

## Ansichten

Eine **Ansicht** ist eine gespeicherte Anordnung des Stammbaums. Jede Ansicht hat:

- eigene **Kartenpositionen**: Was du verschiebst, bleibt in dieser Ansicht stehen.
- eigene **eingeklappte Zweige**
- eine eigene **Darstellung** („Klassisch“ oder „Baum mit Ästen“)

Die Personendaten selbst (Namen, Daten, Fotos, Familien) sind in allen Ansichten dieselben.
Eine Ansicht zeigt immer den ganzen Stammbaum. Einen Ausschnitt (z. B. „Familie Müller“)
bekommst du, indem du in dieser Ansicht die übrigen Zweige einklappst.

Die Auswahlliste oben links in der Werkzeugleiste wechselt zwischen den Ansichten. Der Knopf
**„Ansichten“** öffnet die Verwaltung.

### Neue Ansicht oder Duplizieren?

| | Neue Ansicht | Duplizieren |
|---|---|---|
| **Name** | „Neue Ansicht“ (im Panel umbenennbar) | „‹Original› (Kopie)“ |
| **Darstellung** | wie die gerade geöffnete Ansicht | wie das Original |
| **Kartenpositionen** | keine, sie werden automatisch angeordnet | 1:1 vom Original |
| **Eingeklappte Zweige** | keine (alles ausgeklappt) | vom Original |

**Was beim Anlegen einer neuen Ansicht passiert:**

1. Die Ansicht wird ohne Positionen angelegt, und die App wechselt sofort zu ihr.
2. Die App ordnet den ganzen Baum automatisch an, genau wie bei „Neu anordnen“. Bei „Klassisch“
   stehen die Ältesten oben, bei „Baum mit Ästen“ unten.
3. Diese Positionen werden gespeichert. Ab jetzt bewegt sich nichts mehr von selbst.
4. Der Baum wird ins Fenster eingepasst.

Das automatische Anordnen beim Anlegen lässt sich nicht mit Strg+Z zurücknehmen. Es gibt keinen
„leeren“ Zustand davor.

**Wofür welche Variante?**

- **Neue Ansicht**: wenn du ganz neu anordnen möchtest, z. B. für ein Wandbild.
- **Duplizieren**: wenn du eine bestehende Anordnung als Ausgangspunkt nimmst und nur etwas
  umbaust. Das Original bleibt unverändert.

### Weitere Aktionen im Ansichten-Panel

- **Umbenennen:** In das Namensfeld klicken, Namen ändern, mit Enter oder Klick daneben
  bestätigen. Ein leerer Name wird nicht übernommen. Das Anklicken des Namens wechselt auch zu
  dieser Ansicht.
- **Löschen:** Löscht nur die Anordnung, nicht die Personen. Die letzte Ansicht lässt sich nicht
  löschen.

### Karten verschieben

- **Karte ziehen** verschiebt sie, **Hintergrund ziehen** verschiebt den ganzen Ausschnitt.
  Ein kurzer Klick auf eine Karte öffnet wie gewohnt die Bearbeitung.
- Karten **rasten** auf einem unsichtbaren 10-px-Raster ein, damit Reihen sauber auf einer Linie
  stehen. Mit gedrückter **Alt-Taste** lässt sich pixelgenau frei schieben.
- Gespeichert wird **automatisch** beim Loslassen.
- **Strg+Z** macht die letzte Verschiebung rückgängig, **Strg+Y** (oder Strg+Umschalt+Z) stellt
  sie wieder her. Das gilt nur bis zum Schließen oder Neuladen der App und nicht in
  Eingabefeldern.

### Mehrere Karten gemeinsam verschieben

- **Strg+Klick** auf eine Karte markiert sie (gestrichelter Rahmen), ein weiterer Strg+Klick
  entfernt die Markierung wieder. Dabei öffnet sich kein Formular.
- **Umschalt + Ziehen auf einer freien Fläche** zieht einen Rahmen auf: Alle Karten, die er
  berührt, werden markiert. Mit **Umschalt+Strg** kommen sie zur bisherigen Markierung hinzu.
- **Eine markierte Karte ziehen** verschiebt alle markierten gemeinsam um denselben Weg. Die
  gezogene Karte rastet am Raster ein (mit Alt frei), die Anordnung der Gruppe bleibt erhalten.
  Strg+Z macht den ganzen Gruppenzug in einem Schritt rückgängig.
- Ein normaler Klick auf eine Karte, ein Klick ins Leere oder **Esc** hebt die Markierung auf.
- Markiert werden nur sichtbare Karten; eingeklappte Zweige bleiben, wo sie sind.

### Markierte Karten ausrichten und verteilen

Sobald **mindestens zwei Karten** markiert sind, zeigt die Seitenleiste „… Karten markiert“:

- **Ausrichten**: Links, Mitte, Rechts setzt alle markierten Karten auf dieselbe senkrechte Linie,
  Oben, Mitte, Unten auf dieselbe Höhe. Bezug ist der Rahmen um alle markierten Karten. „Oben“
  heißt also: alle auf die Höhe der obersten Karte.
- **Gleichmäßig verteilen** (ab drei Karten): Die beiden äußeren Karten bleiben stehen, die übrigen
  rücken in gleichen Abständen dazwischen. Ihre Reihenfolge bleibt dabei erhalten.
- Wie beim Ziehen gilt das nur für die aktuelle Ansicht und wird sofort gespeichert. **Strg+Z**
  macht jeden Schritt einzeln rückgängig.
- **Kartenfarbe (Rand)**: Ein Klick auf eine der acht Farben gibt allen markierten Karten einen
  kräftigen Rand in dieser Farbe. So lassen sich z. B. ein Familienzweig oder eine Herkunftsregion
  kennzeichnen. Unter „Eigene“ wählst du jede beliebige Farbe. Die Hintergrundfarbe für männlich
  und weiblich bleibt erhalten. Auch die Farbe gilt nur für diese Ansicht. Eine kopierte Ansicht
  übernimmt sie, und beim Bildexport ist sie mit im Bild. Strg+Z nimmt eine Farbe nicht
  zurück. Dafür gibt es den Knopf **„Farbe entfernen“**.
- **Markierte Personen löschen …** entfernt die markierten Personen **endgültig aus allen
  Ansichten**, wie „Löschen“ im Personenformular, nur für alle auf einmal. Eine Rückfrage zählt
  die Namen auf. Vor dem Löschen legt die App automatisch eine **Sicherung** in `data/backups` an,
  der Hinweis danach nennt ihren Dateinamen. Gelöscht wird ganz oder gar nicht. Familien, die
  danach ohne Partner und mit höchstens einem Kind dastehen, werden mit aufgeräumt.
  Strg+Z holt gelöschte Personen nicht zurück. Ein Versehen machst du über diese Sicherung
  rückgängig.
- Das **×** oben in der Leiste oder **Esc** hebt die Markierung auf.

### Freie Texte

- **„Text hinzufügen“** legt einen Text in der Mitte des sichtbaren Ausschnitts an und öffnet
  rechts das Formular. Texte gehören nur zur **aktuellen Ansicht**; beim Duplizieren einer Ansicht
  werden sie mitkopiert.
- Im Formular: **Text** (mehrzeilig, wird beim Verlassen des Feldes übernommen), **Größe** (Klein,
  Mittel, Groß), **Ausrichtung** (Links, Mitte, Rechts), **Fett**, **Kursiv**, **Rahmen mit Hintergrund** und **Eigene Farbe** (sonst gilt
  die Schriftfarbe der Darstellung). Jede Änderung wird sofort gespeichert.
- **Verschieben** durch Ziehen, mit Raster (Alt = frei) und Strg+Z wie bei Karten. Texte werden
  nicht mit Kartengruppen zusammen markiert.
- **Klick auf einen Text** öffnet ihn wieder zum Bearbeiten; dort lässt er sich auch löschen.
- Beim Wechsel Klassisch ↔ Äste werden Texte mit den Karten gespiegelt.

### Neu anordnen

Ordnet alle Karten der aktuellen Ansicht automatisch neu an. Deine eigenen Verschiebungen in
dieser Ansicht gehen dabei verloren, lassen sich aber mit Strg+Z zurückholen. Andere Ansichten
bleiben unberührt.

### Neue Personen

Eine neu angelegte Person bekommt automatisch einen freien Platz in der aktuellen Ansicht: neben
dem Partner, unter (bei „Äste“: über) den Eltern oder über einem Kind. Ist der Platz belegt,
nimmt sie den nächsten freien in derselben Reihe. Alle anderen Karten bleiben stehen.

### Darstellung wechseln

Der Wechsel zwischen „Klassisch“ und „Baum mit Ästen“ (Knopf **„Darstellung“**) gilt nur für die
aktuelle Ansicht. Weil die beiden Darstellungen in entgegengesetzte Richtungen wachsen, wird
die Anordnung dabei senkrecht gespiegelt. Deine eigenen Verschiebungen bleiben erhalten. Die
**Farben** gelten für alle Ansichten mit derselben Darstellung.

### Hintergrundbild

Im Panel **„Darstellung“** legst du unter **„Hintergrundbild (diese Ansicht)“** ein Bild
(JPEG, PNG oder WebP, bis 20 MB) hinter den Baum:

- Das Bild wird **automatisch eingepasst**: Es wird so groß, dass es alle Karten abdeckt. Das
  Seitenverhältnis bleibt, was übersteht, wird abgeschnitten. Verschiebst du Karten oder kommen
  Personen hinzu, wächst das Bild mit.
- Unter der Überschrift steht die **Fläche dieser Ansicht** in Pixeln und ihr **Seitenverhältnis**,
  z. B. „2.860 × 900 Pixel, Seitenverhältnis 3,2 : 1“. Such oder generiere ein Bild in diesem
  Format, dann wird kaum etwas abgeschnitten. Die Werte ändern sich, wenn du Karten verschiebst
  oder Zweige ein- und ausklappst. Freie Texte, die außerhalb der Karten stehen, zählen nicht
  dazu und können über den Bildrand hinausragen.
- Mit dem Regler **Deckkraft** (Start: 40 %) stellst du ein, wie kräftig es erscheint. Bei
  niedriger Deckkraft bleiben Karten und Linien gut lesbar.
- **„Anderes Bild …“** ersetzt das Bild, **„Entfernen“** nimmt es nach einer Rückfrage weg.
- Jede Ansicht hat ihr eigenes Bild. Eine **kopierte Ansicht** bekommt eine eigene Kopie, und beim
  **Bildexport** ist das Hintergrundbild mit drin.
- Sehr große Bilder verkleinert die App auf höchstens 4096 Pixel Kantenlänge, Metadaten wie
  Aufnahmeort entfernt sie. Das Bild liegt bei den Fotos und ist deshalb in jeder Sicherung enthalten.

## Bild der Ansicht exportieren

Über die Auswahl **„Bild exportieren …“** in der Werkzeugleiste speicherst du die aktuelle
Ansicht als Bild:

- **PNG**: ein normales Bild in doppelter Auflösung, z. B. zum Verschicken oder für Präsentationen
- **SVG**: eine Vektorgrafik, die sich ohne Qualitätsverlust beliebig vergrößern und in
  Grafikprogrammen weiterbearbeiten lässt
- **PDF**: eine Seite, die genau so groß ist wie der Baum. Beim Drucken wählst du im Druckdialog
  „An Seite anpassen“, dann passt er auf A4 oder A3. Das PDF nutzt eine Standardschrift, die
  etwas anders aussehen kann als die Schrift in der App.

Im Bild ist immer die **ganze Ansicht**: alle Karten, Linien und freien Texte mit etwas Rand.
Zoom und Ausschnitt spielen dabei keine Rolle. Eingeklappte Zweige fehlen auch im Bild. Ohne
Bedienelemente exportiert werden: Hervorhebung, markierte Karten, die Klapp-Schalter und die
Warnzeichen. Der Dateiname ist der Name der Ansicht. Im Browser landet die Datei im
Download-Ordner, im Programmfenster fragt ein „Speichern unter“-Dialog nach dem Ort.
