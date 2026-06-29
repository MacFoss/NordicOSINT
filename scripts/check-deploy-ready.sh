#!/usr/bin/env bash
# Sjekk om maskinen er klar for deploy — kjører INGEN deploy.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROJECT_ID="${GCP_PROJECT_ID:-nordicosint-6fa12}"

find_gcloud() {
  if command -v gcloud >/dev/null 2>&1; then
    command -v gcloud
    return 0
  fi
  local candidate
  for candidate in \
    /opt/homebrew/bin/gcloud \
    /opt/homebrew/Caskroom/google-cloud-sdk/latest/google-cloud-sdk/bin/gcloud \
    /usr/local/bin/gcloud \
    "$HOME/google-cloud-sdk/bin/gcloud"; do
    if [[ -x "$candidate" ]]; then
      echo "$candidate"
      return 0
    fi
  done
  return 1
}

echo "==> Nordic OSINT — deploy-sjekk"
echo "    Prosjektmappe: $ROOT"
echo ""

if GCLOUD="$(find_gcloud)"; then
  echo "✓ gcloud funnet: $GCLOUD"
  "$GCLOUD" --version | head -1
else
  echo "✗ gcloud ikke funnet i PATH"
  echo "  Installer: brew install --cask google-cloud-sdk"
  echo "  Eller: https://cloud.google.com/sdk/docs/install"
  exit 1
fi

ACCOUNT="$("$GCLOUD" auth list --filter=status:ACTIVE --format='value(account)' 2>/dev/null | head -1 || true)"
if [[ -n "$ACCOUNT" ]]; then
  echo "✓ Innlogget som: $ACCOUNT"
else
  echo "✗ Ikke innlogget i gcloud"
  echo "  Kjør: $GCLOUD auth login"
  exit 1
fi

CURRENT="$("$GCLOUD" config get-value project 2>/dev/null || true)"
echo "• Aktivt GCP-prosjekt: ${CURRENT:-<ikke satt>}"
echo "• Forventet prosjekt:  $PROJECT_ID"

if [[ ! -d "$ROOT/backend" ]]; then
  echo "✗ Finner ikke backend-mappen: $ROOT/backend"
  exit 1
fi
echo "✓ backend/ finnes"

if [[ ! -f "$ROOT/backend/Dockerfile" ]]; then
  echo "✗ Finner ikke $ROOT/backend/Dockerfile"
  exit 1
fi
echo "✓ Dockerfile finnes"

echo ""
echo "Alt ser klart ut. Start deploy med:"
echo "  cd \"$ROOT\""
echo "  ./scripts/deploy-cloud-run.sh"
echo ""
echo "Første gang (login + deploy):"
echo "  ./scripts/setup-gcloud-and-deploy.sh"
