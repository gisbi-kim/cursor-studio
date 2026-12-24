#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
DESKTOP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
DESKTOP_FILE="$DESKTOP_DIR/cursor-studio.desktop"

chmod +x "$APP_DIR/app.py" "$APP_DIR/run.sh"
mkdir -p "$DESKTOP_DIR"

cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Type=Application
Name=Cursor Studio
Name[ko]=Cursor Studio (마우스 스타일)
Comment=Create and switch custom animated mouse cursor styles
Comment[ko]=나만의 마우스 커서 스타일(색상, 크기, 모션)을 만들고 적용합니다
Exec=$APP_DIR/run.sh
Icon=input-mouse
Terminal=false
Categories=Utility;Settings;DesktopSettings;
Keywords=mouse;cursor;pointer;theme;마우스;커서;
EOF

echo "Installed Cursor Studio launcher to $DESKTOP_FILE"
echo "Run directly with: $APP_DIR/run.sh"
