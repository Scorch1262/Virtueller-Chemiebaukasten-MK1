# Änderungen

## 1.4.0

- Neu: Schläuche mit Glasrohren zwischen beliebigen Gefäßen, für Gas und Flüssigkeit, mit Heber, Pumpe, Klemme und einstellbarer Rohrtiefe
- Neu: „Stopfen mit zwei Glasrohren“ für Waschflasche und Überdrücken mit Gas
- Geschlossene Kolben rechnen mit echtem Druck: Gas drückt Flüssigkeit weiter, beim Abkühlen steigt sie zurück
- Farbige Gase wie Chlor und Bromdampf steigen sichtbar aus der Flüssigkeit auf, füllen das Gefäß und quellen über den Rand
- Farblose Gase wie Wasserstoff sind an Schlieren, aufsteigender Formel, Schild mit ml/min und Hinweis im Laborjournal zu erkennen
- Chlor entsteht auch aus Permanganat mit verdünnter Salzsäure (langsamer) und aus Dichromat mit konzentrierter Salzsäure
- Gase, die nur langsam entstehen, gingen im Gasraum verloren und blieben deshalb unsichtbar: behoben
- Säure auf eine Carbonatlösung schäumt sofort auf, auch wenn Carbonat im Überschuss da ist
- Zwei neue geführte Versuche: Heber und Fördern mit Gasdruck
- Aufbauten aus älteren Versionen öffnen sich weiterhin, ihr Gasschlauch wird übernommen

## 1.3.2

- Behoben: Die 3D-Ansicht startete mit vielen Grafiktreibern nicht und meldete fälschlich, die Karte könne kein OpenGL 3.3
- Behoben: Der Neustart ohne Grafikkarte führte unter Windows wieder zur selben Meldung
- Ohne passende Grafikkarte weicht das Programm unter Windows jetzt von selbst auf Software-Grafik aus
- Behoben: Beim Start blitzten unter Windows viele kleine Fenster auf
- Bei einem Fehler nennt die Meldung den wirklichen Grund
- Bei niedriger Bildrate läuft die Laborzeit nicht mehr zu langsam

## 1.3.1

- Das Projekt heißt jetzt „Virtueller Chemiebaukasten MK1“ (vorher Chemie-Labor-MK1), auch exe, Mac-App, ZIP-Dateien und Ordner
- Einstellungen und der letzte Stand werden beim ersten Start übernommen, gespeicherte `.labor`-Dateien öffnen sich weiterhin

## 1.3.0

- Stoffe lassen sich über ihre Formel hinzufügen (zum Beispiel H2O): Knopf „+ Formel“, Strg+F oder das Feld unter „Chemikalien“
- Salze, Säuren und Laugen setzt das Programm aus bekannten Ionen selbst zusammen, sie reagieren wie die aus dem Regal
- 14 weitere Flüssigkeiten, 21 Gase zum Einleiten und weitere Feststoffe, darunter Chloroform als Schicht unter dem Wasser
- Gültige, aber unbekannte Formeln werden zu einem eigenen Stoff mit Name, Farbe, Zustand und Dichte, der nicht reagiert
- Eine Chemikalie auf den leeren Tisch gezogen oder ohne Gefäß gewählt stellt von selbst ein Gefäß hin
- Neunte gesperrte Gruppe: Acetylen mit Silber- oder Kupfersalz. Die anderen Sperren gelten auch für die neuen Stoffe
- Glimmspanprobe: Auch Stickstoff, Helium und andere Gase ersticken die Flamme, in Sauerstoff brennt der Span heller
- Gefüllte Gefäße: Der Glasboden spiegelt nicht mehr durch dunkle Flüssigkeiten hindurch
- Kopfzeile: Bei schmalem Fenster werden keine Knöpfe mehr abgeschnitten, sie wandern ins Menü „Mehr“

## 1.2.0

- Gesperrte Reaktionen haben jetzt eine allgemeine Begründung und einen Warnhinweis, sortiert in acht Gefahrengruppen
- Anzeige im Laborjournal (auch in der gespeicherten Textdatei), in der Karte „Inhalt“ und als Schild im 3D-Bild
- Gesperrte Mischungen lassen sich weder anzünden noch durch Erhitzen starten
- Harmlose Mischungen wie Wasserstoffperoxid und Spülmittel gelten nicht mehr als unbekannt, sondern werden passend erklärt

## 1.1.0

- Stoffe reagieren jetzt auch außerhalb der geführten Versuche: allgemeine Regeln für Redoxreaktionen, Metalle, Fällungen,
  Verbrennung, Zersetzung, Gase und konzentrierte Säuren statt einer festen Liste
- 49 neue Chemikalien (jetzt 120), darunter Alkalimetalle, Salpetersäure, konzentrierte Schwefelsäure, Metallpulver und Oxide
- Neu in 3D: Feuer auf Flüssigkeiten, farbige Gasschwaden, glühende Gemische, Verpuffungen, Fettbrand, Kohlesäule, zerspringendes Glas
- Warnung vor Feuer und giftigen Gasen im Bild, Gase über dem Inhalt in der Stoffliste, „Flamme abdecken“
- Das Laborjournal sagt, warum bei einer Mischung nichts passiert
- Eindampfen lässt alle gelösten Salze zurück, heißes Öl kühlt durch Wassertropfen nicht mehr schlagartig auf 100 °C ab

## 1.0.0

- Erste Version: 3D-Labor mit 35 Geräten, 71 Chemikalien und 25 geführten Versuchen
- Windows-exe und Mac-App über GitHub Actions, Offline-Build-Kit für beide
