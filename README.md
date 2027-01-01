# Virtueller Chemiebaukasten MK1 · v1.4.0

Virtueller Chemiebaukasten in 3D als lokales Programm für Windows (eine einzelne exe) und Mac mit Apple-Chip, keine Web-App.
Aus Glasgeräten einen Aufbau zusammenstecken, Chemikalien zugeben und zusehen, was passiert: Flüssigkeiten ziehen Schlieren,
Niederschläge sinken ab, Gase perlen, Kristalle wachsen, Dampf kondensiert im Kühler. Alles läuft offline, es werden keine
Daten übertragen.

![Destillation](docs/uebersicht.png)

![Gießen und Elefantenzahnpasta](docs/animation.gif)

| Titration mit Messkurve | Eigener Aufbau, Chemikalie zugeben |
|---|---|
| ![Titration](docs/titration.png) | ![Aufbau](docs/aufbau.png) |

![Neun der Versuche](docs/versuche.png)

**Stoffe über ihre Formel hinzufügen:**

![Formelfeld, Gas einleiten und Chloroform unter Wasser](docs/formel.png)

**Freie Reaktionen außerhalb der Versuche:**

![Neun freie Reaktionen](docs/reaktionen.png)

**Entweichende Gase und Schläuche:**

![Chlor, Wasserstoff und Kohlenstoffdioxid entweichen](docs/gase.png)

![Gas drückt Flüssigkeit durch einen Schlauch, eine Pumpe fördert weiter](docs/schlauch.png)

> **Wichtig:** Die Rechnung ist vereinfacht und dient der Veranschaulichung. Sie ist keine Anleitung für echte Versuche. Dort
> gehören Mengen, Gefahren und Schutzmaßnahmen in die Hand einer Fachkraft.

## Bedienung

| Was | Wie |
|---|---|
| Versuch starten | Links unter **Versuche** einen Aufbau wählen, dann **Nächster Schritt** oder **Automatisch** |
| Gerät auf den Tisch | Unter **Geräte** ziehen oder anklicken |
| Teile verbinden | Gerät an ein anderes ziehen, passende Anschlüsse leuchten auf und rasten ein |
| Chemikalie zugeben | Unter **Chemikalien** auf ein Gefäß oder eine freie Stelle ziehen, Menge und Konzentration wählen |
| Stoff über die Formel | **+ Formel** oder Strg+F, Formel eingeben (zum Beispiel `H2O`), Eingabetaste |
| Umfüllen | Gefäß auf ein anderes ziehen oder **Umfüllen …** |
| Anzünden und löschen | Gefäß anklicken: **Brennender Span** zündet, **Flamme abdecken** erstickt das Feuer |
| Aufräumen | **Aufwischen** entfernt Pfützen und Scherben, **Rückgängig** holt ein zersprungenes Glas zurück |
| Einstellen | Gerät anklicken: Gas, Luft, Temperatur, Rührer, Hahn, Höhe, Kippen, Spannung |
| Schlauch legen | **Schlauch mit Glasrohren** anklicken oder ziehen, dann beide Gefäße wählen. Oder Gefäß anklicken, **Schlauch zu …** |
| Schlauch einstellen | Schlauch anklicken: **Ansaugen**, **Pumpe**, **Klemme**, **Richtung umkehren**, Höhe der Rohrspitze |
| Kamera | Freie Fläche oder rechte Maustaste ziehen, Mausrad zoomt, Umschalt verschiebt, Doppelklick geht nah heran |
| Zeitraffer | 1× bis 100× für Reaktionen, Wärme und Ausfluss |
| Tasten | Leertaste Pause, L Licht, R drehen, Entf entfernen, F nah heran, H Kamera zurück, Strg+Z rückgängig, F1 Hilfe |

Rechts stehen Volumen, Temperatur, pH-Wert, Zusammensetzung, die Messkurve (auch als CSV) und das Laborjournal mit den
erkannten Reaktionen samt Gleichung. Aufbauten lassen sich mit allen Inhalten speichern (`.labor`). Beim Beenden merkt sich das
Programm den Tisch.

## 27 geführte Versuche

