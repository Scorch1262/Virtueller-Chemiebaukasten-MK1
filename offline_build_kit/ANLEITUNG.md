# Offline-Build-Kit 1.0.1 – Virtueller Chemiebaukasten MK1

Baut `Virtueller-Chemiebaukasten-MK1.exe` auf einem Windows-10-PC und `Virtueller-Chemiebaukasten-MK1.app` auf dem Mac, beides **ohne Internet**.
Nur Schritt 1 braucht einmal Internet, er lädt alles Nötige herunter.

| Schritt | Rechner | Was passiert |
|---|---|---|
| `1_mac_pakete_herunterladen.sh` | Mac, mit Internet | lädt die Pakete für Windows und für die Mac-App, mit Prüfsummen |
| `2_win10_pakete_installieren.bat` | Windows 10, offline | prüft und installiert die Pakete in eine eigene Umgebung |
| `3_win10_exe_bauen.bat` | Windows 10, offline | testet, baut und prüft die exe |
| `4_mac_app_bauen.sh` | Mac, offline | testet, baut und prüft die Mac-App |

## Schritt 1 – Mac (mit Internet)

Im Terminal in den Ordner `offline_build_kit` wechseln und starten:

```
bash 1_mac_pakete_herunterladen.sh
```

Die Windows-Pakete für Python 3.11, 3.12 und 3.13 landen in **einer Datei**: `pakete_windows.zip` (rund 150 MB). Nur für
Python 3.11 wird sie kleiner:

```
bash 1_mac_pakete_herunterladen.sh 3.11
```

Zum Herunterladen reicht jedes Python ab 3.8, auch Anaconda. Ein zweiter Lauf lädt nur nach, was fehlt oder beschädigt ist.

## Windows-exe

**Kopieren:** Den ganzen Projektordner mit `offline_build_kit` und `pakete_windows.zip` darin auf den Windows-PC kopieren. Die Ordner
`pakete_windows` und `pakete_mac` müssen nicht mit. Am besten einen kurzen Pfad nehmen, zum Beispiel `C:\kit\Virtueller-Chemiebaukasten-MK1`.
Alternativ reicht der Ordner `offline_build_kit` allein, wenn die Projekt-ZIP (`Virtueller-Chemiebaukasten-MK1-v….zip`) darin oder daneben liegt.

**Schritt 2:** `2_win10_pakete_installieren.bat` doppelklicken. Am installierten Python ändert sich nichts. Gebraucht wird Python
3.11, 3.12 oder 3.13 mit 64 Bit. Fehlt es, liegt ein Installer in `pakete_windows.zip` im Ordner `python`, sofern Schritt 1 ihn
laden konnte.

**Schritt 3:** `3_win10_exe_bauen.bat` doppelklicken. Dauer: einige Minuten. Dabei geht kurz ein Fenster auf, das gehört zum Test.
Das Ergebnis liegt in `ausgabe`:

- `Virtueller-Chemiebaukasten-MK1.exe` – läuft allein, ohne weitere Dateien
- `Virtueller-Chemiebaukasten-MK1-v<Version>-Windows.zip` – exe mit README und Lizenzhinweisen

## Mac-App

```
bash 4_mac_app_bauen.sh
```

Voraussetzungen: Mac mit Apple-Chip und macOS 14 oder neuer, Python 3.11, 3.12 oder 3.13 für Apple-Chips (auch aus Conda) und die
Befehlszeilenwerkzeuge von Apple (einmalig mit Internet: `xcode-select --install`). Schritt 1 sucht das Python selbst aus und merkt
es sich. Das Ergebnis liegt in `ausgabe`: `Virtueller-Chemiebaukasten-MK1.app` und die passende ZIP-Datei.

## Wenn etwas nicht klappt

| Meldung | Bedeutung |
|---|---|
| `FEHLT` / `UNVOLLSTAENDIG` / `BESCHAEDIGT` | Beim Kopieren ging etwas verloren: Ordner `pakete_windows` löschen, `pakete_windows.zip` neu kopieren |
| `Die Pakete wurden nicht fuer Python 3.x geladen` | Schritt 1 mit dieser Version wiederholen, z. B. `bash 1_mac_pakete_herunterladen.sh 3.12` |
| `Kein passendes Python gefunden` | Python 3.11 bis 3.13 (64 Bit) installieren, Haken bei „Add python.exe to PATH“ |
| `Mac-App: uebersprungen` | Auf dem Mac fehlt Python 3.11 bis 3.13 für Apple-Chips. Mit Conda: `conda create -n labor python=3.12`, `conda activate labor`, Schritt 1 wiederholen |
| `Das fertige Programm fehlt nach dem Bauen` | Meist der Virenscanner: Ordner `arbeit` als Ausnahme eintragen |

Das ausführliche Protokoll liegt unter Windows in `arbeit\build.log`, auf dem Mac in `~/Library/Caches/ChemiebaukastenKit/build.log`.
Ist der Pfad zum Kit unter Windows sehr lang, liegt `arbeit` stattdessen in `%LOCALAPPDATA%\ChemiebaukastenKit`.
