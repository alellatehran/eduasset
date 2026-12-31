#!/usr/bin/env bash
set -euo pipefail
if ! command -v apt-get >/dev/null 2>&1; then echo 'This helper supports Debian, Ubuntu, and Linux Mint (apt).' >&2; exit 2; fi
if ! command -v sudo >/dev/null 2>&1; then echo 'sudo is required.' >&2; exit 2; fi
sudo apt-get update
sudo apt-get install -y python3 python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-3.0 gir1.2-webkit2-4.1 python3-qrcode python3-pil python3-openpyxl python3-reportlab python3-arabic-reshaper python3-bidi fonts-noto-core xdg-utils
python3 - <<'PY'
import gi, cairo, qrcode, PIL, openpyxl, reportlab, arabic_reshaper, bidi
gi.require_version('Gtk','3.0'); gi.require_version('WebKit2','4.1')
from gi.repository import Gtk, WebKit2
print('EduAsset desktop dependencies are available.')
PY
echo 'Prerequisites ready. Start with ./launch-english.sh'