| Versuch | Worum es geht |
|---|---|
| Säure-Base-Titration | Natronlauge aus der Bürette in Salzsäure tropfen, bis der Indikator umschlägt. |
| Destillation von Ethanol und Wasser | Kolben, Aufsatz, Liebigkühler und Vorlage: Ethanol siedet zuerst. |
| Elefantenzahnpasta | Kaliumiodid zersetzt Wasserstoffperoxid schlagartig, Spülmittel macht daraus eine Schaumsäule. |
| Chemischer Garten | Aus Salzkristallen wachsen in Wasserglas bunte Röhren nach oben. |
| Goldregen | Blei(II)-iodid löst sich in der Hitze und fällt beim Abkühlen als goldene Plättchen aus. |
| Flammenfärbung | Salze färben die Brennerflamme, jedes Metall hat seine eigene Farbe. |
| Wasserstoff herstellen und nachweisen | Zink und Salzsäure entwickeln Wasserstoff, der Kolbenprober misst sein Volumen. |
| Kohlenstoffdioxid und Kalkwasser | Marmor und Salzsäure liefern CO₂, es trübt Kalkwasser. |
| Heber: mit dem Schlauch umfüllen | Einmal angesaugt, läuft die Flüssigkeit von selbst in das tiefere Gefäß. |
| Flüssigkeit mit Gasdruck fördern | Kohlenstoffdioxid drückt gefärbtes Wasser durch das lange Glasrohr ins Becherglas. |
| Silberbaum | An Kupferdraht wachsen Silbernadeln, die Lösung wird blau. |
| Verkupferter Nagel | Eisen verdrängt Kupfer aus der Lösung. |
| Elektrolyse von Wasser | Strom zerlegt Wasser in Wasserstoff und Sauerstoff, ein Indikator zeigt Säure und Lauge. |
| Kupfer abscheiden mit Strom | An der Kathode wächst eine Kupferschicht, die Lösung verblasst. |
| Leuchtendes Luminol | Chemolumineszenz: kaltes blaues Licht aus dem Kolben. |
| Blue-Bottle-Versuch | Schütteln färbt blau, Stehen entfärbt wieder. |
| Rotkohl-Regenbogen | Der Küchenindikator zeigt sechs verschiedene pH-Werte. |
| Fällen und Filtrieren | Kupferhydroxid ausfällen und mit dem Filter abtrennen. |
| Kupfersulfat und Kristallwasser | Erhitzen macht das blaue Salz weiß, ein Schuss Wasser bringt das Blau zurück. |
| Ioduhr | Erst passiert nichts, dann wird die Lösung schlagartig blauschwarz. |
| Öl und Wasser trennen | Schütteln, warten, unten ablassen. |
| Farbwechsel mit Wärme | Cobaltchlorid in Salzsäure: kalt rosa, heiß blau. |
| Natron-Vulkan | Natron, Spülmittel und Essig schäumen über. |
| Kristalle aus heißer Lösung | Kaliumnitrat löst sich heiß sehr gut und kristallisiert beim Abkühlen in Nadeln. |
| Heißes Eis (Taschenwärmer) | Eine übersättigte Natriumacetat-Lösung erstarrt am Impfkristall und wird heiß. |
| Silberspiegel | Traubenzucker reduziert Silber-Ionen, das Reagenzglas wird zum Spiegel. |
| Magnesium verbrennen | Gleißend weißes Licht und weißes Magnesiumoxid. |

## Schläuche und Glasrohre

Ein Schlauch verbindet zwei Gefäße und leitet Gas oder Flüssigkeit, je nachdem, was am Rohrende ansteht. Am offenen Gefäß steckt von
selbst ein Glasrohr in der Öffnung. Auf einem Schliff sitzt ein Stopfen:

| Teil | Wofür |
|---|---|
| Stopfen mit Gasableitung | Gas aus einem Kolben in ein anderes Gefäß oder in den Kolbenprober leiten |
| Stopfen mit zwei Glasrohren | Ein Rohr bis in die Flüssigkeit, eins im Gasraum: Waschflasche oder Überdrücken mit Gas |
| Schlauch mit Glasrohren | Verbindet zwei Gefäße, mehrere Schläuche hintereinander sind möglich |

Was fließt, ergibt sich aus Druck und Höhe:

