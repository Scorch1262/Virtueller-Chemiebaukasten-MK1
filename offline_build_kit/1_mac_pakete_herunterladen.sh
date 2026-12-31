#!/bin/bash
# Schritt 1 - auf dem Mac (mit Internet): laedt die Pakete fuer die Windows-exe und fuer die Mac-App
# Aufruf:  bash 1_mac_pakete_herunterladen.sh          (Windows-PC mit Python 3.11, 3.12 oder 3.13)
#          bash 1_mac_pakete_herunterladen.sh 3.11     (Windows-PC nur mit Python 3.11, kleinere Datei)
if [ -z "$BASH_VERSION" ]; then exec /bin/bash "$0" "$@"; fi
cd "$(dirname "$0")" || exit 1

PY=""        # irgendein Python ab 3.8 zum Herunterladen
MACPY=""     # Python 3.11 bis 3.13 fuer Apple-Chips zum Bauen der Mac-App
MACVER=""
F="/Library/Frameworks/Python.framework/Versions"
for p in python3 python3.12 python3.13 python3.11 /opt/homebrew/bin/python3.12 /opt/homebrew/bin/python3.13 /opt/homebrew/bin/python3.11 \
         "$F/3.12/bin/python3" "$F/3.13/bin/python3" "$F/3.11/bin/python3" /opt/homebrew/bin/python3 /usr/local/bin/python3; do
  command -v "$p" >/dev/null 2>&1 || continue
  "$p" -m pip --version >/dev/null 2>&1 || continue
  if [ -z "$PY" ] && "$p" -c 'import sys; sys.exit(sys.version_info < (3, 8))' >/dev/null 2>&1; then
    PY="$p"
  fi
  if [ -z "$MACPY" ]; then
    MACVER="$("$p" -c 'import platform, sys
v = sys.version_info
ok = (3, 11) <= v[:2] <= (3, 13) and sys.platform == "darwin" and platform.machine() == "arm64"
print("%d.%d" % v[:2] if ok else "")' 2>/dev/null)"
    if [ -n "$MACVER" ]; then MACPY="$(command -v "$p")"; fi
  fi
done
if [ -z "$PY" ]; then
  echo "FEHLER: Kein Python 3 mit pip gefunden. Bitte von https://www.python.org installieren."
  exit 1
fi
echo "Benutze: $("$PY" --version 2>&1)  ($(command -v "$PY"))"
if [ -n "$MACPY" ]; then
  mkdir -p pakete_mac
  echo "$MACPY" > pakete_mac/.python
  echo "Fuer die Mac-App: Python $MACVER  ($MACPY)"
fi

# Python-Installer fuer den Windows-PC mitgeben (nur noetig, wenn dort noch kein Python installiert ist)
INSTALLER="pakete_windows/python/python-3.11.9-amd64.exe"
if [ ! -s "$INSTALLER" ]; then
  mkdir -p pakete_windows/python
  echo "Lade den Python-3.11-Installer fuer Windows ..."
  if ! curl -fL --connect-timeout 20 --progress-bar -o "$INSTALLER" \
       "https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe"; then
    rm -f "$INSTALLER"
    echo "Hinweis: Installer nicht geladen. Nicht schlimm, wenn auf dem Windows-PC schon Python 3.11, 3.12 oder 3.13 ist."
  fi
fi

"$PY" skripte/herunterladen.py --mac-python "$MACVER" "$@" || exit 1
if [ -n "$MACPY" ] && ! xcode-select -p >/dev/null 2>&1; then
  echo
  echo "Fuer die Mac-App fehlen noch die Befehlszeilenwerkzeuge von Apple. Einmalig, solange Internet da ist:  xcode-select --install"
fi
