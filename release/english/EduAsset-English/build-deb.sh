#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
OUT="${1:-$HOME/Desktop/EduAsset-English}"
ARCH=all
VERSION="$(sed 's/-python$//' "$ROOT/VERSION")"
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
PKG="$WORK/eduasset-en"
mkdir -p "$PKG/DEBIAN" "$PKG/opt/eduasset-en" "$PKG/usr/bin" "$PKG/usr/share/applications" "$PKG/usr/share/icons/hicolor/scalable/apps"
cp "$ROOT/packaging/debian/control" "$PKG/DEBIAN/control"
sed -i "s/^Version:.*/Version: ${VERSION}-1/" "$PKG/DEBIAN/control"
cp "$ROOT/packaging/debian/postinst" "$PKG/DEBIAN/postinst"
cp "$ROOT/packaging/debian/postrm" "$PKG/DEBIAN/postrm"
chmod 755 "$PKG/DEBIAN" "$PKG/DEBIAN/postinst" "$PKG/DEBIAN/postrm"
rsync -a --delete --exclude='/data/' --exclude='/backups/' --exclude='/reports/' --exclude='/__pycache__/' --exclude='*.pyc' --exclude='*.bak*' --exclude='*.before-*' --exclude='*.pre-*' --exclude='*.pre-1.4' --exclude='test_*.py' --exclude='/packaging/' --exclude='/build-deb.sh' --exclude='/install.sh' --exclude='/uninstall.sh' --exclude='/install-english.sh' "$ROOT/" "$PKG/opt/eduasset-en/"
install -m 755 "$ROOT/packaging/eduasset" "$PKG/usr/bin/eduasset-en"
install -m 644 "$ROOT/packaging/eduasset-en.desktop" "$PKG/usr/share/applications/eduasset-en.desktop"
install -m 644 "$ROOT/assets/eduasset.svg" "$PKG/usr/share/icons/hicolor/scalable/apps/eduasset-en.svg"
find "$PKG" -type d -exec chmod 755 {} +
find "$PKG/opt/eduasset-en" -type f -exec chmod 644 {} +
chmod 755 "$PKG/opt/eduasset-en/launch-english.sh" "$PKG/opt/eduasset-en/python-app/launch.sh" "$PKG/opt/eduasset-en/python-app/start-api.sh"
mkdir -p "$OUT"
dpkg-deb --root-owner-group --build "$PKG" "$OUT/eduasset-en_${VERSION}-1_${ARCH}.deb" >/dev/null
echo "Built: $OUT/eduasset-en_${VERSION}-1_${ARCH}.deb"
