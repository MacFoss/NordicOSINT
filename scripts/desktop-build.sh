#!/usr/bin/env bash
# Full desktop-build: API-sidecar + Tauri installer.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "=== 1/2 Bygger API-sidecar ==="
"$ROOT/scripts/build-api-sidecar.sh"

echo "=== 2/2 Bygger Tauri-app ==="
cd "$ROOT/frontend"
npm run desktop:build

echo ""
echo "Ferdig! Installer finnes i frontend/src-tauri/target/release/bundle/"
