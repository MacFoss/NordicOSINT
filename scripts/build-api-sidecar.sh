#!/usr/bin/env bash
# Pakker Python-backend som Tauri sidecar (krever Rust + PyInstaller).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BACKEND="$ROOT/backend"
BIN_DIR="$ROOT/frontend/src-tauri/bin"

if ! command -v rustc >/dev/null 2>&1; then
  echo "Feil: Rust er ikke installert. Kjør: curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh"
  exit 1
fi

TARGET="$(rustc -vV | sed -n 's/^host: //p')"
echo "Bygger API-sidecar for $TARGET …"

cd "$BACKEND"
source .venv/bin/activate
pip install -q pyinstaller

pyinstaller --noconfirm --clean desktop_launcher.py \
  --name nordic-osint-api \
  --onefile \
  --collect-all maigret \
  --collect-submodules app \
  --hidden-import=uvicorn.logging \
  --hidden-import=uvicorn.loops.auto \
  --hidden-import=uvicorn.protocols.http.auto \
  --hidden-import=uvicorn.lifespan.on \
  --hidden-import=email_validator \
  --add-data "app:app"

mkdir -p "$BIN_DIR"
OUT="$BIN_DIR/nordic-osint-api-$TARGET"
if [[ "$TARGET" == *"windows"* ]]; then
  OUT="${OUT}.exe"
  cp "dist/nordic-osint-api.exe" "$OUT"
else
  cp "dist/nordic-osint-api" "$OUT"
  chmod +x "$OUT"
fi

echo "Sidecar klar: $OUT"
