#!/usr/bin/env bash
# Første gangs oppsett + deploy til Cloud Run.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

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

if ! GCLOUD="$(find_gcloud)"; then
  echo "Installerer Google Cloud SDK…"
  if ! command -v brew >/dev/null 2>&1; then
    echo "Homebrew mangler. Installer fra https://brew.sh og kjør scriptet på nytt."
    exit 1
  fi
  brew install --cask google-cloud-sdk
  GCLOUD="$(find_gcloud)" || {
    echo "gcloud ble installert, men finnes ikke i PATH ennå."
    echo "Lukk og åpne Terminal, eller kjør:"
    echo '  source "$(brew --prefix)/share/google-cloud-sdk/path.zsh.inc"'
    exit 1
  }
fi

if ! "$GCLOUD" auth list --filter=status:ACTIVE --format='value(account)' | grep -q .; then
  echo ""
  echo "Du må logge inn i Google Cloud (nettleser åpnes)."
  echo "Bruk samme Google-konto som eier Firebase-prosjektet nordicosint-6fa12."
  echo ""
  "$GCLOUD" auth login
fi

"$GCLOUD" config set project nordicosint-6fa12

echo ""
echo "Starter deploy…"
exec "$ROOT/scripts/deploy-cloud-run.sh"
