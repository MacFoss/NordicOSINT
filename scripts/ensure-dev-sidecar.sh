#!/usr/bin/env bash
# Sikrer at Tauri sidecar-stub finnes for lokal utvikling (Mac Apple Silicon).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BIN="$ROOT/frontend/src-tauri/bin"
STUB="$BIN/nordic-osint-api-aarch64-apple-darwin"
mkdir -p "$BIN"
if [[ ! -f "$STUB" ]]; then
  cp "$ROOT/frontend/src-tauri/bin/nordic-osint-api-aarch64-apple-darwin" "$STUB" 2>/dev/null || true
fi
# Alltid oppdater stub fra mal
cat > "$STUB" << 'EOF'
#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
cd "$ROOT/backend"
export DESKTOP_MODE=true
export CORS_ORIGINS="tauri://localhost,https://tauri.localhost,http://tauri.localhost,http://localhost:5173,http://127.0.0.1:5173"
exec "$ROOT/backend/.venv/bin/python" desktop_launcher.py
EOF
chmod +x "$STUB"
echo "Dev sidecar klar: $STUB"