- **Heber:** Nach **Ansaugen** läuft die Flüssigkeit von selbst, solange der Spiegel auf der anderen Seite tiefer liegt
- **Gasdruck:** Gas aus einer Reaktion drückt Gas oder Flüssigkeit weiter. Ist die Klemme zu, steigt der Druck, bis der Stopfen herausfliegt
- **Pumpe:** fördert bis 10 ml/s, auch aufwärts. Taucht das Rohr nicht ein, fördert sie Gas
- **Unterdruck:** Kühlt ein Kolben ab oder löst sich das Gas darin, zieht er Flüssigkeit an

Der Schlauch zeigt Farbe und Richtung der Strömung. In den Kolbenprober passt nur Gas. Ein Rohr bis zum Boden lässt einen Rest stehen,
der mit der Höhe der Rohrspitze wächst.

## Gase sehen

Farbige Gase wie Chlor, Brom und Stickstoffdioxid füllen das Gefäß von unten und quellen über den Rand. Farblose Gase wären in echt
unsichtbar, deshalb zeigt das Programm sie als feine Schlieren mit aufsteigender Formel: Wasserstoff steigt schnell auf,
Kohlenstoffdioxid sinkt über den Rand. Am Gefäß steht, welches Gas mit wie viel ml/min entsteht, in der Karte **Inhalt** auch die Menge
seit Beginn. Ausschalten lässt sich das unter **Mehr › Entweichende Gase anzeigen**.

## Stoffe über die Formel

Formel ins Feld eingeben, Eingabetaste, Menge wählen. Ist noch kein Gefäß da, stellt das Programm eins hin. Es vergleicht die
Zusammensetzung und zeigt alle passenden Stoffe mit Molmasse.

| Eingabe | Beispiele |
|---|---|
| Einfache Formel, auch klein geschrieben | `H2O`, `NaCl`, `nacl`, `C6H12O6` |
| Klammern und Kristallwasser | `Ca(OH)2`, `K4[Fe(CN)6]`, `CuSO4*5H2O` |
| Strukturformel | `CH3COOH`, `C2H5OH`, `CH3-CH2-OH` |
| Zustand angeben | `HCl(g)`, `NaCl(aq)`, `H2O(s)` |
| Name statt Formel | `Aceton`, `Silberchlorid` |

Erkannt werden:

- alle Stoffe im Regal und alle Niederschläge und Produkte, die das Programm kennt
- **Salze, Säuren und Laugen aus bekannten Ionen**, zum Beispiel `Co(NO3)2`, `(NH4)2SO4` oder `KH2PO4`. Sie lösen sich, fällen aus
  und reagieren wie ihre Ionen. Wo kein Wert hinterlegt ist, ist die Löslichkeit geschätzt, das steht dann dabei
- **weitere Flüssigkeiten:** Methanol, Isopropanol, Aceton, Ethylenglykol, Diethylether, Hexan, Cyclohexan, Octan, Toluol, Benzol,
  Essigsäureethylester, Dichlormethan, Chloroform, Tetrachlormethan. Die drei letzten sinken unter das Wasser
- **Gase:** O₂, H₂, N₂, CO₂, CO, Cl₂, HCl, NH₃, SO₂, H₂S, NO, NO₂, C₂H₂, CH₄, C₂H₄, C₂H₆, C₃H₈, C₄H₁₀, He, Ne, Ar. Sie strömen durch ein Glasrohr
  ins Gefäß oder in den Kolbenprober
- **weitere Feststoffe**, darunter Rohrzucker, Harnstoff, Vitamin C, Benzoesäure, Naphthalin, Quarzsand, Phosphor(V)-oxid, Gold und Platin

**Eigener Stoff:** Ist die Formel gültig, der Stoff aber nicht hinterlegt, legt **Eigenen Stoff anlegen …** ihn mit Name, Zustand, Farbe,
Dichte und Löslichkeit an. Er lässt sich einfüllen, mischen und umfüllen, nimmt aber an keiner Reaktion teil, und das Programm zeigt für ihn
keine Gefahren an. Eigene Stoffe werden mit dem Aufbau gespeichert.

## 37 Geräte und 120 Chemikalien im Regal

