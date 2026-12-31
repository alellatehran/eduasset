#!/usr/bin/env bash
set -euo pipefail
umask 077
SOURCE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
DEST="${EDUASSET_INSTALL_DIR:-$HOME/.local/share/eduasset}"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/scalable/apps"
mkdir -p "$DEST" "$APPS" "$ICON_DIR"
chmod 700 "$DEST"
if [ "$SOURCE" != "$DEST" ]; then
  if [ -f "$DEST/data/eduasset.sqlite" ]; then echo "Existing database detected; application files will be upgraded while data, backups, and reports are preserved."; fi
  if ! command -v rsync >/dev/null 2>&1; then echo "Please install rsync first (sudo apt install rsync)." >&2; exit 2; fi
  rsync -a --delete --exclude='/data/' --exclude='/backups/' --exclude='/reports/' --exclude='/__pycache__/' --exclude='*.pyc' "$SOURCE/" "$DEST/"
  if [ ! -f "$DEST/data/eduasset.sqlite" ]; then mkdir -p "$DEST/data"; if [ -f "$SOURCE/data/eduasset.sqlite" ] && [ ! -e "$DEST/data/eduasset.sqlite" ]; then cp "$SOURCE/data/eduasset.sqlite" "$DEST/data/eduasset.sqlite"; fi; fi
fi
chmod +x "$DEST/launch-english.sh"
cp "$DEST/assets/eduasset.svg" "$ICON_DIR/eduasset.svg"
python3 - "$DEST" "$APPS/eduasset.desktop" <<'PY'
from pathlib import Path
import sys
dest=Path(sys.argv[1]).resolve()
def esc(s): return str(s).replace('\\','\\\\').replace(' ','\\ ').replace('$','\\$').replace('`','\\`')
Path(sys.argv[2]).write_text('[Desktop Entry]\nVersion=1.0\nType=Application\nName=EduAsset\nGenericName=Educational Asset Management\nComment=Manage educational equipment and procurement\n' + f'Exec={esc(dest / "launch-english.sh")}\n' + 'Icon=eduasset\nTerminal=false\nCategories=Office;Education;\nStartupNotify=true\n',encoding='utf-8')
PY
if command -v update-desktop-database >/dev/null 2>&1; then update-desktop-database "$APPS" >/dev/null 2>&1 || true; fi
echo "EduAsset installed. Launch it from the applications menu or: $DEST/launch-english.sh"
echo "User data is stored in: $DEST/data"
