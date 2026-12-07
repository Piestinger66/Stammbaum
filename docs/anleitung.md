# Ahnengrün – Anleitung

Diese Anleitung erklärt, was die Knöpfe und Aktionen der App bewirken. Sie wächst mit: Jede
Verständnisfrage, die beim Ausprobieren auftaucht, wird hier beantwortet.

## Die Seitenleiste auf einen Blick

Alle Bedienelemente stehen in der **Seitenleiste links**, nach Themen gruppiert. Formulare und
Panels (Person, Familie, Darstellung …) öffnen sich weiterhin **rechts**.

**Einklappen:** Der Pfeil **‹** oben rechts in der Leiste klappt sie auf eine schmale
Symbolleiste zusammen – mehr Platz für den Baum. Eingeklappt zeigt jeder Knopf nur sein Symbol;
fährst du mit der Maus darüber, erscheint der Name. **›** klappt die Leiste wieder auf; ebenso
ein Klick auf das Baum-, Such-, Ansichts- oder Bildsymbol (diese brauchen die breite Leiste).
**Strg+F** klappt die Leiste auf und springt gleich ins Suchfeld. Ob die Leiste ein- oder
ausgeklappt ist, merkt sich das Programm bis zum nächsten Start.

| Element | Wirkung | Mehr dazu |
|---|---|---|
| **Name des Stammbaums ▾** (ganz oben) | Stammbaum wechseln, neu anlegen, aus Sicherung anlegen, umbenennen, löschen | [Mehrere Stammbäume](#mehrere-stammbäume) |
| **Person suchen … (Strg+F)** | Person per Namen finden und anspringen | [Personen suchen](#personen-suchen) |
| ***Bearbeiten*** | | |
| **Neue Person** | leeres Personenformular öffnen | [Personen erfassen](#personen-erfassen) |
| **Text hinzufügen** | freien Text in die Ansicht setzen | [Freie Texte](#freie-texte) |
| **Neu anordnen** | alle Karten der Ansicht automatisch anordnen | [Neu anordnen](#neu-anordnen) |
| **Quellen** | alle Quellen ansehen, bearbeiten, sehen wo sie verwendet werden | [Quellen und Belege](#quellen-und-belege) |
| **Orte** | Ortsverzeichnis: Kirchengemeinde, Koordinaten, doppelte Orte zusammenführen | [Orte](#orte) |
| **Recherche** | alle Rechercheaufgaben: offene auf einen Blick, allgemeine Aufgaben anlegen | [Recherche](#recherche) |
| ***Ansicht*** | | |
| Auswahlliste (Name der Ansicht) | zwischen gespeicherten Ansichten wechseln | [Ansichten](#ansichten) |
| **Ansichten** | Ansichten anlegen, kopieren, umbenennen, löschen | [Ansichten](#ansichten) |
| **Alles zeigen** | ganzen Baum ins Fenster einpassen | [Navigieren](#navigieren-zoomen-ausschnitt-verschieben-alles-zeigen) |
| **Alle Zweige einblenden** | alle eingeklappten Zweige wieder zeigen | [Zweige ein- und ausblenden](#zweige-ein--und-ausblenden) |
| **Darstellung** | Klassisch/Äste, Farben, Hintergrundbild, Recherche-Zeichen auf Karten | [Darstellung und Farben](#darstellung-wechseln) |
| ***Export und Sicherung*** | | |
| **Bild exportieren …** | Ansicht als PNG, SVG oder PDF speichern | [Bild exportieren](#bild-der-ansicht-exportieren) |
| **GEDCOM exportieren …** | Daten für andere Ahnenprogramme speichern (5.5.1 oder 7.0, auf Wunsch mit Fotos), Lebende auf Wunsch anonymisiert | [GEDCOM exportieren](#gedcom-exportieren) |
| **Berichte …** | Personenblatt, Ahnenliste oder Nachkommenliste als druckfertiges PDF | [Berichte als PDF](#berichte-als-pdf) |
| **Sicherung erstellen** | alle Daten als ZIP sichern | [Sicherung](#sicherung-und-wiederherstellung) |
| **Wiederherstellen …** | Sicherung zurückholen, alte Sicherungen löschen | [Wiederherstellen](#wiederherstellen-per-knopf) |

---

## Programm starten

Doppelklick auf **Ahnengrün** (das Baum-Symbol) auf dem Desktop. Das Programmfenster öffnet
sich ohne schwarzes Konsolenfenster. Fenster, Taskleiste und Browser-Tab zeigen dasselbe
Baum-Symbol.

- **Verknüpfung fehlt?** Einmalig im Ordner `backend` ausführen: `uv run stammbaum-verknuepfung`.
  Sie landet auf dem Desktop und kann von dort z. B. ins Startmenü oder an die Taskleiste.
- **Der erste Start nach einer Programm-Änderung dauert länger** (einige Sekunden bis etwa eine
  halbe Minute). Gemeint sind Änderungen am Programmcode, nicht an deinen Daten: Die Oberfläche
  liegt als Quelltext vor (`frontend/src`) und wird für das Fenster in eine fertige Fassung
  übersetzt (`frontend/dist`). Passt diese Fassung nicht mehr zum Quelltext – etwa nach einem
  Update oder wenn sie noch nie erzeugt wurde –, übersetzt das Programm sie beim Start neu. In
  dieser Zeit ist noch nichts zu sehen – bitte nicht ein zweites Mal klicken. Wer nur mit der App
  arbeitet und keinen Code ändert, bemerkt davon nichts.
- **Doppelklick, obwohl Ahnengrün schon läuft?** Dann kommt einfach das offene Fenster nach
  vorne (auch wenn es minimiert war). Nur wenn das Programm im Browser läuft oder sich das Fenster
  gerade erst öffnet, erscheint stattdessen der Hinweis **„Ahnengrün ist bereits geöffnet“**.
  Das Programm kann immer nur einmal gleichzeitig laufen, denn zwei Fenster auf denselben Daten würden die Änderungen des jeweils anderen nicht
  sehen und sich gegenseitig überschreiben. Zwischen mehreren Stammbäumen wechselst du im
  laufenden Programm (siehe [Mehrere Stammbäume](#mehrere-stammbäume)). Das offene Fenster findest du in der Taskleiste. Das gilt
  auch für den Betrieb im Browser (`uv run python -m stammbaum`): Server und Programmfenster
  schließen sich gegenseitig aus. Nach einem Absturz ist die Sperre automatisch wieder frei.
- **Fehlermeldung beim Start?** Ein Meldungsfenster nennt den Grund. Die Einzelheiten des letzten
  Starts stehen in `data/logs/start.log`.
- **„Keine gültige Sitzung – bitte Ahnengrün neu starten“?** Das Programm erzeugt bei jedem Start
  ein geheimes Kennwort, mit dem sich nur das eigene Fenster bei den Daten anmeldet – so können
  andere Programme oder andere Benutzer dieses PCs nicht auf deinen Stammbaum zugreifen. Die
  Meldung erscheint, wenn die Anmeldung fehlt, etwa wenn die Oberfläche direkt im Browser
  aufgerufen wurde. Deine Daten sind unverändert: Fenster schließen und Ahnengrün neu starten.
  Im Browser-Betrieb (`uv run python -m stammbaum`) öffnest du stattdessen einmal die Adresse aus
  der Datei `data/sitzung.url`.

---

## Mehrere Stammbäume

Du kannst mehrere **völlig getrennte** Stammbäume führen, z. B. „Meine Familie“ und eine
„Testfamilie“ zum Ausprobieren. Jeder Stammbaum hat seine eigenen Personen, Familien, Ansichten,
Darstellung und Farben, Fotos und Sicherungen. Eine Person gibt es immer nur in einem Stammbaum –
kommt sie in zweien vor, wird sie in jedem getrennt gepflegt.

Oben links steht der **Name des geöffneten Stammbaums**, ebenso in der Titelleiste des Fensters,
in der Taskleiste und im Browser-Tab. So siehst du immer, wo du gerade arbeitest. Ein Klick auf
den Namen öffnet die Auswahl:

- **Liste der Stammbäume** – der geöffnete hat ein Häkchen. Ein Klick auf einen anderen wechselt
  dorthin. Die Seite lädt dabei neu, der Rückgängig-Verlauf (Strg+Z) beginnt im anderen
  Stammbaum von vorn.
- **Neuer Stammbaum …** legt einen leeren Stammbaum an und öffnet ihn.
- **Aus Sicherung anlegen …** macht aus einer Sicherungsdatei (ZIP) einen **neuen** Stammbaum,
  ohne einen bestehenden zu verändern. So holst du einen gelöschten Stammbaum zurück oder machst
  eine Kopie eines Stammbaums (erst „Sicherung erstellen“, dann daraus anlegen). Die Datei wird
  genauso geprüft wie beim [Wiederherstellen](#wiederherstellen-per-knopf). Im **Programmfenster**
  öffnet „Datei wählen …“ den Windows-Dialog gleich im Ordner `data/geloeschte-baeume` (dort
  liegen die Sicherungen gelöschter Stammbäume; gibt es ihn noch nicht: `data/baeume`). Im Browser
  geht das nicht – Browser erlauben einer Webseite nicht, den Startordner vorzugeben.
- **Aus GEDCOM-Datei anlegen …** übernimmt einen Stammbaum aus einem anderen Ahnenprogramm –
  siehe [GEDCOM importieren](#gedcom-importieren).
- **Testfamilie laden …** – siehe [Testfamilie zum Ausprobieren](#testfamilie-zum-ausprobieren).
- **Umbenennen …** ändert den Namen des geöffneten Stammbaums. Der Ordner auf der Festplatte
  zieht mit (siehe [Wo die Daten liegen](#wo-die-daten-liegen)).
- **Stammbaum löschen …** – siehe unten.

Namen müssen eindeutig sein (Groß-/Kleinschreibung zählt dabei nicht) und höchstens 60 Zeichen
haben. Beim Programmstart öffnet sich der Stammbaum, mit dem du zuletzt gearbeitet hast.

### Testfamilie zum Ausprobieren

**„Testfamilie laden …“** im Menü am Baumnamen legt einen Stammbaum „Testfamilie“ an und öffnet
ihn. Er ist zum gefahrlosen Ausprobieren gedacht – jede Funktion lässt sich daran testen, ohne
deine echten Daten anzufassen. Die Testfamilie hat 31 Personen in fünf Generationen und enthält
jeden Fall, den die App kennt:

- Wiederheirat nach dem Tod der Ehefrau (Karl) und nach einer Scheidung (Klaus), dadurch
  Halbgeschwister
- getrennte Partnerschaft ohne Ehe, gleichgeschlechtliches Paar (Markus und Daniel)
- Adoptivkind (Markus), Pflegekind (Kim), Zwillinge (Emma und Noah)
- alleinerziehender Vater mit unbekannter Mutter (Peter), alleinerziehende Mutter (Ursula)
- Geschlecht „divers“ (Alex) und „unbekannt“ (Kim)
- **Ahnenschwund:** Julia hat ihren Cousin Florian geheiratet – beide stammen von Karl und Hedwig
  ab
- „verstorben“ ohne Sterbedatum (Stefan), alle Arten ungenauer Daten (genau, nur Monat und Jahr,
  nur Jahr, um, vor, nach, zwischen), Lebende für den Datenschutz-Filter beim GEDCOM-Export
- Fotos mit Bildausschnitt bei Karl, Hedwig und Lena

**Noch einmal laden** setzt die Testfamilie auf diesen Ausgangsstand zurück. Die Rückfrage sagt
das ausdrücklich, und vorher sichert die App den bisherigen Stand der Testfamilie
(`…-vor-testfamilie.zip` in ihrem Ordner `backups`). Ersetzt wird **nur** der Stammbaum mit dem
Namen „Testfamilie“ – auch dann, wenn er gerade geöffnet ist. Andere Stammbäume bleiben immer
unverändert. Willst du einen Testfamilien-Stand behalten, benenne den Stammbaum vorher um.

**Bekannte Grenze:** Beim automatischen Anordnen stehen Karl und Hedwig sowie Florian und Julia
nicht nebeneinander. Das liegt am Ahnenschwund, für den das Layout noch keine Lösung hat (siehe
ROADMAP). Die Karten lassen sich wie immer von Hand an ihren Platz ziehen.

### Einen Stammbaum löschen

Gelöscht werden kann nur ein Stammbaum, der **gerade nicht geöffnet** ist – wechsle also vorher in
einen anderen. Im Panel wählst du den Stammbaum aus (nichts ist vorgewählt) und tippst zur
Bestätigung seinen Namen genau ein. Dann:

1. legt die App eine Sicherung im Ordner `data/geloeschte-baeume` an (Dateiname: Ordnername des
   Stammbaums plus Datum und Uhrzeit),
2. und legt den Ordner des Stammbaums in den **Windows-Papierkorb**.

Zurückholen geht also auf zwei Wegen: aus dem Papierkorb, oder – auch wenn der Papierkorb
geleert ist – mit **„Aus Sicherung anlegen …“** und der Datei aus `data/geloeschte-baeume`. Lässt
sich der Ordner nicht in den Papierkorb legen, bleibt er erhalten, und die Meldung nennt ihn zum
Löschen von Hand.

### Wo die Daten liegen

Jeder Stammbaum ist ein eigener Ordner unter `data/baeume`, z. B.
`data/baeume/meine-familie-3f9a`. Der Ordnername besteht aus dem Namen plus einer kurzen
Kennung; der Name selbst steht in der Datei `baum.json` im Ordner.

**Beim Umbenennen zieht der Ordner mit**, die Kennung bleibt: aus „Meine Familie“
(`meine-familie-3f9a`) wird „Familie Müller“ (`familie-mueller-3f9a`). Beim geöffneten Stammbaum
schließt die App ihn dafür kurz und öffnet ihn gleich wieder – davon merkst du nichts. Hält Windows
eine Datei im Ordner fest (z. B. weil der Ordner gerade im Explorer offen ist), behält der Ordner
vorerst seinen alten Namen und wird beim nächsten Öffnen des Stammbaums (Programmstart oder
Wechsel) umbenannt. Das gilt auch für Stammbäume, die schon vor dieser Funktion umbenannt wurden.

Im Ordner liegen:

| Datei/Ordner | Inhalt |
|---|---|
| `stammbaum.db` | Personen, Familien, Ansichten, Positionen, Texte, Darstellung und Farben |
| `photos` | Fotos und Hintergrundbilder |
| `backups` | Sicherungen **dieses** Stammbaums |

Für alle Stammbäume gemeinsam liegen direkt in `data`: `programm.json` (welcher Stammbaum zuletzt
offen war), `geloeschte-baeume`, die Logs und die Sperre gegen doppelten Start.

**Umzug beim ersten Start mit dieser Programmversion:** Früher lagen Datenbank, Fotos und
Sicherungen direkt in `data`. Beim ersten Start legt das Programm daraus den Stammbaum „Mein
Stammbaum“ an. Vorher entsteht eine Sicherung (`…-vor-umzug.zip`, sie wandert mit). Die Dateien
werden dabei nur verschoben, nicht verändert.

---

## Den Stammbaum lesen

- Jede **Karte** ist eine Person (blau = männlich, rosa = weiblich in „Klassisch“).
- Die Linien zweier Partner treffen sich in einem kleinen **Kreis, dem Knotenpunkt**. Er steht
  für die Familie (Ehe, Partnerschaft oder unbekannt). Von dort laufen Linien zu den **Kindern**
  dieser Familie.
- **Ehen erkennst du an Ringen** statt des Kreises: **zwei verschlungene goldene Ringe** stehen für
  eine bestehende Ehe, **zwei getrennte graue Ringe** für eine beendete (im Familienformular ist
  ein „Ende“ eingetragen, z. B. Scheidung). Der Tod eines Partners beendet die Ehe dabei nicht –
  die Ringe bleiben verschlungen. Partnerschaften und unbekannte Verbindungen behalten den Kreis.
  Die Ringe lassen sich genauso anklicken wie der Kreis.
- **Das Hochzeitsdatum steht klein über den Ringen**, z. B. „⚭ 12.05.1950“. Ist neben dem
  Knotenpunkt wenig Platz, weil eine andere Familie dicht daneben liegt, steht dort nur das Jahr
  („⚭ 1950“). Ohne eingetragenes Datum steht dort nichts. Bei Partnerschaften erscheint ein dort
  eingetragenes Datum ohne Ringsymbol.
- **Zeigst du mit der Maus auf die Ringe**, erscheinen Hochzeitsdatum und -ort ganz („Heirat
  12.05.1950 in Graz“), bei einer beendeten Ehe auch das Ende. Im exportierten Bild erscheint
  dieser Hinweis nicht, das Datum über den Ringen schon.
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
- **Auf der Karte** stehen Titel, Vornamen und Nachname, ggf. der Geburtsname, darunter je eine
  Zeile für Geburt und Tod mit Datum und Ort („* 12.03.1920 Graz“, „† 05.01.1990 Wien“) und
  zuletzt der Beruf. Fehlt eine Angabe, entfällt ihre Zeile. Im Kreis links oben ist das Foto,
  ohne Foto die Initialen.
- **Lange Namen** brechen auf eine zweite Zeile um. Reichen auch zwei Zeilen nicht, endet die
  zweite mit „…“; das Formular zeigt den Namen vollständig. Sehr lange Orte oder Berufe werden
  ebenso mit „…“ gekürzt.
- **Jede Karte ist so hoch, wie ihr Inhalt es braucht.** Karten mit wenigen Angaben bleiben
  klein, Karten mit allen Angaben oder zweizeiligem Namen werden etwas höher. Oben sind alle
  Karten einer Reihe bündig, die Linien beginnen an der Unterkante der jeweiligen Karte.
- Ein **⚠** auf der Karte heißt: Die Angaben passen nicht zusammen. Fährt man mit der Maus
  darüber, erscheint der Grund. Mehr dazu unter [Warnzeichen](#warnzeichen-angaben-die-nicht-zusammenpassen).

---

## Personen erfassen

Ein **Klick auf eine Karte** öffnet rechts das Formular dieser Person. **„Neue Person“** in der
Seitenleiste öffnet ein leeres Formular.

**Die Felder:** Vorname(n), Nachname, Geburtsname (z. B. Mädchenname), Titel, Geschlecht
(männlich, weiblich, divers, unbekannt), Geburt mit Geburtsort, Tod mit Sterbeort, Beruf und
Anmerkungen (freier Text, mehrzeilig). Beim Tippen eines Orts schlägt das Feld passende Orte aus
dem [Ortsverzeichnis](#orte) vor.

**„verstorben“** kreuzt du bei Personen an, von denen du weißt, dass sie gestorben sind, aber
nicht wann – etwa Urgroßeltern. Das Häkchen ändert nichts an der Karte; es
sorgt dafür, dass die Person beim [GEDCOM-Export](#gedcom-exportieren) nicht als lebend gilt.
Ist ein Sterbedatum eingetragen, ist das Häkchen automatisch gesetzt und gesperrt.

**Gespeichert wird erst mit „Speichern“** (oder Enter in einem Eingabefeld). Schließt du das
Formular ohne Speichern oder klickst eine andere Karte an, fragt die App vorher nach (siehe
[Ungespeicherte Änderungen](#belege-anlegen)). Das ist anders als beim Verschieben von Karten, das
sofort gespeichert wird. Belege und [Rechercheaufgaben](#recherche) im Formular werden ebenfalls
sofort gespeichert.

**„Löschen“** entfernt die Person nach einer Rückfrage **aus allen Ansichten**, samt Foto.
Familien, die danach ohne Partner und mit höchstens einem Kind dastehen, werden mit aufgeräumt.
Vorher legt die App automatisch eine **Sicherung** im Ordner `backups` des Stammbaums an, der
Hinweis danach nennt
ihren Dateinamen. Strg+Z holt eine gelöschte Person nicht zurück, ein Versehen machst du über
diese Sicherung rückgängig (siehe [Sicherung und Wiederherstellung](#sicherung-und-wiederherstellung)).

### Daten eingeben: genau, ungefähr oder als Zeitspanne

Ein Datum besteht aus einer Auswahl und einem Eingabefeld:

- Im Eingabefeld geht **TT.MM.JJJJ** (12.03.1921), **MM.JJJJ** (03.1921) oder nur **JJJJ**
  (1921). Bei alten Quellen ist oft nur das Jahr bekannt; mehr muss man nicht eintragen.
- Die Auswahl davor sagt, wie sicher die Angabe ist: **genau**, **um** (ungefähr), **vor**,
  **nach** oder **zwischen**. Bei „zwischen“ erscheint ein zweites Feld für das Ende der Spanne.
- Ein ungültiges Datum wird direkt unter dem Feld gemeldet, und „Speichern“ bleibt gesperrt, bis es korrigiert ist.
  Ein leeres Feld heißt einfach: Datum unbekannt.

### Verwandte anlegen: die Schnellaktionen

Unter dem Formular einer **gespeicherten** Person stehen drei Zeilen: **Partner/in**, **Kind**
und **Elternteil**. Jede hat zwei Knöpfe:

- **„+ Neue Person“** legt eine **neue** Person an, verbindet sie passend und öffnet gleich ihr
  Formular zum Ausfüllen.
- **„Bestehende wählen …“** verbindet eine Person, die es **schon gibt**, etwa wenn sich
  herausstellt, dass zwei bereits erfasste Personen verheiratet waren, oder wenn eine über
  „Neue Person“ angelegte Person noch ohne Verbindung im Baum steht.

**Neue Person anlegen:**

- **Partner/in:** neue Person mit dem anderen Geschlecht, verbunden als Familie der Art „Ehe“
  (im Familienformular änderbar).
- **Kind:** neues Kind mit dem Nachnamen der Person. Hat die Person mehrere Verbindungen, wählst
  du vorher unter **„Kind aus Verbindung“**, zu welcher das Kind gehört. Hat sie noch keine,
  entsteht eine Familie, in der sie allein als Elternteil steht.
- **Elternteil:** neue Person mit demselben Nachnamen als Mutter oder Vater. Mehr als zwei
  Elternteile gehen nicht; dann meldet die App „Beide Elternteile sind bereits eingetragen“.

**Bestehende Person verbinden:** Nach einem Klick auf „Bestehende wählen …“ erscheint ein
Suchfeld (es funktioniert wie die Suche in der Seitenleiste). Nach der Wahl zeigt ein Kasten, **was
passieren wird**. Erst **„Übernehmen“** speichert, „Abbrechen“ oder **Esc** im Suchfeld lässt
alles, wie es war.

- **Partner/in:** Hat die Person eine Familie, in der der zweite Partner fehlt (z. B. Kinder mit
  unbekannter Mutter), fragt die App: **„In die Familie mit ‹Kindern› eintragen“** (die gewählte
  Person wird damit auch Elternteil dieser Kinder) oder **„Neue, eigene Verbindung“** (z. B. eine
  zweite Ehe). Gibt es keine solche Familie, entsteht eine neue Verbindung der Art „Ehe“.
- **Kind:** Das Kind kommt in die Verbindung, die unter „Kind aus Verbindung“ gewählt ist.
  Unter **„Art“** wählst du leiblich, adoptiert oder Pflegekind. Hat das Kind schon **leibliche
  Eltern**, nennt die App sie und schlägt „adoptiert“ vor. So entstehen nicht versehentlich zwei
  Paar leibliche Eltern. Ist es wirklich leiblich (z. B. weil die alten Eltern falsch erfasst
  waren), stellst du die Art um und entfernst die alte Zuordnung im Familienformular.
- **Elternteil:** Fehlt dem Kind ein Elternteil, wird diese Stelle gefüllt. Hat es noch gar keine
  Eltern und der gewählte Elternteil ist verheiratet, fragt die App: **„Als Kind von ‹beiden›
  eintragen“** oder **„Nur ‹Elternteil› als Elternteil“**. Adoptiveltern verbindest du von ihrer
  Seite aus: bei ihnen „Kind“ wählen und die Art „adoptiert“ einstellen.
- Die Suche bietet nur Personen an, die passen: nicht die Person selbst, nicht wer schon genau so
  verbunden ist, und keine, die zu ihrem eigenen Vorfahren würden (als Kind keine Vorfahren, als
  Elternteil keine Nachkommen).
- Die verbundene Person bleibt an ihrem Platz im Baum; nur die Linien kommen hinzu. Steht sie
  ungünstig, einfach an einen passenderen Platz ziehen.

Die Schnellaktionen arbeiten mit dem **gespeicherten** Stand. Ungespeicherte Änderungen im
Formular gingen dabei verloren. „+ Neue Person“ also erst nach dem Speichern nutzen;
„Bestehende wählen …“ ist bis dahin gesperrt.

### Warnzeichen: Angaben, die nicht zusammenpassen

Die App prüft laufend, ob die Daten plausibel sind, und zeigt Auffälliges als **⚠** auf der
Karte und als Liste oben im Formular:

- Das **Sterbedatum liegt vor dem Geburtsdatum.**
- Ein **Elternteil wäre bei der Geburt des Kindes jünger als 12 Jahre.**

Das sind nur Hinweise: Gespeichert wird trotzdem, denn vielleicht ist die Quelle selbst falsch
oder das Datum nur geschätzt. Gewarnt wird erst, wenn es **sicher** nicht passt. Bei „um 1900“
oder einer Zeitspanne prüft die App den günstigsten Fall.

**Unmögliches lehnt die App dagegen ab:** Niemand kann sein eigener Vorfahre werden. Eine
Verbindung, die das bewirken würde, wird nicht gespeichert, und die Meldung nennt die Person,
z. B. „Unmöglich: Otto Berger wäre damit Vorfahre von sich selbst.“ Beim Verbinden über die
Schnellaktionen bietet die Suche solche Personen gar nicht erst an.

## Familien bearbeiten

Ein **Klick auf den Knotenpunkt** (den kleinen Kreis bzw. die Ringe zwischen zwei Partnern) öffnet das
Formular der Familie. Oben stehen die beiden Partner; sie lassen sich hier nicht austauschen.

- **Art der Verbindung:** Ehe, Partnerschaft oder unbekannt. Nur bei „Ehe“ gibt es die Felder
  **Heirat** (Datum) und **Heiratsort**.
- **Ende (z. B. Scheidung, Trennung):** Datum, an dem die Verbindung endete. Für den Tod eines
  Partners ist es nicht nötig, der steht bei der Person.
- **Kinder:** Für jedes Kind lässt sich angeben, ob es **leiblich**, **adoptiert** oder
  **Pflegekind** ist. Das **×** nimmt ein Kind aus dieser Familie heraus. Die Person selbst bleibt
  erhalten und steht danach ohne diese Eltern im Baum.
- Wie bei Personen wird erst mit **„Speichern“** übernommen.
- **„Familie löschen“** löst die Verbindung nach einer Rückfrage auf. Alle Personen bleiben
  erhalten, nur der Knotenpunkt und die Linien verschwinden.

Mehrere Ehen einer Person sind kein Problem: Jede Verbindung ist eine eigene Familie mit eigenem
Knotenpunkt und eigenen Kindern.

## Fotos

Jede Person kann ein Foto haben. Es erscheint rund auf der Karte und im Formular.

- Erst nach dem ersten Speichern einer neuen Person möglich. Solange das Formular ungespeicherte
  Änderungen hat, sind die Foto-Knöpfe gesperrt („Bitte zuerst die Änderungen speichern“).
- **„Foto wählen …“** lädt ein Bild (JPEG, PNG oder WebP, höchstens 20 MB) und speichert es sofort.
  **„Anderes Foto …“** ersetzt es, **„Foto entfernen“** löscht es nach einer Rückfrage.
- **„Ausschnitt wählen …“** bestimmt, welcher Teil des Bildes auf der Karte zu sehen ist, z. B.
  nur das Gesicht aus einem Gruppenbild. Den quadratischen Rahmen verschiebst du mit der Maus oder
  den Pfeiltasten, seine Größe änderst du mit Mausrad, **+**/**−** oder dem Regler. Die Vorschau
  zeigt das Ergebnis, **„Ausschnitt übernehmen“** speichert es. Das Original bleibt vollständig
  erhalten.
- Ein Klick auf das Vorschaubild im Formular zeigt das **Original** groß im Programmfenster
  (siehe [Großansicht](#großansicht-von-fotos-und-scans) bei den Scans).
- Fotos liegen im Ordner `photos` des Stammbaums (siehe
  [Wo die Daten liegen](#wo-die-daten-liegen)) und sind in jeder Sicherung enthalten.

## Quellen und Belege

Zu jeder Angabe lässt sich festhalten, **woher sie stammt** – etwa „Geburt laut Taufbuch
Ried 1880–1900, S. 12, Nr. 47“. Dabei gibt es zwei Dinge:

- Eine **Quelle** ist das Dokument selbst: Taufbuch, Heimatschein, Adressbuch, ein Brief der
  Großtante. Sie wird **einmal** angelegt – mit Titel, Autor, Archiv, Signatur, Link und Notiz –
  und lässt sich bei beliebig vielen Angaben wiederverwenden.
- Ein **Beleg** verbindet eine Quelle mit einer Angabe einer Person oder Familie und sagt, **wo
  genau** in der Quelle es steht (Fundstelle, z. B. „S. 12, Nr. 47“), dazu eine Notiz und auf
  Wunsch **Scans** (Fotos der Kirchenbuchseite, der Urkunde …).

### Was in die Felder gehört

Faustregel: Die **Quelle** beantwortet „welches Dokument und wo liegt es?“, der **Beleg**
„wo genau darin?“. Nur der Titel ist Pflicht – alles andere hilft dir (oder anderen) später,
das Dokument wiederzufinden.

**Felder der Quelle** (gelten für alle Belege, die sie verwenden):

| Feld | Wozu | Beispiel |
|---|---|---|
| **Titel** | Name des Dokuments, so dass du es in der Liste wiedererkennst | Taufbuch Rihenberk 1890–1900 |
| **Autor / Herausgeber** | Wer es verfasst oder herausgegeben hat – bei Büchern, Ortschroniken, Zeitungen, Briefen | Pfarramt Rihenberk; Gemeinde Bad Goisern |
| **Archiv** | **Wo das Original aufbewahrt wird** – Pfarr-, Diözesan-, Landes- oder Staatsarchiv, Standesamt, Bibliothek, Familienbesitz | Diözesanarchiv Koper; Familienbesitz Berger |
| **Signatur** | **Die Kennnummer, unter der das Archiv das Stück führt** – damit lässt es sich dort bestellen oder online aufrufen; steht meist auf dem Buchrücken, im Archivkatalog oder in der Bildunterschrift bei Matricula u. Ä. | Taufbuch Tom. IV; 03-12/2 |
| **Link** | Adresse einer Online-Fassung (Matricula, FamilySearch, Archivportal); nur `http(s)://` | https://data.matricula-online.eu/… |
| **Notiz zur Quelle** | Alles, was zur ganzen Quelle gehört: Sprache, Schrift, Zustand, Lücken, wann und wie du sie eingesehen hast | Latein, Kurrent; Jahrgang 1893 fehlt |

**Archiv und Signatur** gehören zusammen: Das Archiv sagt, *wo* du suchen musst, die Signatur,
*was* du dort verlangst – wie Bibliothek und Regalnummer. Beide sind auch über die Quellensuche
auffindbar. Bei einem Foto oder Brief aus der Familie trägst du als Archiv z. B. „Familienbesitz“
und den Besitzer ein; eine Signatur gibt es dann meist nicht.

**Felder des Belegs** (nur für diese eine Angabe):

| Feld | Wozu | Beispiel |
|---|---|---|
| **Fundstelle** | Wo genau in der Quelle die Angabe steht – Seite, Eintragsnummer, Blatt, Bild-Nr. im Online-Archiv | S. 47, Nr. 112; Bild 23 |
| **Notiz** | Was du dort gelesen hast oder wie sicher es ist – z. B. Abschrift des Eintrags, Taufpaten, Zweifel | Pate: Josef Lindner; Datum schwer lesbar |
| **Scans** | Bilder der Stelle selbst | Foto der Kirchenbuchseite |

Beim **GEDCOM-Export** wird das Archiv zu einem eigenen Archiv-Eintrag (`REPO`), die Signatur
zur Aufbewahrungsnummer (`CALN`); andere Programme zeigen sie dort an.

### Belege anlegen

Im Personenformular steht neben **Name**, **Geburt**, **Tod** und **Beruf**
ein kleines **📎** – mit der Zahl der Belege, z. B. „📎 2“. Ein Klick klappt die Belege dieser
Angabe darunter auf. Unter den Anmerkungen gibt es dasselbe für **„Person allgemein“** (Belege,
die die Person als Ganzes betreffen). Im Familienformular stehen die Symbole bei **Heirat**,
**Ende** und **„Familie allgemein“**.

1. **„+ Beleg“** öffnet die Quellensuche. Tippe einen Teil des Titels, des Archivs oder der
   Signatur – Groß-/Kleinschreibung und Umlaute spielen keine Rolle – und wähle die Quelle aus.
2. Gibt es sie noch nicht: **„Neue Quelle … anlegen“** – der Suchtext wird zum Titel, die
   übrigen Felder sind freiwillig.
3. **Fundstelle** und **Notiz** eintragen, **„Speichern“**.

Belege werden **sofort gespeichert** – unabhängig vom „Speichern“ des Formulars. Ungespeicherte
Eingaben im Formular bleiben dabei erhalten. Bei einer neuen Person geht das erst nach dem ersten
Speichern.

Wichtig: Ein neuer Beleg entsteht erst mit **„Speichern“ im Kasten „Neuer Beleg“** – das Wählen
oder Anlegen der Quelle allein reicht nicht (eine neu angelegte Quelle bleibt aber erhalten).

**Ungespeicherte Änderungen:** Schließt du ein Personen- oder Familienformular, klickst du eine
andere Karte an oder wählst du einen anderen Punkt in der Seitenleiste, während noch etwas
ungespeichert ist, fragt Ahnengrün nach: „Es gibt ungespeicherte Änderungen … Verwerfen und
fortfahren?“. **Abbrechen** bleibt im Formular, nichts geht verloren. Das gilt für geänderte
Felder im Formular, für einen neuen Beleg, dessen Quelle schon gewählt ist, und für einen Beleg in
Bearbeitung mit Änderungen. Ein nur geöffnetes „+ Beleg“ ohne gewählte Quelle zählt nicht.
Ebenso zählt eine [Rechercheaufgabe](#recherche), die angefangen, aber noch nicht gespeichert ist.

**Scans:** **„Scan hinzufügen“** unter einem Beleg lädt ein oder mehrere Bilder (JPEG, PNG oder
WebP, je höchstens 20 MB). Sie werden in voller Auflösung gespeichert, damit die Schrift lesbar
bleibt; ein Klick auf das Vorschaubild öffnet den Scan groß. **×** entfernt einen Scan.
Ortsangaben und andere Metadaten aus der Kamera werden – wie beim Personenfoto – entfernt.

#### Großansicht von Fotos und Scans

Die Großansicht öffnet sich **im Programmfenster** über allem anderen. Zuerst ist das Bild ins
Fenster eingepasst; ein **Klick aufs Bild** schaltet auf Originalgröße (zum Lesen kleiner Schrift,
dann mit Scrollen) und wieder zurück. Schließen mit **×**, der **Esc-Taste** oder einem Klick
auf den dunklen Rand. Ein eigenes Browserfenster gibt es dafür bewusst nicht: Es wäre nicht bei
Ahnengrün angemeldet und zeigte nur „Keine gültige Sitzung“.

**Bearbeiten** zeigt zwei Teile: **„Dieser Beleg“** (Fundstelle, Notiz) und **„Quelle“** (Titel,
Autor, Archiv, Signatur, Link, Notiz zur Quelle). Nutzen mehrere Belege dieselbe Quelle, steht
dort z. B. „Änderungen gelten für alle 3 Belege“ – eine Änderung an der Quelle wirkt überall, wo
sie verwendet wird. **„Speichern“** sichert beides. **Löschen** entfernt den Beleg samt
Scans (die Quelle bleibt). Wird eine Person oder Familie gelöscht, verschwinden ihre Belege mit.

### Die Übersicht „Quellen“

**Quellen** in der Seitenleiste (unter *Bearbeiten*) listet alle Quellen des Stammbaums mit Archiv,
Signatur und der Zahl der Angaben, bei denen sie verwendet werden. Die Suche oben filtert die
Liste. Ein Klick auf eine Quelle öffnet sie:

- Alle Felder lassen sich ändern. Ein **Link** muss mit `https://` (oder `http://`) beginnen;
  **„Link öffnen ↗“** öffnet ihn im normalen Browser.
- **„Verwendet bei …“** listet jede Angabe, die sich auf die Quelle stützt. Ein Klick springt zur
  Person (sie wird hervorgehoben und ihr Formular öffnet sich) bzw. öffnet die Familie.
- **Löschen** geht nur, solange die Quelle nirgends verwendet wird – sonst erst die Belege
  entfernen. So verschwindet nie aus Versehen die Grundlage einer Angabe.

Quellen und Scans sind in jeder **Sicherung** enthalten. Zum **GEDCOM-Austausch** siehe
[Was im Export steht](#was-im-export-steht) und [GEDCOM importieren](#gedcom-importieren).

## Orte

Jeder Ort steht **einmal** im Ortsverzeichnis des Stammbaums und wird bei Geburt, Tod und Heirat
nur noch verwendet. Zum Ort gehören **Kirchengemeinde**, **Koordinaten** und eine **Notiz**.
Benennst du einen Ort um, ändert er sich überall – auf allen Karten und in allen Formularen.

Beim ersten Start dieser Programmversion werden die bisher eingetippten Ortsnamen automatisch zu
Einträgen im Ortsverzeichnis. Gleich geschriebene Namen werden ein Ort, Groß- und Kleinschreibung
spielt keine Rolle („münchen“ und „München“). Vorher legt die App eine Sicherung an
(`…-vor-update.zip`).

### Orte eintragen

Geburtsort, Sterbeort und Heiratsort tippst du wie bisher ins Feld. Schon nach wenigen Buchstaben
erscheinen **Vorschläge** aus dem Ortsverzeichnis; Umlaute musst du dafür nicht tippen („munch“
findet „München“). Auswählen per Klick oder mit **↓/↑** und **Enter**; **Esc** schließt nur die
Vorschläge.

Unter dem Feld steht, was beim Speichern passiert:

- **„Neuer Ort – wird beim Speichern im Ortsverzeichnis angelegt“**: Den Namen gibt es noch nicht.
  Prüfe kurz, ob du dich vertippt hast – sonst entsteht ein zweiter Ort.
- **„Vorhandener Ort „München““**: Du hast einen vorhandenen Ort in anderer Schreibung getippt;
  gespeichert wird der vorhandene Ort in seiner Schreibweise.

Ein Ortsname kommt nur **einmal** vor. Gleichnamige Orte unterscheidest du über den Namen, z. B.
„Neustadt an der Weinstraße“ und „Neustadt an der Donau“.

### Die Übersicht „Orte“

**Orte** in der Seitenleiste (unter *Bearbeiten*) listet alle Orte mit Kirchengemeinde und der
Zahl ihrer Verwendungen. Die Suche oben filtert die Liste. Ein Klick auf einen Ort öffnet ihn:

- **Name, Kirchengemeinde, Notiz** lassen sich ändern.
- **Breite und Länge** in Dezimalgrad, mit Komma oder Punkt (z. B. Breite `48,2107`, Länge
  `13,4889`). Süd und West sind negativ. Beide gehören zusammen – ist nur eins eingetragen oder
  liegt ein Wert außerhalb (Breite −90 bis 90, Länge −180 bis 180), erscheint ein Hinweis und
  „Speichern“ ist gesperrt. Koordinaten findest du z. B. auf openstreetmap.org: Rechtsklick auf
  den Ort → „Adresse anzeigen“.
- **„Auf Karte zeigen (OpenStreetMap) ↗“** erscheint, sobald gültige Koordinaten eingetragen sind,
  und öffnet die Karte im normalen Browser. Die App selbst lädt nichts aus dem Internet.
- **„Verwendet bei …“** listet jede Person (Geburt, Tod) und Familie (Heirat) mit diesem Ort. Ein
  Klick springt dorthin.
- **Löschen** geht nur bei Orten, die nirgends verwendet werden. Ungenutzte Orte bleiben sonst
  erhalten – die App räumt sie nicht von selbst weg.
- **„Neuer Ort“** unter der Liste legt einen Ort an, ohne ihn gleich zu verwenden.

### Doppelte Orte zusammenführen

Stehen zwei Einträge für denselben Ort im Verzeichnis (z. B. „Novisad“ und „Novi Sad“), öffne den
Eintrag, der verschwinden soll, und wähle unter **„Doppelten Ort zusammenführen“** den Ort, in dem
er aufgehen soll. Nach einer Rückfrage

- bekommen alle Angaben mit dem alten Eintrag den gewählten Ort,
- übernimmt der gewählte Ort Kirchengemeinde, Koordinaten und Notiz, wo er selbst noch keine hat
  (vorhandene Angaben bleiben),
- wird der alte Eintrag gelöscht.

Vorher legt die App eine **Sicherung** an (`…-vor-zusammenfuehren.zip`) – darüber lässt sich ein
Versehen zurücknehmen.

Orte sind in jeder **Sicherung** enthalten. Zum **GEDCOM-Austausch** siehe
[Was im Export steht](#was-im-export-steht) und [GEDCOM importieren](#gedcom-importieren).

## Recherche

Hier hältst du fest, **was noch herauszufinden ist** – etwa „Taufeintrag suchen“ oder „Sterbeort
klären“. Eine Rechercheaufgabe gehört entweder zu **einer Person** oder ist **allgemein** und
betrifft den ganzen Stammbaum (z. B. „Auswanderungslisten Hamburg prüfen“). Jede Aufgabe hat:

- **Was ist zu tun?** – der Titel, das einzige Pflichtfeld,
- **Wo suchen** – Archiv, Portal oder Kirchenbuch, z. B. „Matricula, Pfarre Ried“,
- **Priorität** – hoch, normal oder niedrig; in den Listen zeigt **▲** hoch und **▼** niedrig,
  normal bleibt ohne Zeichen,
- **Notiz / Ergebnis** – Gedanken vorab oder später, was du gefunden hast,
- **offen oder erledigt** – das Häkchen vorne. Beim Abhaken merkt sich die App das Datum
  („erledigt am 23.11.2026“); öffnest du die Aufgabe wieder, verschwindet es.

Sortiert wird überall gleich: offene vor erledigten, dann nach Priorität (hoch zuerst), dann in der
Reihenfolge des Anlegens.

### Aufgaben bei einer Person

Im **Personenformular** steht unter den Belegen der Abschnitt **„Recherche“**:

- **„+ Aufgabe“** öffnet ein kleines Eingabefeld; **„Speichern“** legt die Aufgabe an. Enter in
  diesem Feld speichert nicht das ganze Personenformular.
- Das **Häkchen** hakt eine Aufgabe ab bzw. öffnet sie wieder.
- Ein **Klick auf den Titel** klappt die Notiz auf, dazu **„Bearbeiten“** und **„Löschen“**
  (mit Rückfrage).

Aufgaben werden – wie Belege – **sofort gespeichert**, unabhängig vom „Speichern“ des
Personenformulars. Bei einer **neuen Person** geht das erst nach dem ersten Speichern; das
Formular weist darauf hin. Ist eine Aufgabe angefangen, aber noch nicht gespeichert, fragt die App
nach, bevor du das Formular schließt.

Wird eine Person **gelöscht**, verschwinden ihre Aufgaben mit. Die Sicherung, die die App vor
jedem Löschen anlegt, enthält sie.

### Die Übersicht „Recherche“

**Recherche** in der Seitenleiste (unter *Bearbeiten*) zeigt alle Aufgaben des Stammbaums:
oben die **allgemeinen**, darunter die Aufgaben **je Person**. Ein Klick auf den Namen öffnet die
Person.

- **Filter:** Vorgabe ist **„nur offene“**; „alle (auch erledigte)“ zeigt auch Abgehaktes. Daneben
  lässt sich nach Priorität filtern.
- **Suche** oben: findet Aufgaben über Titel, „wo suchen“, Notiz und den Namen der Person – etwa
  alle Aufgaben mit „Matricula“, um einen Archivbesuch vorzubereiten.
- **„+ Allgemeine Aufgabe“** legt eine Aufgabe für den ganzen Stammbaum an. Aufgaben einer
  Person legst du im Personenformular an.
- Abhaken, Bearbeiten und Löschen funktionieren wie im Personenformular.

### Das Zeichen „🔍 n“ auf den Karten

Hat eine Person offene Aufgaben, trägt ihre Karte oben eine kleine Kapsel **„🔍 2“** – die Zahl
der offenen Aufgaben (erledigte zählen nicht). Fährst du mit der Maus darüber, steht dort z. B.
„2 offene Rechercheaufgaben“. Die Karte wird dadurch nicht größer, und im
[Bild-Export](#bild-der-ansicht-exportieren) erscheint das Zeichen nie.

Ausschalten lässt es sich unter **Darstellung** → **„Rechercheaufgaben auf Karten zeigen“**. Der
Schalter gilt für den ganzen Stammbaum, also für alle Ansichten.

Rechercheaufgaben sind in jeder **Sicherung** enthalten. Zum **GEDCOM-Austausch** siehe
[Was im Export steht](#was-im-export-steht) und [GEDCOM importieren](#gedcom-importieren).

## Personen suchen

Das Suchfeld oben in der Seitenleiste (oder **Strg+F**) findet Personen nach Vorname, Nachname, Geburtsname
oder Titel:

- Schon ein Wortanfang genügt: „kar ber“ findet „Karl Berger“. Mehrere Wörter müssen **alle**
  vorkommen, die Reihenfolge ist egal.
- Groß- und Kleinschreibung spielen keine Rolle, ebenso Akzente: „muller“ findet „Müller“. Die
  Schreibweise „Mueller“ findet „Müller“ dagegen bewusst nicht, sonst gäbe es zu viele Fehltreffer.
- Es erscheinen höchstens 10 Treffer, Treffer am Wortanfang zuerst.
- Mit **Pfeil hoch/runter** wählen, mit **Enter** oder Klick springen, **Esc** leert das Feld.

Beim Springen öffnet die App das Formular der Person, holt ihre Karte in die Mitte und lässt sie
kurz aufleuchten. Steckt die Person in einem **eingeklappten Zweig**, wird dieser dafür
automatisch aufgeklappt.

## Zweige ein- und ausblenden

Bei großen Bäumen hilft es, Teile wegzuklappen. An Karten mit Eltern bzw. Kindern sitzen kleine
Schalter: bei „Klassisch“ oben für die **Vorfahren**, unten für die **Nachkommen**; bei „Baum
mit Ästen“ umgekehrt, weil der Baum nach oben wächst.

- **−** klappt den Zweig ein. Danach zeigt der Schalter **+ und die Zahl** der verborgenen
  Personen, z. B. „+12“. Ein Klick darauf klappt ihn wieder auf.
- **„Alle Zweige einblenden“** in der Seitenleiste klappt alles auf einmal wieder auf.
- Was eingeklappt ist, gehört zur **Ansicht** und bleibt gespeichert. So entsteht z. B. eine
  Ansicht „Familie Müller“, in der die anderen Zweige weggeklappt sind.
- Eingeklappte Personen sind nur verborgen, nicht gelöscht. Sie fehlen auch im Bildexport, nicht
  aber im GEDCOM-Export und in der Sicherung.

---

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

Die Auswahlliste im Bereich „Ansicht“ der Seitenleiste wechselt zwischen den Ansichten. Der Knopf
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
  die Namen auf. Vor dem Löschen legt die App automatisch eine **Sicherung** im Ordner `backups` an,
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

Partner stehen dabei **immer direkt nebeneinander** – auch bei Ahnenschwund, wenn also zwei
Verwandte einander heiraten (etwa Cousin und Cousine). Wer mehrmals verheiratet war, steht in der
Mitte, die Partner links und rechts daneben (z. B. erste Frau – Karl – zweite Frau). Bestehende
Ansichten ändern sich erst, wenn du „Neu anordnen“ drückst.

Der Abstand zwischen den Generationen richtet sich nach der **höchsten Karte im Baum** – so sind
alle Reihen gleichmäßig. Wird eine Karte durch neue Angaben höher und rückt dadurch dicht an die
Reihe darunter, schafft „Neu anordnen“ wieder Platz (oder du ziehst die Karten von Hand).

### Neue Personen

Eine neu angelegte Person bekommt automatisch einen freien Platz in der aktuellen Ansicht: neben
dem Partner, unter (bei „Äste“: über) den Eltern oder über einem Kind. Ist der Platz belegt,
nimmt sie den nächsten freien in derselben Reihe. Alle anderen Karten bleiben stehen.

### Darstellung wechseln

Der Wechsel zwischen „Klassisch“ und „Baum mit Ästen“ (Knopf **„Darstellung“**) gilt nur für die
aktuelle Ansicht. Weil die beiden Darstellungen in entgegengesetzte Richtungen wachsen, wird
die Anordnung dabei senkrecht gespiegelt. Deine eigenen Verschiebungen bleiben erhalten. Die
**Farben** gelten für alle Ansichten mit derselben Darstellung.

### Farben anpassen

Im Panel **„Darstellung“** stehen unter **„Farben“** acht Farbfelder: Hintergrund, Karte,
Karte männlich, Karte weiblich, Kartenrahmen, Linien, Markierung (Hervorhebung und markierte
Karten) und Schrift.

- Ein Klick auf ein Feld öffnet die Farbauswahl. Die Änderung ist **sofort** zu sehen und
  gespeichert.
- Die Farben gehören zur **Darstellung**, nicht zur Ansicht: Wer die Farben von „Klassisch“ ändert,
  ändert sie in allen Ansichten mit „Klassisch“. „Baum mit Ästen“ hat eigene Farben.
- Geänderte Felder tragen den Vermerk **„angepasst“**. **„Auf Standard zurücksetzen“** stellt
  die ursprünglichen Farben dieser Darstellung wieder her.
- Die Farben stecken in der Datenbank und sind damit in jeder Sicherung enthalten.
- Einzelne Karten hebst du nicht hier, sondern über die **Kartenfarbe (Rand)** markierter Karten
  hervor (siehe [Markierte Karten ausrichten und verteilen](#markierte-karten-ausrichten-und-verteilen)).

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
- **„Hintergrundbild anzeigen“** blendet das Bild **vorübergehend** aus, ohne es zu löschen. Das
  gilt für alle Ansichten, bis du die Seite neu lädst oder das Programm neu startest; gespeichert
  wird dabei nichts. Ausgeblendet fehlt das Bild auch im Bildexport.
- Jede Ansicht hat ihr eigenes Bild. Eine **kopierte Ansicht** bekommt eine eigene Kopie, und beim
  **Bildexport** ist das Hintergrundbild mit drin (sofern es gerade angezeigt wird).
- Sehr große Bilder verkleinert die App auf höchstens 4096 Pixel Kantenlänge, Metadaten wie
  Aufnahmeort entfernt sie. Das Bild liegt bei den Fotos und ist deshalb in jeder Sicherung enthalten.

## Bild der Ansicht exportieren

Über die Auswahl **„Bild exportieren …“** in der Seitenleiste speicherst du die aktuelle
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

## Berichte als PDF

**„Berichte …“** in der Seitenleiste (Gruppe *Export und Sicherung*) öffnet rechts das Panel
**„Bericht als PDF“**. Schneller geht es aus dem Personenformular: Der Knopf **„Bericht …“**
neben „Speichern“ öffnet dasselbe Panel mit dieser Person. Hast du im Formular noch etwas
geändert, fragt die App vorher, ob die Änderungen verworfen werden sollen – also erst speichern.

Im Panel wählst du:

- **Bericht:**
  - **Personenblatt** – eine Person ausführlich: Geburt, Tod, Beruf, Foto, Anmerkungen und
    Quellen; dazu Eltern, Geschwister, Partner und Kinder mit einer kurzen Lebenszeile. Deren
    Einzelheiten stehen auf ihrem eigenen Personenblatt.
  - **Ahnenliste** – alle Vorfahren, Generation für Generation.
  - **Nachkommenliste** – alle Nachkommen, eingerückt nach Generation, bei jedem Eintrag seine
    Partner mit Heiratsdatum.
- **Person:** im Suchfeld tippen und auswählen; **„Andere Person“** wechselt sie.
- **Generationen** (nur bei den Listen): leer lassen für alle (höchstens 99 – mehr kommen in echten Stammbäumen nicht vor), sonst eine Zahl von 1 bis 99.
  „3“ heißt bei der Ahnenliste: Person, Eltern, Großeltern.
- **Fotos, Quellenangaben, Anmerkungen:** was mit in den Bericht soll (alle drei sind angehakt).
- **Lebende Personen anonymisieren:** siehe unten (nicht angehakt).

**„PDF erstellen“** baut den Bericht. Im Browser landet er im Download-Ordner, im Programmfenster
fragt ein „Speichern unter“-Dialog nach dem Ort. Oben erscheint dann z. B. „Gespeichert:
„Ahnenliste Karl Berger.pdf“ (3 Seiten).“

### Wie die Nummern zu lesen sind

- **Ahnenliste nach Kekule:** Die Ausgangsperson hat die **1**, ihr Vater die **2**, ihre Mutter
  die **3**. Allgemein: Der Vater von Nummer *n* hat **2·n**, die Mutter **2·n + 1**. Väter
  haben also gerade, Mütter ungerade Nummern; die Großeltern sind 4–7, die Urgroßeltern 8–15.
  Fehlt jemand, fehlt auch seine Nummer – so bleibt jede Nummer immer derselben Stelle im Baum
  zugeordnet. Die Ehe der Eltern steht beim Vater.
- **Nachkommenliste nach d'Aboville:** Die Ausgangsperson hat die **1**, ihre Kinder **1.1**,
  **1.2**, **1.3** …, deren Kinder **1.1.1**, **1.1.2** usw. Die Kinder einer Person werden
  über alle ihre Ehen und Partnerschaften durchgezählt, in der Reihenfolge wie im Baum.
  Adoptiv- und Pflegekinder sind mit „(adoptiert)“ bzw. „(Pflegekind)“ gekennzeichnet.
- **„siehe Nr. …“:** Kommt eine Person ein zweites Mal vor – etwa wenn Cousin und Cousine
  geheiratet haben (*Ahnenschwund*) –, steht sie nur beim ersten Mal ausführlich. Danach verweist
  der Bericht auf diese Nummer und führt ihre Vorfahren bzw. Nachkommen nicht noch einmal auf.
- **Quellen:** Hochgestellte Zahlen hinter einer Angabe verweisen auf die Liste **„Quellen“** am
  Ende des Berichts (Titel, Autor, Archiv, Signatur, Fundstelle). Dieselbe Quelle mit derselben
  Fundstelle hat überall dieselbe Nummer.
- **Zeichen:** \* geboren, † gestorben, die zwei Ringe verheiratet; bei Partnerschaften steht
  „Partnerschaft“, bei unbekannter Art „Verbindung“; „geschieden“ bzw. „getrennt“ nennt das Ende.

Jede Seite hat unten die Fußzeile „Ahnengrün · Name des Stammbaums · erstellt am … · Seite x von
y“. Leere Angaben erscheinen nicht – es gibt keine Zeilen wie „Beruf: –“.

### Datenschutz im Bericht

**„Lebende Personen anonymisieren“** ist beim Öffnen **nicht** angehakt – Berichte sind meist
für dich oder die Familie. Willst du einen Bericht weitergeben oder veröffentlichen, setze das
Häkchen. Wer als lebend gilt, entscheidet dieselbe Regel wie beim
[GEDCOM-Export](#datenschutz-lebende-personen-anonymisieren).

Mit Häkchen erscheint eine lebende Person nur als **„Lebende Person“**: ohne Daten, Orte, Beruf,
Foto, Anmerkungen und Quellen. Ihre Stellung im Baum bleibt sichtbar, damit die Liste
zusammenhängt. Ist ein Partner lebend, bleibt bei der Verbindung nur die Art („verheiratet“,
„Partnerschaft“), Datum und Ort fehlen. Ist die gewählte Person selbst lebend, wird auch sie
anonymisiert – das Panel weist dann darauf hin, und der Bericht heißt z. B. „Ahnenliste von
Lebende Person“.

**Rechercheaufgaben** kommen nie in einen Bericht.

## GEDCOM exportieren

**GEDCOM** ist das gemeinsame Austauschformat fast aller Ahnenforschungs-Programme und -Portale
(z. B. Ancestry, MyHeritage, FamilySearch, Gramps). **„GEDCOM exportieren …“** öffnet rechts ein
Panel; **„Exportieren“** speichert alle Personen und Familien. Im Browser landet die Datei im
Download-Ordner, im Programmfenster fragt ein „Speichern unter“-Dialog nach dem Ort.

### Format und Fotos

Im Panel wählst du zwei Dinge:

- **Format:** **5.5.1** lesen fast alle Programme und Portale – im Zweifel die richtige Wahl,
  z. B. wenn du nicht weißt, womit Verwandte arbeiten. **7.0** ist der neue Standard (seit 2021)
  und kennt mehr, wird aber noch nicht überall unterstützt.
- **„Fotos mitgeben“:** Dann entsteht statt einer einzelnen Datei ein Archiv, das die
  GEDCOM-Datei und die Fotos (je Person das Foto mit seinem Bildausschnitt) enthält.

| Format | Fotos mitgeben | Ergebnis |
|---|---|---|
| 5.5.1 | aus | `stammbaum.ged` |
| 5.5.1 | an | `stammbaum.zip` – darin `stammbaum.ged` und der Ordner `photos` |
| 7.0 | aus | `stammbaum.ged` (im Format 7.0) |
| 7.0 | an | `stammbaum.gdz` – ein **GEDZIP**, das Archivformat von GEDCOM 7.0 |

Nach dem Export steht oben, wie viele Fotos mitgegeben wurden, z. B. „12 Fotos mitgegeben.“
Personen ohne Foto und Fotos, deren Datei fehlt, werden einfach übergangen. Beim Öffnen des
Panels ist immer 5.5.1 ohne Fotos eingestellt.

**An Verwandte weitergeben:** 5.5.1 mit Fotos wählen und das ZIP schicken. Manche Programme lesen
das ZIP direkt; sonst muss der Empfänger es erst entpacken und dann die `.ged` öffnen – die Fotos
findet das Programm dann im Ordner `photos` daneben. Programme, die GEDCOM 7.0 können, öffnen das
`.gdz` direkt.

Ohne „Fotos mitgeben“ enthält die Datei **keine** Verweise auf Fotos – sie würden ohne die
Bilddateien ins Leere zeigen.

### Was im Export steht

- Exportiert werden **immer alle** Personen und Familien, unabhängig von Ansicht und eingeklappten
  Zweigen.
- **Nicht** enthalten ist alles, was nur diese App kennt: Ansichten, Kartenpositionen, Farben,
  freie Texte und Hintergrundbilder.
- „divers“ kennt nur GEDCOM 7.0. In 5.5.1 wird es als „unbekannt“ exportiert.
  Partnerschaften ohne Ehe haben dort kein Heirats- oder Scheidungsereignis; ihr **Ende** wird
  deshalb als allgemeines Ereignis „Trennung“ mit Datum geschrieben, das andere Programme
  anzeigen. Damit beim späteren Wiedereinlesen nichts verloren geht, schreibt die App für
  „divers“, für Partnerschaften, für deren Beginn und Ende und für „verstorben“ ohne Datum
  zusätzliche Kennzeichen in die Datei; andere Programme übergehen sie oder lesen „verstorben“
  richtig.
- Sehr lange Anmerkungen werden bei 5.5.1 – wie der Standard es verlangt – auf mehrere Zeilen
  verteilt; andere Programme setzen sie wieder zusammen. 7.0 kennt diese Grenze nicht mehr.
- **Quellen und Belege** gehen mit: jede Quelle mit Titel, Autor, Archiv, Signatur und Notiz,
  jeder Beleg mit Fundstelle und Notiz direkt bei der belegten Angabe (Name, Geburt, Tod, Beruf,
  Heirat, Ende). Den **Link** einer Quelle kennt GEDCOM nicht – er steht als eigenes Kennzeichen
  in der Datei, das nur diese App wieder liest. **Scans** kommen mit **„Fotos mitgeben“** mit ins
  Archiv. Bei anonymisierten Lebenden fehlen die Belege ganz; mit diesem Filter gehen außerdem
  nur Quellen mit, die ein exportierter Beleg braucht – schon ein Titel wie „Tagebuch Lena“
  könnte sonst eine lebende Person verraten.
- **Orte** gehen mit **Koordinaten** (im GEDCOM-Standardformat, z. B. `N48.2107`), der
  **Kirchengemeinde** (als Anmerkung „Kirchengemeinde: …“ und als eigenes Kennzeichen für diese
  App) und der **Notiz** des Orts. GEDCOM kennt keine eigenen Ortseinträge – diese Angaben stehen
  deshalb bei jeder Geburt, jedem Tod und jeder Heirat an diesem Ort. Bei anonymisierten Lebenden
  fehlen auch die Orte.
- **Rechercheaufgaben** gehen mit allen Angaben (Titel, wo suchen, Priorität, Notiz, erledigt am)
  als eigene Kennzeichen mit, die nur diese App wieder liest – andere Programme übergehen sie.
  Mit **„Lebende Personen anonymisieren“** fehlen die Aufgaben Lebender **und alle allgemeinen
  Aufgaben**: Ihr freier Text könnte lebende Personen nennen.
- Den umgekehrten Weg beschreibt [GEDCOM importieren](#gedcom-importieren).

GEDCOM eignet sich zum Weitergeben an andere Programme, **nicht als Sicherung** dieser App. Dafür
gibt es die Sicherung.

### Datenschutz: lebende Personen anonymisieren

Im Panel ist **„Lebende Personen anonymisieren“** bei jedem Öffnen angehakt. Darunter steht, wie
viele Personen als lebend gelten, z. B. „10 von 22 Personen gelten als lebend“.

**Wer gilt als lebend?** Jede Person, bei der nichts dagegen spricht:

- Mit **Sterbedatum** (auch ungefähr) oder dem Häkchen **„verstorben“** gilt sie als verstorben.
- Sonst entscheidet das **Geburtsdatum**: Liegt der *späteste mögliche* Geburtstag mehr als
  **100 Jahre** zurück, gilt sie als verstorben. „1925“ heißt bis 31.12.1925; „um 1925“ reicht
  bis 1930 (die App rechnet bei „um“ mit ±5 Jahren); „nach 1950“ ist nach hinten offen.
- **Ohne Geburts- und Sterbedatum** gilt sie als lebend – im Zweifel wird also geschützt. Bei
  verstorbenen Vorfahren ohne Daten hilft das Häkchen „verstorben“ im Personenformular.

**Was mit Lebenden passiert:** Sie bleiben als Platzhalter in der Datei, damit die Verbindungen
stimmen (Großeltern → Platzhalter → Enkel). Statt des Namens steht dort **„Lebend“ mit
Nachnamen**. Vorname, Geburtsname, Titel, Geburt und Tod mit Orten, Beruf, Anmerkungen und Foto
fallen weg; Geschlecht und Familienverbindungen (auch Adoption, Pflege) bleiben. Ist ein Partner
einer Familie lebend, fehlen auch Heirats- und Scheidungsdatum und -ort – eine Ehe bleibt nur als
„verheiratet“ erkennbar. Belege und Rechercheaufgaben Lebender fehlen ganz, allgemeine
Rechercheaufgaben ebenso. Mit **„Fotos mitgeben“** kommt das Foto einer anonymisierten Person auch
nicht ins Archiv.

**Grenzen:** Nachname und Stellung im Baum können eine lebende Person trotzdem erkennbar machen
(„das einzige Kind von …“). Anonymisiert ist die Datei, nicht unauffindbar. Für Weitergabe an
Fremde oder Online-Plattformen ist der Filter gedacht; vollständige Daten bleiben in der App und
in der Sicherung.

**Häkchen aus:** Die Datei enthält dann **alle** Angaben, auch die Lebender. Das Panel warnt
davor. Sinnvoll nur für eigene Zwecke, z. B. um die Daten in ein zweites Programm zu übernehmen.

Der **Bildexport** (PNG/SVG/PDF) ist davon nicht betroffen: Er zeigt, was in der Ansicht zu sehen
ist.

## GEDCOM importieren

Eine GEDCOM-Datei (`.ged`) aus einem anderen Ahnenprogramm oder Portal wird zu einem **neuen
Stammbaum**. Bestehende Stammbäume bleiben unverändert – ein Zusammenführen mit einem
vorhandenen Stammbaum gibt es (noch) nicht. Gelesen werden die Versionen **5.5 / 5.5.1** (die
meisten Programme) und **7.0** (die aktuelle Version, z. B. von FamilySearch) – auch als Archiv
mit Fotos: **GEDZIP** (`.gdz`) oder ein normales **ZIP**, in dem die `.ged` und die Bilder
liegen (siehe [Fotos beim Import](#fotos-beim-import)).

1. Oben links auf den Namen des Stammbaums klicken, **„Aus GEDCOM-Datei anlegen …“** wählen.
2. Die Datei wählen (`.ged`, `.zip` oder `.gdz`). Im **Programmfenster** öffnet „Datei wählen …“
   den Windows-Dialog im Download-Ordner, weil exportierte Dateien meist dort landen.
3. Der **Name** wird aus dem Dateinamen vorgeschlagen und lässt sich ändern.
4. **„Anlegen“** – danach zeigt das Panel den **Importbericht**.
5. **„Stammbaum öffnen“** wechselt in den neuen Stammbaum; er wird dabei automatisch angeordnet.
   Schließt du das Panel stattdessen, steht der neue Stammbaum trotzdem in der Auswahl.

**Was übernommen wird:** Namen (auch Geburtsname und Titel), Geschlecht, Geburt und Tod mit Ort,
Beruf, Anmerkungen, Familien mit Heirat und Scheidung, Kinder in ihrer Reihenfolge (leiblich,
adoptiert, Pflegekind). Daten wie „ABT 1890“ oder „BET 1918 AND 1921“ werden zu „um 1890“ bzw.
„zwischen 1918 und 1921“.

**Orte** von Geburt, Tod und Heirat kommen ins [Ortsverzeichnis](#orte), gleiche Namen werden ein
Ort. Koordinaten, Kirchengemeinde (aus Dateien dieser App) und eine Notiz zum Ort werden Angaben
des Orts. Steht derselbe Ort mehrfach mit unterschiedlichen Koordinaten in der Datei, gelten die
ersten – der Importbericht nennt den Ort. Unlesbare Koordinaten und eine abweichende zweite Notiz
stehen in den Anmerkungen der Person. Orte anderer Ereignisse (Taufe, Wohnort …) bleiben Text in
den Anmerkungen, wie unten beschrieben.

**Quellen** der Datei werden zu echten [Quellen und Belegen](#quellen-und-belege):
Quellen samt Autor, Archiv und Signatur, Belege mit Fundstelle bei Name, Geburt, Tod, Beruf,
Heirat, Scheidung oder bei der Person bzw. Familie allgemein. Ein mitgeliefertes Transkript
steht in der Notiz des Belegs („Text: …“), Bilder zum Beleg werden Scans, wenn sie im Archiv
liegen.

**Rechercheaufgaben** aus Dateien dieser App kommen als [Aufgaben](#recherche) zurück – bei der
Person bzw. allgemein, mit Priorität, „wo suchen“, Notiz und Erledigt-Datum. Eine Aufgabe ohne
Titel wird übersprungen („Nicht übernommen“), ein unlesbares Erledigt-Datum macht sie zu
„erledigt ohne Datum“ (Hinweis im Bericht), eine unbekannte Priorität wird „normal“.

**Nichts geht still verloren:** Was kein eigenes Feld hat, steht danach als Zeile in den
**Anmerkungen** der Person, z. B. „Taufe: 12.03.1890 in Augsburg“, „Wohnort: …“, die Quelle zu
einer Taufe („Taufe: Quelle: Kirchenbuch Ried, S. 12“), weitere Namen oder ein Datum, das sich
nicht lesen ließ. Angaben zur
Familie (Verlobung, Notizen, Scheidung ohne Datum) stehen bei **beiden Partnern**, z. B.
„Verlobung (mit Maria Huber): 1913“. Notizen, die ein Programm als HTML gespeichert hat (z. B.
MyHeritage), werden in lesbaren Text umgewandelt; Absätze bleiben erhalten. Aus 7.0-Dateien
kommen z. B. auch „Nicht stattgefunden: Hochzeit“, „Externe Kennung: KWCB-QX3 (FamilySearch …)“,
„Bezugsperson: Hans Huber (Zeuge)“ oder „Weiterer Name (Umschrift): Ivan Petrov“ dazu.

Daten vor Christus („560 BC“) und Daten anderer Kalender (jüdisch, französisch-republikanisch)
kann das Datumsfeld nicht aufnehmen – sie stehen im Originaltext in den Anmerkungen.

**Der Importbericht** nennt, wie viele Personen, Familien, Fotos, Quellen, Belege, Scans und
Rechercheaufgaben angelegt wurden, aus welchem
Programm die Datei stammt und welcher Zeichensatz erkannt wurde. Darunter, jeweils aufklappbar:

- **In die Anmerkungen übernommen** – wie viele Zeilen je Art (Taufe, Quelle, Datei …).
- **Unlesbare Datumsangaben** – z. B. „(im Krieg)“; der Originaltext steht in den Anmerkungen.
- **Nicht übernommen** – Fotos, die nicht gingen, mit Person, Dateiname und Grund, z. B. „Lisa
  Fenster: Foto „..\geheim.jpg“ – liegt außerhalb des Ordners der GEDCOM-Datei“.
- **Hinweise und Fehler in der Datei** – z. B. ein Verweis auf eine Person, die in der Datei
  fehlt. Solche Stellen werden übersprungen, der Rest wird trotzdem übernommen. Hier steht auch,
  wenn der Import etwas umgebaut hat: Hat ein Paar nach einer Scheidung erneut geheiratet und die
  Datei führt das als eine Familie, werden daraus zwei Familien desselben Paares (wie in dieser
  App üblich); die Kinder stehen dann bei der ersten Ehe.

Dateien aus dieser App selbst (über „GEDCOM exportieren“) kommen vollständig zurück – nur
Ansichten, Farben und Texte nicht, die stehen nicht in GEDCOM. Fotos kommen mit, wenn beim Export
**„Fotos mitgeben“** angehakt war (`.zip` oder `.gdz`). Wurden beim Export Lebende
[anonymisiert](#datenschutz-lebende-personen-anonymisieren), kommen sie auch nur als „Lebend“
zurück. Zum Sichern und Zurückholen eines Stammbaums ist daher die Sicherung der richtige Weg.

**Womit der Import getestet wurde** (Stand November 2026): mit Exporten dieser App (Testfamilie,
verlustfrei), mit dem bekannten GEDCOM-5.5-„Torture Test“ (vier Varianten, fast alle Angaben,
die GEDCOM kennt, Zeichensatz ANSEL) und mit `Queen.ged`, einem MyHeritage-Export europäischer
Königshäuser (4683 Personen). Beide stammen aus der öffentlichen Sammlung
[findmypast/gedcom-samples](https://github.com/findmypast/gedcom-samples). Für GEDCOM 7.0 mit
allen 23 offiziellen Testdateien von FamilySearch
([GEDCOM.io/testfiles/gedcom70](https://github.com/FamilySearch/GEDCOM.io/tree/main/testfiles/gedcom70)),
dazu deren beiden GEDZIP-Archive mit Fotos. Dateien anderer
Programme (Ancestry, Gramps, Ahnenblatt …) sollten ebenso funktionieren, sind aber nicht eigens
geprüft – der Importbericht zeigt, wenn etwas nicht passte. Einzelheiten:
[design.md](design.md#gedcom-import-getestet-mit).

### Fotos beim Import

In einer GEDCOM-Datei stehen nur **Verweise** auf Bilder („Bilder\Oma.jpg“) – die Bilder selbst
müssen mitkommen. Das geht auf zwei Wegen:

- **Als Archiv:** viele Programme exportieren auf Wunsch ein ZIP mit der `.ged` und den Bildern,
  GEDCOM 7.0 dafür das Format GEDZIP (`.gdz`). Dieses Archiv einfach als Datei wählen – das geht
  im Programmfenster und im Browser. Im Archiv darf nur **eine** `.ged` liegen.
- **Als Ordner (nur im Programmfenster):** Liegt die `.ged` noch im Ordner, den das andere
  Programm angelegt hat, mit den Bildern daneben (z. B. in einem Unterordner), über **„Datei
  wählen …“** die `.ged` öffnen – die App findet die Bilder dann selbst. Im Browser geht das
  nicht: Dort sieht die App nur die Datei, nicht ihren Ordner. Dann die `.ged` samt Bildern in
  ein ZIP packen (im Explorer: markieren → Rechtsklick → „Komprimieren in ZIP-Datei“).

Was dabei passiert:

- Jede Person bekommt **ein Foto**: das Bild, das im anderen Programm als **Hauptbild** markiert
  ist (Ancestry, MyHeritage u. a.), sonst das **erste** Bild. Einen Bildausschnitt aus GEDCOM 7.0
  übernimmt die App; sonst gilt der übliche Startausschnitt, den du danach im Formular ändern
  kannst.
- Als Foto kommen nur **JPEG, PNG und WebP** in Frage (wie beim Hochladen). Alle **weiteren
  Dateien** – zweite Bilder, Urkunden als PDF, TIFF-Scans, Ton, Web-Links – stehen als Zeile
  „Datei: …“ in den **Anmerkungen**, damit du sie wiederfindest.
- Lässt sich das Hauptbild nicht übernehmen (nicht gefunden, beschädigt, zu groß), bekommt die
  Person **kein** Foto – die App nimmt bewusst nicht einfach das nächste Bild, das wäre oft eine
  Urkunde statt eines Porträts. In den Anmerkungen steht „(Foto nicht übernommen)“, im Bericht
  der Grund. Das Foto lässt sich danach von Hand hinzufügen.
- **Sicherheit:** Die App liest nur Bilder, die im Archiv bzw. im Ordner der `.ged` (oder
  darunter) liegen – nie Dateien anderswo auf dem Rechner oder im Netz, auch wenn die
  GEDCOM-Datei darauf verweist. Jedes Bild wird geprüft wie beim Hochladen und ohne Metadaten
  (z. B. GPS-Ort) gespeichert.

## Sicherung und Wiederherstellung

**„Sicherung erstellen“** packt alle Daten des **geöffneten** Stammbaums in eine ZIP-Datei: die Datenbank (Personen, Familien,
Quellen, Orte, Rechercheaufgaben, Ansichten, Positionen, Texte, Farben) und den Ordner mit Fotos und Hintergrundbildern. Die Datei
heißt nach Datum und Uhrzeit, z. B. `stammbaum-20261112-054704.zip`.

- Eine Kopie bleibt immer im Ordner `backups` des Stammbaums (siehe
  [Wo die Daten liegen](#wo-die-daten-liegen)). Zusätzlich bietet der Browser sie zum Herunterladen
  an bzw. das Programmfenster fragt, wohin sie gespeichert werden soll.
- Dieser Ordner liegt auf demselben Rechner. Gegen einen Festplattenschaden hilft nur
  eine Kopie **woanders**, z. B. auf einem USB-Stick oder in einer Cloud.
- Die App legt auch **von selbst** Sicherungen an: vor jedem Löschen von Personen (einzeln im
  Formular oder mehrere markierte auf einmal), vor jedem Wiederherstellen, vor dem
  [Zusammenführen doppelter Orte](#doppelte-orte-zusammenführen) und beim ersten Öffnen
  eines Stammbaums mit einer **neuen Programmversion**, wenn diese die Datenbank umbauen muss
  (`…-vor-update.zip`). Mit dieser Sicherung kommst du auch dann an den alten Stand, wenn du zur
  vorigen Programmversion zurückkehren willst. Der Anlass steht im Dateinamen, z. B.
  `stammbaum-20261112-174903-vor-loeschen.zip`.
- Jede Sicherung enthält alle Fotos und braucht entsprechend Platz (derzeit einige MB). Alte
  Sicherungen löschst du im Panel „Wiederherstellen …“ (siehe unten). Die App löscht **nie** von
  selbst eine Sicherung.

### Wiederherstellen per Knopf

**„Wiederherstellen …“** in der Seitenleiste öffnet rechts ein Panel mit allen Sicherungen des
geöffneten Stammbaums, die neueste oben. Wiederherstellen ersetzt nur den geöffneten Stammbaum;
die anderen bleiben unberührt. Eine Sicherung als **zusätzlichen** Stammbaum holst du mit
[„Aus Sicherung anlegen …“](#mehrere-stammbäume). Je Eintrag siehst du Datum und Uhrzeit, den Anlass (von Hand
erstellt, vor dem Löschen, vor dem Wiederherstellen, vor dem Zurücksetzen), die Zahl der Personen
und die Dateigröße. Steht statt der Personenzahl **„beschädigt“**, lässt sich die Datei nicht
lesen und taugt nicht zum Wiederherstellen.

- **Wiederherstellen** am Eintrag: Nach einer Rückfrage mit dem Datum wird der Stand dieser
  Sicherung zurückgeholt – Personen, Familien, Ansichten, Farben **und** Fotos. Danach lädt die
  Seite neu.
- **Andere Datei wählen …**: dasselbe für ein ZIP, das nicht im Ordner `backups` liegt, z. B. vom
  USB-Stick oder aus der Cloud. Im **Programmfenster** startet der Windows-Dialog im Ordner
  `backups` des geöffneten Stammbaums, im Browser beim zuletzt benutzten Ordner.
- **Löschen** am Eintrag: entfernt die Sicherungsdatei nach einer Rückfrage endgültig.

**Der Weg zurück:** Vor jedem Wiederherstellen sichert die App den aktuellen Stand als
`…-vor-wiederherstellen.zip`. Die Meldung nach dem Wiederherstellen nennt den Namen. War es die
falsche Sicherung, stellst du einfach diese Datei wieder her und bist genau dort, wo du vorher
warst.

**Was die App vorher prüft** – scheitert eine Prüfung, kommt eine Meldung und es ändert sich
**nichts**:

- Ist es überhaupt eine Stammbaum-Sicherung (ZIP mit lesbarer Stammbaum-Datenbank)?
- Stammt sie aus einer **älteren** Programmversion, wird sie automatisch auf den heutigen Stand
  gebracht. Stammt sie aus einer **neueren** Version, lehnt die App sie ab.
- Dateien mit verdächtigen Pfaden oder ungewöhnlicher Größe sowie Datenbanken mit fremden
  Bestandteilen werden abgelehnt. So kann eine untergeschobene Datei keinen Schaden anrichten.

Das Wiederherstellen geschieht **ganz oder gar nicht**: Geht mitten drin etwas schief, bleiben
Daten und Fotos so, wie sie vorher waren.

Alles, was nach der gewählten Sicherung eingegeben wurde, ist danach nicht mehr zu sehen (es
steckt aber in der automatischen Sicherung davor). Vor größeren Umbauten lohnt sich trotzdem eine
eigene Sicherung.

### Notweg: Wiederherstellen von Hand

Nur nötig, wenn das Programm gar nicht mehr startet:

1. Den Stammbaum **schließen**. Läuft er noch, ist die Datenbank gesperrt.
2. Den Ordner des betroffenen Stammbaums unter `data/baeume` suchen (der Name steht in
   `baum.json`) und zur Vorsicht kopieren, falls doch noch etwas daraus gebraucht wird.
3. Die ZIP-Datei in diesen Ordner entpacken und dabei `stammbaum.db` und den Ordner
   `photos` **ersetzen**.
4. Den Stammbaum wieder starten. Eine Sicherung aus einer älteren Programmversion wird beim Start
   automatisch auf den heutigen Stand gebracht.