- **Glasgeräte:** Becherglas 100 ml, Becherglas 250 ml, Becherglas 600 ml, Erlenmeyerkolben 100 ml, Erlenmeyerkolben 250 ml, Erlenmeyerkolben 500 ml, Rundkolben 250 ml, Rundkolben 500 ml, Dreihalskolben 500 ml, Reagenzglas, Messzylinder 100 ml, Messkolben 250 ml, Kristallisierschale, Abdampfschale, Porzellantiegel, Bürette 50 ml, Scheidetrichter 250 ml, Tropftrichter 100 ml, Trichter mit Filterpapier, Destillieraufsatz, Liebigkühler, Vorstoß
- **Gas & Schläuche:** Stopfen mit Gasableitung, Stopfen mit zwei Glasrohren, Schlauch mit Glasrohren, Gummistopfen, Kolbenprober 100 ml
- **Aufbau:** Stativ mit Klemme, Reagenzglasständer, Dreifuß mit Keramiknetz
- **Wärme & Strom:** Bunsenbrenner, Heizplatte mit Magnetrührer, Netzgerät mit Elektroden, Magnesiastäbchen
- **Messen:** Thermometer, pH-Meter, Laborwaage

Die Chemikalien sind sortiert nach Haushalt, Säuren & Basen, Lösungen, Salze, Metalle & Stücke, Oxide &
Nichtmetalle, Indikatoren & Farben.

## Was gerechnet wird

- **Lösungen:** pH-Wert aus der Ladungsbilanz mit schwachen Säuren und Basen, Löslichkeit und Fällung über Löslichkeitsprodukte,
  Komplexe, sechs Indikatoren, Farbe aus Konzentration und Schichtdicke
- **Reaktionen beliebiger Mischungen:** Das Programm fragt keine Liste fertiger Paare ab, sondern wendet Regeln an.
  - Redoxreaktionen in Lösung aus 24 Halbreaktionen und ihren Potentialen, die Gleichung setzt das Programm selbst zusammen
  - Metalle in Säuren, Laugen, Salpetersäure, konzentrierter Schwefelsäure und Salzlösungen nach der Spannungsreihe
  - Alkalimetalle in Wasser, Branntkalk, Carbid, Oxide in Säure und Lauge
  - Verbrennung, Zersetzung in der Hitze, Metalle mit Schwefel, Iod, Chlorgas und Metalloxiden
  - Gase, die entweichen, sich lösen oder miteinander reagieren, zündfähige Gemische, brennende Flüssigkeiten
- **Gefahren:** Giftige Gase ziehen als farbige Schwaden über den Tisch, Alkalimetalle verpuffen, heißes Öl und Wasser ergeben
  einen Feuerball, Glas zerspringt. Eine Warnung im Bild und das Laborjournal erklären, was passiert ist.
- **Gasraum und Schläuche:** Gleichgewicht zwischen gelöstem und freiem Gas, Druck in geschlossenen Kolben aus Gasmenge, Wärme und
  Wasserdampf, Strömung durch Schläuche nach Druck, Höhe und Eintauchtiefe
- **Wärme:** Lösungs- und Reaktionswärme, Brenner, Heizplatte, Wasserbad, Verdunsten, Sieden von Ethanol-Wasser-Gemischen
- **Bewegung:** 3D-Strömung in jedem Gefäß (Schlieren, Rührwirbel, Wärmeströmung), Gießen nach Neigung und Füllhöhe, Schwappen,
  Blasen, Absetzen, Schaum, Dampf, Kristallwachstum

**Grenzen:** Alle Reaktionen der Chemie kann kein Programm abbilden. Gerechnet wird, was sich aus den Regeln oben für die
hinterlegten Stoffe ergibt. Eine Formel allein sagt nicht, wie ein Stoff reagiert: Für die zusätzlichen organischen Stoffe rechnet das
Programm nur Mischen, Sieden, Brennen und das Ausschütteln von Iod und Brom. Passiert nichts, sagt das Laborjournal warum: weil keine Reaktion zu erwarten ist, weil erst Hitze oder eine
Zündung nötig ist oder weil die Mischung gesperrt ist. Sprengstoffe, Kampfstoffe und Drogen sind nicht enthalten.
Jedes Gefäß ist chemisch gut durchmischt gerechnet, die Schlieren sind eine Darstellung darüber. Geschwindigkeiten sind
auf gute Sichtbarkeit eingestellt.

