#!/usr/bin/env bash
# Deploy Nordic OSINT Python API til Google Cloud Run (samme GCP-prosjekt som Firebase).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BACKEND="$ROOT/backend"

PROJECT_ID="${GCP_PROJECT_ID:-nordicosint-6fa12}"
REGION="${GCP_REGION:-europe-west1}"
SERVICE_NAME="${CLOUD_RUN_SERVICE:-nordic-osint-api}"
IMAGE="gcr.io/${PROJECT_ID}/${SERVICE_NAME}"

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

on_error() {
  local code=$?
  echo ""
  echo "Deploy feilet (avslutningskode $code)."
  echo ""
  echo "Vanlige årsaker:"
  echo "  • Feil mappe — kjør fra prosjektroten:"
  echo "      cd \"$ROOT\" && ./scripts/deploy-cloud-run.sh"
  echo "  • gcloud ikke i PATH — kjør først:"
  echo "      ./scripts/check-deploy-ready.sh"
  echo "  • Ikke innlogget — kjør:"
  echo "      gcloud auth login"
  echo "  • Fakturering ikke aktivert på GCP-prosjektet $PROJECT_ID"
  echo "  • Mangler tilgang til Cloud Build / Cloud Run"
  exit "$code"
}
trap on_error ERR

if ! GCLOUD="$(find_gcloud)"; then
  echo "Fant ikke gcloud. Kjør: ./scripts/check-deploy-ready.sh"
  exit 1
fi

if ! "$GCLOUD" auth list --filter=status:ACTIVE --format='value(account)' | grep -q .; then
  echo "Du er ikke innlogget i Google Cloud."
  echo "Kjør: $GCLOUD auth login"
  echo "Bruk samme konto som eier Firebase-prosjektet $PROJECT_ID."
  exit 1
fi

echo "==> Prosjekt: $PROJECT_ID | Region: $REGION | Tjeneste: $SERVICE_NAME"
echo "==> gcloud: $GCLOUD"
echo "==> Mappe:  $ROOT"

"$GCLOUD" config set project "$PROJECT_ID"

echo "==> Aktiverer nødvendige API-er..."
"$GCLOUD" services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com

echo "==> Bygger container (tar typisk 2–5 minutter)..."
"$GCLOUD" builds submit "$BACKEND" --tag "$IMAGE"

echo "==> Deployer til Cloud Run..."
"$GCLOUD" run deploy "$SERVICE_NAME" \
  --image "$IMAGE" \
  --region "$REGION" \
  --platform managed \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --timeout 900 \
  --concurrency 10 \
  --min-instances 0 \
  --max-instances 5 \
  --set-env-vars "FIREBASE_PROJECT_ID=${PROJECT_ID},REQUIRE_FIREBASE_AUTH=true,MAIGRET_ENABLED=true,LOG_DIR=/tmp/logs/investigations,CORS_ORIGINS=https://nordicosint.app"

URL="$("$GCLOUD" run services describe "$SERVICE_NAME" --region "$REGION" --format='value(status.url)')"
echo ""
echo "Deploy ferdig: $URL"
echo "Test: curl ${URL}/health"

SWIFT_CONFIG="$ROOT/ios/NordicOSINT/NordicOSINT/Services/AppSettings.swift"
if [[ -f "$SWIFT_CONFIG" ]]; then
  python3 - "$URL" "$SWIFT_CONFIG" <<'PY'
import re
import sys

url, path = sys.argv[1], sys.argv[2]
with open(path, encoding="utf-8") as handle:
    text = handle.read()
updated, count = re.subn(
    r'static let production = ".*?"',
    f'static let production = "{url}"',
    text,
    count=1,
)
if count != 1:
    print(f"ADVARSEL: Fant ikke production-URL i {path}")
    sys.exit(1)
with open(path, "w", encoding="utf-8") as handle:
    handle.write(updated)
print("Oppdatert iOS standard-URL i AppSettings.swift")
print("Bygg appen på nytt i Xcode (⌘B) — URL-en er compile-time.")
PY
fi
