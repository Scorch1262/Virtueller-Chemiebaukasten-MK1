#!/bin/bash
# Baut die Mac-App auf dem eigenen Mac mit Apple-Chip (alternativ zu GitHub Actions). Braucht Python 3.11 bis 3.13.
if [ -z "$BASH_VERSION" ]; then exec /bin/bash "$0" "$@"; fi
set -e
cd "$(dirname "$0")"
if [ "$(uname -m)" != "arm64" ]; then
  echo "Dieses Skript braucht einen Mac mit Apple-Chip (M1 oder neuer)."
  exit 1
fi
PY="$(command -v python3.12 || command -v python3.13 || command -v python3.11 || command -v python3)"
"$PY" -m venv .venv
.venv/bin/python -m pip install -r requirements.txt pyinstaller==6.22.3
.venv/bin/python -m PyInstaller --noconfirm --clean Virtueller-Chemiebaukasten-MK1.spec
echo
echo "Fertig: dist/Virtueller-Chemiebaukasten-MK1.app"
