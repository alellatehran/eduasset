#!/usr/bin/env bash
set -euo pipefail
DEST="${EDUASSET_INSTALL_DIR:-$HOME/.local/share/eduasset}"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICON="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/scalable/apps/eduasset.svg"
rm -f "$APPS/eduasset.desktop" "$ICON"
if [ "${1:-}" = "--purge" ]; then
  printf 'This permanently deletes the installed application, database, backups, and reports at %s. Type DELETE to continue: ' "$DEST"
  read -r answer
  if [ "$answer" = "DELETE" ]; then rm -rf -- "$DEST"; echo "EduAsset and its local data were deleted."; else echo "Purge cancelled. Application files and data remain at $DEST."; fi
else
  echo "Application shortcut removed. Program files and all data remain at $DEST."
  echo "To permanently delete everything, run: ./uninstall.sh --purge"
fi
