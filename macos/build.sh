#!/bin/bash
# Build for the current architecture from an activated Python environment.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build dist
clang -fobjc-arc -framework AppKit -framework CoreGraphics macos/cursor-helper.m -o build/cursor-helper
python -m unittest -v test_macos
python - <<'PY'
from models import default_presets
from renderer import render_cursor_surface
render_cursor_surface(default_presets()[0], 1024).write_to_png('build/cursor.png')
PY
python -m PyInstaller --noconfirm --windowed --onedir --name "Cursor Studio" \
    --osx-bundle-identifier dev.gskim.cursorstudio --icon build/cursor.png \
    --exclude-module windows_cursor --exclude-module winreg studio_app.py
app="dist/Cursor Studio.app"
cp build/cursor-helper "$app/Contents/MacOS/"
/usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString 1.1.0" "$app/Contents/Info.plist"
codesign --force --deep --sign - "$app"
codesign --verify --strict --deep --verbose "$app"
"$app/Contents/MacOS/Cursor Studio" --smoke-test
ditto -c -k --keepParent "$app" "dist/CursorStudio-macOS-$(uname -m).zip"
