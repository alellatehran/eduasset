#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
OUT="${1:-$HOME/Desktop/EduAsset-Persian}"
VERSION="$(sed 's/-python$//' "$ROOT/VERSION")"
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
PKG="$WORK/eduasset-fa"
mkdir -p "$PKG/DEBIAN" "$PKG/opt/eduasset-fa" "$PKG/usr/bin" "$PKG/usr/share/applications" "$PKG/usr/share/icons/hicolor/scalable/apps"
cp "$ROOT/packaging/debian/control" "$PKG/DEBIAN/control"
sed -i "s/^Version:.*/Version: ${VERSION}-1/" "$PKG/DEBIAN/control"
cp "$ROOT/packaging/debian/postinst" "$PKG/DEBIAN/postinst"; cp "$ROOT/packaging/debian/postrm" "$PKG/DEBIAN/postrm"
chmod 755 "$PKG/DEBIAN" "$PKG/DEBIAN/postinst" "$PKG/DEBIAN/postrm"
rsync -a --delete --exclude='/data/' --exclude='/backups/' --exclude='/reports/' --exclude='/mobile/' --exclude='/public/' --exclude='/node_modules/' --exclude='/__pycache__/' --exclude='*.pyc' --exclude='*.bak*' --exclude='*.before-*' --exclude='*.pre-*' --exclude='*.pre-1.4' --exclude='test_*.py' --exclude='/packaging/' --exclude='/scripts/' --exclude='/release/' --exclude='/archive/' --exclude='/.git/' --exclude='/tools/' --exclude='/server.js' --exclude='/package.json' --exclude='/start.sh' --exclude='/stop.sh' "$ROOT/" "$PKG/opt/eduasset-fa/"
install -m 755 "$ROOT/packaging/eduasset-fa" "$PKG/usr/bin/eduasset-fa"
install -m 644 "$ROOT/packaging/eduasset-fa.desktop" "$PKG/usr/share/applications/eduasset-fa.desktop"
install -m 644 "$ROOT/desktop/eduasset.svg" "$PKG/usr/share/icons/hicolor/scalable/apps/eduasset-fa.svg"
find "$PKG" -type d -exec chmod 755 {} +; find "$PKG/opt/eduasset-fa" -type f -exec chmod 644 {} +
chmod 755 "$PKG/opt/eduasset-fa/python-app/launch.sh" "$PKG/opt/eduasset-fa/python-app/start-api.sh"
mkdir -p "$OUT"; dpkg-deb --root-owner-group --build "$PKG" "$OUT/eduasset-fa_${VERSION}-1_all.deb" >/dev/null
echo "Built: $OUT/eduasset-fa_${VERSION}-1_all.deb"
