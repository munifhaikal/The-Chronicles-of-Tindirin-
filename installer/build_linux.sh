#!/usr/bin/env bash
set -euo pipefail

VERSION="${1:-1.0.0}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

echo "1/4 Building Nuxt static frontend..."
(cd frontend && npm ci && npm run generate)

echo "2/4 Installing Python build dependencies + PyInstaller..."
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt pyinstaller

echo "3/4 Packaging PyInstaller bundle..."
pyinstaller installer/chronicles.spec --clean --noconfirm

if [ -e "dist/ChroniclesOfTindirin/.env" ]; then
  echo "ERROR: .env must never be bundled!" >&2
  exit 1
fi

echo "4/4 Creating AppImage..."
APPDIR="$REPO_ROOT/build/ChroniclesOfTindirin.AppDir"
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin" "$REPO_ROOT/installer/Output"

cp -a dist/ChroniclesOfTindirin/* "$APPDIR/usr/bin/"

cat > "$APPDIR/AppRun" <<'EOF'
#!/usr/bin/env bash
HERE="$(dirname "$(readlink -f "$0")")"
exec "$HERE/usr/bin/ChroniclesOfTindirin" "$@"
EOF
chmod +x "$APPDIR/AppRun"

cat > "$APPDIR/chronicles-of-tindirin.desktop" <<'EOF'
[Desktop Entry]
Name=Chronicles of Tindirin
Exec=AppRun
Icon=chronicles-of-tindirin
Type=Application
Categories=Game;
EOF

cp frontend/public/sprites/bg/homescreen_bg.png "$APPDIR/chronicles-of-tindirin.png"

APPIMAGETOOL="${APPIMAGETOOL:-appimagetool}"
ARCH=x86_64 "$APPIMAGETOOL" "$APPDIR" "$REPO_ROOT/installer/Output/ChroniclesOfTindirin-${VERSION}.AppImage"
chmod +x "$REPO_ROOT/installer/Output/ChroniclesOfTindirin-${VERSION}.AppImage"
echo "Done! Output in installer/Output/ChroniclesOfTindirin-${VERSION}.AppImage"