## Gesperrte Reaktionen

Einige gefährliche Mischungen stellt das Programm absichtlich nicht nach. Es erkennt sie im Gefäß, hält Feuer und Erhitzen an und
zeigt im Laborjournal und in der Karte **Inhalt**, warum die Reaktion gesperrt ist, dazu einen Warnhinweis. Die Beschreibungen sind
allgemein gehalten und nennen keine Produkte, Mengen oder Bedingungen.

![Gesperrte Mischung mit Begründung und Warnhinweis](docs/gesperrt.png)

| Gesperrte Mischung | Warum gesperrt | Warnhinweis |
|---|---|---|
| **Cyan-Verbindung mit starker Säure oder starkem Oxidationsmittel** | Dabei können sehr giftige Gase entstehen, die man nicht sicher sieht oder riecht. Das Programm stellt diese Reaktion deshalb nicht nach. | Lebensgefahr beim Einatmen. Nie mischen, nie zusammen erhitzen und Abfälle getrennt sammeln. |
| **Halogen mit Ammoniak** | Aus Iod oder Brom und Ammoniak können giftige und gefährlich instabile Stoffe entstehen. Das Programm stellt diese Reaktion deshalb nicht nach. | Vergiftungs- und Explosionsgefahr. Nie mischen, auch nicht in kleinen Mengen. Auch Chlorreiniger und Ammoniak gehören nie zusammen. |
| **Konzentrierte oder oxidierende Säure mit organischem Stoff** | Solche Säuren greifen organische Stoffe an und werden dabei sehr heiß. Die Reaktion kann sich selbst beschleunigen und gefährliche Stoffe bilden, deshalb ist sie gesperrt. | Brand- und Explosionsgefahr, schwere Verätzungen, giftige Gase. Nie mischen, auch nicht im Abfallbehälter. |
| **Konzentrierte Schwefelsäure mit Oxidationsmittel** | Die Säure macht aus dem Oxidationsmittel sehr aggressive und teils instabile Stoffe. Der Verlauf lässt sich nicht verlässlich vorhersagen, deshalb ist die Reaktion gesperrt. | Explosionsgefahr, schwere Verätzungen, giftige Dämpfe. Nie mischen und nie zusammen lagern. |
| **Wasserstoffperoxid mit organischem Stoff** | Oft passiert zuerst nichts, dann kann die Reaktion plötzlich heftig werden. Außerdem können instabile Stoffe entstehen. Deshalb ist sie gesperrt. | Explosionsgefahr und Verätzungen. Nie mischen, nie erhitzen und nie in geschlossenen Gefäßen aufbewahren. |
| **Alkalimetall mit Schwefel, Iod oder Chlorkohlenwasserstoff** | Lithium, Natrium, Kalium und Calcium können mit diesen Stoffen schlagartig und sehr heiß reagieren. Das Programm stellt diese Reaktion deshalb nicht nach. | Brand- und Verpuffungsgefahr. Nie zusammenbringen, verreiben oder erhitzen. Metallbrände nie mit Wasser löschen. |
| **Oxidationsmittel mit brennbarem Stoff** | Der eine Stoff liefert den Sauerstoff, mit dem der andere verbrennt. So ein Gemisch braucht keine Luft, lässt sich nicht ersticken und kann sehr heftig reagieren. Deshalb ist die Reaktion gesperrt. | Brand- und Explosionsgefahr. Wärme, Funken oder Reibung können genügen. Nie mischen, nie verreiben und getrennt lagern. |
| **Oxidierende Lösung mit organischem Stoff** | Was entsteht und wie schnell, hängt stark von Konzentration, Temperatur und Säuregehalt ab. Das Programm kann den Verlauf nicht verlässlich berechnen, deshalb ist die Reaktion gesperrt. | Das Gemisch kann sich erhitzen, spritzen oder reizende Gase abgeben. Nicht erwärmen, nicht verschließen, Reste nicht eintrocknen lassen. |
| **Acetylen mit Silber- oder Kupfersalz** | Aus Acetylen und manchen Metallsalzen können sehr empfindliche Stoffe entstehen, die schon bei leichter Berührung heftig zerfallen. Deshalb ist die Reaktion gesperrt. | Explosionsgefahr. Acetylen nie mit Silber, Kupfer oder deren Salzen zusammenbringen, auch nicht in Leitungen und Armaturen. |

