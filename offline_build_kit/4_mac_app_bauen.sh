#!/bin/bash
# Schritt 4 - auf dem Mac (ohne Internet): baut Virtueller-Chemiebaukasten-MK1.app. Vorher einmal Schritt 1 mit Internet ausfuehren.
# Aufruf:  bash 4_mac_app_bauen.sh
if [ -z "$BASH_VERSION" ]; then exec /bin/bash "$0" "$@"; fi
cd "$(dirname "$0")" || exit 1

if [ "$(uname -s)" != "Darwin" ] || [ "$(uname -m)" != "arm64" ]; then
  echo "FEHLER: Die Mac-App laesst sich nur auf einem Mac mit Apple-Chip (M1 oder neuer) bauen."
  exit 1
fi
if ! xcode-select -p >/dev/null 2>&1; then
  echo "FEHLER: Die Befehlszeilenwerkzeuge von Apple fehlen. Einmalig mit Internet:  xcode-select --install"
  exit 1
fi
PY="$(cat pakete_mac/.python 2>/dev/null)"
if [ -z "$PY" ] || [ ! -x "$PY" ]; then
  echo "FEHLER: Die Mac-Pakete fehlen. Zuerst mit Internet:  bash 1_mac_pakete_herunterladen.sh"
  echo "        Gebraucht wird Python 3.11, 3.12 oder 3.13 fuer Apple-Chips, zum Beispiel von python.org oder aus Conda."
  exit 1
fi
"$PY" skripte/installieren.py && "$PY" skripte/bauen.py