Fehlt eine Mischung in dieser Tabelle, heißt das nicht, dass sie in echt ungefährlich ist.

## Bauen mit GitHub Actions

Den ganzen Inhalt dieses Ordners in ein Repository legen, auch den versteckten Ordner `.github` (im Finder mit ⌘+Umschalt+Punkt
sichtbar machen). Jeder Push auf `main` baut die exe und die Mac-App, testet beide und legt für jede neue Versionsnummer ein
Release mit drei ZIP-Dateien an: Windows, Mac und Offline-Build-Kit. Die Version steht in `chemiebaukasten/__init__.py`.

- **Windows:** ZIP entpacken, `Virtueller-Chemiebaukasten-MK1.exe` starten. Weil die exe nicht signiert ist, fragt Windows eventuell nach:
  „Weitere Informationen“ › „Trotzdem ausführen“.
- **Mac (Apple-Chip, ab macOS 14):** Beim ersten Start Rechtsklick auf die App › „Öffnen“. Lässt macOS das nicht zu, unter
  Systemeinstellungen › Datenschutz & Sicherheit auf „Dennoch öffnen“ klicken.

## Bauen ohne Internet

Der Ordner `offline_build_kit` baut die exe auf einem Windows-10-PC und die Mac-App auf dem Mac, beides offline. Der Mac lädt
vorher einmal alle Pakete. Anleitung: [offline_build_kit/ANLEITUNG.md](offline_build_kit/ANLEITUNG.md).

## Voraussetzungen

Eine Grafikkarte mit OpenGL 3.3, das kann praktisch jede seit etwa 2010. Läuft das Bild zu langsam, senkt das Programm die Auflösung von
selbst (einstellbar unter **Mehr › Darstellungsqualität**).

Fehlt unter Windows eine passende Grafikkarte, zum Beispiel über eine Fernverbindung oder in einer virtuellen Maschine, merkt das
Programm das beim Start und lässt den Prozessor zeichnen. Der erste Start dauert dann bis zu einer Minute, und das Bild ist gröber. Mit
dem Zusatz `--software` lässt sich das auch erzwingen.

## Ordner

```
Virtueller-Chemiebaukasten-MK1.py     Startdatei
Virtueller-Chemiebaukasten-MK1.spec   Bauplan für exe und Mac-App
chemiebaukasten/          Programm
  stoffe.py                 Stoffdaten und Chemikalienregal
  weitere.py                zusätzliche Lösungsmittel, Gase und Feststoffe
  formel.py, formelfeld.py  Formeln lesen, Stoffe finden, eigene Stoffe
  chemie.py                 Gleichgewichte, Reaktionen der Versuche, Wärme
  reaktionen.py             allgemeine Regeln für beliebige Mischungen, Feuer und Gase
  stroemung.py              3D-Strömung im Gefäß
  geraete.py, netz.py       Glas- und Laborgeräte als 3D-Modelle
  labor.py                  Laborwelt, Verbindungen, Animationen
  leitung.py                Schläuche und Glasrohre
  versuche.py               geführte Versuche
  zeichner.py, schattierung.py   3D-Darstellung (OpenGL)
  ansicht3d.py, fenster.py, bausteine.py, thema.py   Oberfläche
  selbsttest.py             Prüfung der fertigen exe und App
  grafik.py                 prüft die Grafikkarte, weicht auf Software-Grafik aus
  umzug.py                  übernimmt Einstellungen aus der Zeit vor der Umbenennung
assets/                   Symbol und Vorschaubilder
docs/                     Bilder für dieses README
offline_build_kit/        Bauen ohne Internet
tests/                    automatische Tests
tools/                    erzeugt Symbole und README-Bilder
lizenzen/, LIZENZEN.md    Lizenzen der Bibliotheken
```
